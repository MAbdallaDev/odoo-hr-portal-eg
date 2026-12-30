from odoo import Command, api, models

# The fields that can give a day another schedule
HPE_SCHEDULE_FIELDS = {
    "resource_calendar_id",
    "date_version",
    "contract_date_start",
    "contract_date_end",
}


class HrVersion(models.Model):
    _inherit = "hr.version"

    @api.model_create_multi
    def create(self, vals_list):
        employee_ids = [
            vals["employee_id"] for vals in vals_list if vals.get("employee_id")
        ]
        if not employee_ids or self.env.context.get("salary_simulation"):
            return super().create(vals_list)
        leaves = self.env["hr.leave"]
        before = leaves._hpe_before_new_schedule(employee_ids)
        versions = super().create(vals_list)
        leaves._hpe_after_new_schedule(before)
        return versions

    def write(self, vals):
        if not HPE_SCHEDULE_FIELDS & vals.keys() or self.env.context.get(
            "salary_simulation"
        ):
            return super().write(vals)
        leaves = self.env["hr.leave"]
        before = leaves._hpe_before_new_schedule(self.employee_id.ids)
        result = super().write(vals)
        leaves._hpe_after_new_schedule(before)
        return result

    def _populate_all_new_leave_vals_from_split_leave(
        self, all_new_leave_origin, all_new_leave_vals, versions, leave, leaves_state
    ):
        """Split time off at the first day of a new schedule in the same contract.

        Odoo splits at the dates of the contract. Two schedules of one contract have the
        same dates, so both parts would be the whole time off and Odoo stops with an
        error; it cannot split a request without an answer at all. Here every part keeps
        the state of the request, because only the hours are new.
        """
        if len(set(versions.mapped("contract_date_start"))) > 1:
            return super()._populate_all_new_leave_vals_from_split_leave(
                all_new_leave_origin, all_new_leave_vals, versions, leave, leaves_state
            )
        state = leaves_state.get(leave.id, leave.state)
        if leave.state != "refuse":
            leave.action_refuse()
        leave._hpe_tell_split()
        versions = versions.sorted("date_start")
        for version in versions:
            values = {
                "request_date_from": max(leave.request_date_from, version.date_start),
                "request_date_to": min(
                    leave.request_date_to, version.date_end or leave.request_date_to
                ),
                "resource_calendar_id": version.resource_calendar_id.id,
                "state": state,
            }
            # Half a day is only at the ends of the whole time off
            if version != versions[0]:
                values["request_date_from_period"] = "am"
            if version != versions[-1]:
                values["request_date_to_period"] = "pm"
            part = self.env["hr.leave"].new(leave.copy_data(values)[0])
            part._compute_date_from_to()
            part._compute_duration()
            # A part without work needs no time off
            if part.date_from >= part.date_to or not part.number_of_hours:
                continue
            values = part._convert_to_write(part._cache)
            values["attachment_ids"] = [
                Command.create(
                    {"name": file.name, "raw": file.raw, "res_model": "hr.leave"}
                )
                for file in leave.attachment_ids
            ]
            all_new_leave_origin.append(leave)
            all_new_leave_vals.append(values)
        return all_new_leave_origin, all_new_leave_vals
