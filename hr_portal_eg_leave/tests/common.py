"""Fixtures shared by the time off tests of spec 005.

Tests never use demo data. Every date comes from the date helpers, so tests do not age.
"""

from datetime import date, timedelta
from unittest.mock import patch

from odoo import Command, fields
from odoo.tools.misc import format_date

from odoo.addons.hr_portal_eg.tests.common import HpeHttpCommon, HpeTestCommon


class HpeLeaveMixin:
    @classmethod
    def _hpe_leave_setup(cls):
        cls._hpe_setup_base()
        calendar = cls.env.ref("resource.resource_calendar_std")
        for employee in (cls.employee_a, cls.employee_b, cls.employee_c):
            employee.resource_calendar_id = calendar

        cls.type_paid = cls._hpe_new_type(
            "HPE Paid", requires_allocation=True, leave_validation_type="manager"
        )
        cls.type_free = cls._hpe_new_type("HPE Free")
        cls.type_noalloc = cls._hpe_new_type("HPE NoAlloc", requires_allocation=True)
        cls.type_half = cls._hpe_new_type("HPE Half", request_unit="half_day")
        cls.type_hours = cls._hpe_new_type("HPE Hours", request_unit="hour")
        cls.type_hours_other = cls._hpe_new_type("HPE Other Hours", request_unit="hour")
        cls.type_doc = cls._hpe_new_type("HPE Doc", support_document=True)
        cls.type_hidden = cls._hpe_new_type("HPE Hidden", hpe_portal_available=False)
        cls.type_other_company = cls._hpe_new_type(
            "HPE Other", company_id=cls.company_b.id
        )
        cls.type_auto = cls._hpe_new_type(
            "HPE Auto", leave_validation_type="no_validation"
        )

        cls.company_a.hpe_authorization_type_id = cls.type_hours

        for employee in (cls.employee_a, cls.employee_b):
            cls._hpe_allocate(employee, cls.type_paid, 10)

    @classmethod
    def _hpe_new_type(cls, name, **vals):
        return cls.env["hr.leave.type"].create(
            {
                "name": name,
                "company_id": cls.company_a.id,
                "requires_allocation": False,
                "request_unit": "day",
                "leave_validation_type": "hr",
                **vals,
            }
        )

    @classmethod
    def _hpe_allocate(cls, employee, leave_type, days, **vals):
        """Give the employee an approved allocation that covers every test date."""
        allocation = cls.env["hr.leave.allocation"].create(
            {
                "name": f"HPE {leave_type.name}",
                "holiday_status_id": leave_type.id,
                "employee_id": employee.id,
                "number_of_days": days,
                "state": "confirm",
                "date_from": fields.Date.today() - timedelta(days=60),
                **vals,
            }
        )
        allocation.action_approve()
        return allocation

    @classmethod
    def _hpe_accrue(cls, employee, leave_type, hours, days=0):
        """Give the employee a plan of these hours each month, never more than that."""
        plan = cls.env["hr.leave.accrual.plan"].create(
            {
                "name": f"HPE {leave_type.name}",
                "time_off_type_id": leave_type.id,
                "level_ids": [
                    Command.create(
                        {
                            "added_value": hours,
                            "added_value_type": "hour",
                            "frequency": "monthly",
                            "cap_accrued_time": True,
                            "maximum_leave": hours,
                        }
                    )
                ],
            }
        )
        return cls._hpe_allocate(
            employee,
            leave_type,
            days,
            allocation_type="accrual",
            accrual_plan_id=plan.id,
        )

    @classmethod
    def _hpe_quota(cls, employee, leave_type, hours=8):
        """Give the employee these hours in every month: the setup of the quickstart.

        They are added at the end of a month and never pile up, so the allocation
        starts one month before the first month with a quota (spec 018, D28).
        """
        plan = cls.env["hr.leave.accrual.plan"].create(
            {
                "name": f"HPE quota {employee.name}",
                "accrued_gain_time": "end",
                "level_ids": [
                    Command.create(
                        {
                            "added_value": hours,
                            "added_value_type": "hour",
                            "frequency": "monthly",
                            "first_day": "1",
                            "cap_accrued_time": True,
                            "maximum_leave": hours,
                        }
                    )
                ],
            }
        )
        this_month = fields.Date.today().replace(day=1)
        start = (this_month - timedelta(days=1)).replace(day=1)
        allocation = cls._hpe_allocate(
            employee,
            leave_type,
            0,
            allocation_type="accrual",
            accrual_plan_id=plan.id,
            date_from=start,
            lastcall=start,
        )
        allocation._process_accrual_plans()
        return allocation

    # The days of most tests are in the next weeks, later than an authorization can be
    hpe_real_last_day = False

    def setUp(self):
        super().setUp()
        if not self.hpe_real_last_day:
            self._hpe_any_day()

    def _hpe_any_day(self):
        """Allow authorizations for every later day."""
        patcher = patch.object(
            self.registry["hr.employee"],
            "_hpe_authorization_last_day",
            lambda employee: date(9999, 12, 31),
        )
        self.startPatcher(patcher)

    @classmethod
    def _hpe_monday(cls, weeks=1):
        """Return the Monday `weeks` weeks after the current week."""
        today = fields.Date.today()
        return today - timedelta(days=today.weekday()) + timedelta(weeks=weeks)

    @classmethod
    def _hpe_day(cls, offset, weeks=1):
        """Return the day `offset` days after that Monday."""
        return cls._hpe_monday(weeks) + timedelta(days=offset)

    def _hpe_values(self, leave_type, start, end, **extra):
        """Return the raw strings of a submitted form."""
        return {
            "holiday_status_id": str(leave_type.id),
            "request_date_from": start.isoformat(),
            "request_date_to": end.isoformat(),
            **extra,
        }

    def _hpe_make_leave(
        self, employee, leave_type, start, end, state="confirm", **vals
    ):
        """Create a native leave as HR would and bring it to `state`."""
        leave = (
            self.env["hr.leave"]
            .sudo()
            .create(
                {
                    "employee_id": employee.id,
                    "holiday_status_id": leave_type.id,
                    "request_date_from": start,
                    "request_date_to": end,
                    **vals,
                }
            )
        )
        if state == "validate":
            leave._action_validate(check_state=False)
        elif state == "validate1":
            leave.write({"state": "validate1"})
        elif state == "refuse":
            leave.action_refuse()
        elif state == "cancel":
            leave._force_cancel()
        return leave

    def _hpe_overlap_text(self, start, end, leave_type, status="Pending"):
        """The refusal that names time off on these days (offsets of _hpe_day)."""
        first, last = (
            format_date(self.env, self._hpe_day(day)) for day in (start, end)
        )
        days = f"on {first}" if start == end else f"from {first} to {last}"
        return f"You already have time off {days}: {leave_type.name} ({status})."


class HpeLeaveCommon(HpeLeaveMixin, HpeTestCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_leave_setup()


class HpeLeaveHttpCommon(HpeLeaveMixin, HpeHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_leave_setup()
