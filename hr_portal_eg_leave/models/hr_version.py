from odoo import api, models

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
