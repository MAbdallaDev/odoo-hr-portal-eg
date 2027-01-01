from odoo import models
from odoo.tools import float_compare


class HrLeaveAllocation(models.Model):
    _inherit = "hr.leave.allocation"

    def _process_accrual_plans(self, date_to=False, force_period=False, log=True):
        """Count a balance in hours with the hours per day of one day only.

        Odoo stores such a balance in days. It adds and shows hours with the hours per
        day of the first day of the allocation, but works out the cap and the used hours
        with those of the day of the accrual. After a change of the schedule, for
        example for Ramadan, 8 hours a month become 10.67 or 2.67 (G-L1-152). Here every
        step uses the first day. Balances in days, and those without a plan, stay as
        they are in Odoo.
        """
        in_hours = self.filtered(
            lambda allocation: (
                allocation.allocation_type == "accrual"
                and allocation.accrual_plan_id
                and allocation.employee_id
                and allocation.holiday_status_id.request_unit == "hour"
            )
        )
        for allocation in in_hours:
            # Work out what waits of other allocations now, not with this first day
            self.flush_model(["name", "number_of_days", "number_of_hours_display"])
            allocation = allocation.with_context(hpe_accrual_start=allocation.date_from)
            allocation._hpe_keep_hours()
            super(HrLeaveAllocation, allocation)._process_accrual_plans(
                date_to, force_period=force_period, log=log
            )
        return super(HrLeaveAllocation, self - in_hours)._process_accrual_plans(
            date_to, force_period=force_period, log=log
        )

    def _hpe_keep_hours(self):
        """Store the same hours again when the first day has other hours per day now.

        Odoo does it when a version gets another schedule, but not when the lines of the
        schedule itself change.
        """
        self.ensure_one()
        hours_per_day = self.employee_id._get_hours_per_day(self.date_from)
        if self.type_request_unit != "hour" or not hours_per_day:
            return
        days = self.number_of_hours_display / hours_per_day
        if float_compare(self.number_of_days, days, precision_digits=6):
            self.number_of_days = days
