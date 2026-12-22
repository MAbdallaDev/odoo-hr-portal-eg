from datetime import timezone
from decimal import Decimal

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import SQL

from odoo.addons.hr_portal_eg.tools.validation import parse_float, parse_int

from ..tools.geo import MAX_FUTURE_SKEW_MS, MAX_POSITION_AGE_MS

HPE_CHECK_ACTIONS = ("check_in", "check_out")
HPE_MAX_POSITION_TS = 4102444800000
HPE_MAX_ACCURACY_INPUT = 100000


def _hpe_number_text(value):
    """Numbers as text: parse_float and parse_int read strings only.

    repr() through Decimal avoids the exponent form (str(0.00001) is "1e-05").
    NaN and infinity become "NaN" and "Infinity", True and False become "True"
    and "False": the parsers refuse all four.
    """
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return format(Decimal(repr(value)), "f")
    return value


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    hpe_extra_work_location_ids = fields.Many2many(
        "hr.work.location",
        relation="hr_employee_hpe_extra_work_location_rel",
        column1="employee_id",
        column2="work_location_id",
        string="Extra allowed work locations",
        domain="[('company_id', '=', company_id)]",
        check_company=True,
        copy=False,
        groups="hr.group_hr_user",
    )

    @api.constrains("hpe_extra_work_location_ids", "company_id")
    def _check_hpe_extra_work_location_company(self):
        # hr.employee has no _check_company_auto, so check_company alone checks nothing.
        for employee in self:
            companies = employee.hpe_extra_work_location_ids.company_id
            if companies - employee.company_id:
                raise ValidationError(
                    self.env._(
                        "The extra work locations must belong to the "
                        "employee's company."
                    )
                )

    def _hpe_allowed_work_locations(self):
        """Active work locations of the employee's company where they may punch."""
        self.ensure_one()
        # sudo: no ACL on hr.employee/hr.work.location for portal employees; self only.
        employee = self.sudo()
        locations = employee.work_location_id | employee.hpe_extra_work_location_ids
        return locations.filtered(
            lambda location: location.active
            and location.company_id == employee.company_id
        ).sorted("id")

    def _hpe_attendance_messages(self):
        return {
            "checked_in": self.env._("You are checked in at %(location)s."),
            "checked_out": self.env._("You are checked out."),
            "invalid_action": self.env._("This action is not valid."),
            "invalid_position": self.env._(
                "Your location could not be read correctly. Please try again."
            ),
            "invalid_accuracy": self.env._(
                "The accuracy of your location is not valid. Please try again."
            ),
            "invalid_timestamp": self.env._(
                "The time of your device looks wrong. Please check the date and "
                "time of your device and try again."
            ),
            "stale_position": self.env._("Your location is too old. Please try again."),
            "already_checked_in": self.env._("You are already checked in."),
            "not_checked_in": self.env._("You are not checked in."),
            "no_location": self.env._(
                "No work location is set for you. Please contact HR."
            ),
            "location_not_configured": self.env._(
                "Your work location is not set up for check-in yet. Please contact HR."
            ),
            "low_accuracy": self.env._(
                "Your location is not accurate enough (%(accuracy)s m, maximum "
                "%(max)s m). Move to an open area and try again."
            ),
            "outside": self.env._(
                "You are %(distance)s m away from %(location)s. "
                "The allowed distance is %(radius)s m."
            ),
            "error": self.env._(
                "Something went wrong. Please try again or contact HR."
            ),
        }

    def _hpe_attendance_result(self, code, ok, params=None, **values):
        """The result dict of _hpe_attendance_check, with the fixed message of code."""
        message = self._hpe_attendance_messages()[code]
        if params:
            message %= params
        result = {
            "ok": ok,
            "code": code,
            "message": message,
            "state": False,
            "location_name": False,
            "distance_m": False,
        }
        result.update(values)
        return result

    def _hpe_attendance_check(
        self,
        action,
        latitude,
        longitude,
        accuracy,
        position_ts,
        ip_address=False,
        browser=False,
    ):
        """Check in or out from the portal; contracts/methods.md §3.2.

        Every input is a raw request value and is never trusted. Answers a result
        dict and never raises for business reasons.
        """
        self.ensure_one()
        # 1. Action
        if action not in HPE_CHECK_ACTIONS:
            return self._hpe_attendance_result("invalid_action", False)
        # 2. Position and accuracy
        try:
            latitude = parse_float(_hpe_number_text(latitude), -90, 90)
            longitude = parse_float(_hpe_number_text(longitude), -180, 180)
        except UserError:
            return self._hpe_attendance_result("invalid_position", False)
        try:
            accuracy = parse_float(
                _hpe_number_text(accuracy), 0, HPE_MAX_ACCURACY_INPUT
            )
        except UserError:
            return self._hpe_attendance_result("invalid_accuracy", False)
        # 3. Position time against the server clock (both UTC, in ms)
        try:
            position_ts = parse_int(
                _hpe_number_text(position_ts), 0, HPE_MAX_POSITION_TS
            )
        except UserError:
            return self._hpe_attendance_result("invalid_timestamp", False)
        now = fields.Datetime.now().replace(tzinfo=timezone.utc)
        age = int(now.timestamp() * 1000) - position_ts
        if age > MAX_POSITION_AGE_MS:
            return self._hpe_attendance_result("stale_position", False)
        if age < -MAX_FUTURE_SKEW_MS:
            return self._hpe_attendance_result("invalid_timestamp", False)
        # sudo: no ACL on hr.employee/hr.attendance for portal employees;
        # bounded by self.id and the checks above.
        employee = self.sudo()
        # 4. Waiting row lock, so two taps cannot open two attendances (D7)
        self.env.cr.execute(
            SQL("SELECT id FROM hr_employee WHERE id = %s FOR UPDATE", employee.id)
        )
        employee.invalidate_recordset(["last_attendance_id", "attendance_state"])
        # 5. State against the action
        state = employee.attendance_state
        if action == "check_in" and state == "checked_in":
            return self._hpe_attendance_result("already_checked_in", False, state=state)
        if action == "check_out" and state == "checked_out":
            return self._hpe_attendance_result("not_checked_in", False, state=state)
        # Steps 6-9 (locations, decision, write) come with T016 and T018.
        return self._hpe_attendance_result("error", False, state=state)
