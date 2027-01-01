import logging
import math
from datetime import date, datetime, time, timedelta

import pytz
from psycopg2 import OperationalError

from odoo import fields, models
from odoo.exceptions import UserError
from odoo.tools import SQL, date_utils, float_compare, formatLang
from odoo.tools.misc import format_date

from odoo.addons.hr_portal_eg.tools.validation import (
    HpeUserError,
    clean_text,
    parse_date,
    parse_float,
    parse_int,
    validate_upload,
)

from ..tools.duration import amount_form
from .hr_leave import (
    HPE_LEAVE_ACTIVE_STATES,
    HPE_LEAVE_DESCRIPTION_MAX,
    HPE_LEAVE_MAX_DAYS,
    HPE_LEAVE_MAX_DISTANCE,
    HPE_LEAVE_PAGE_SIZE,
    HPE_LEAVE_REASON_MAX,
    float_to_time_text,
)

_logger = logging.getLogger(__name__)

# The latest time of a day the authorization form offers.
HPE_LAST_HALF_HOUR = 23.5


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    def _get_hours_per_day(self, date_from):
        """Use the first day of the allocation during its accrual in hours.

        See hr.leave.allocation._process_accrual_plans.
        """
        start = self.env.context.get("hpe_accrual_start")
        # A client can send a context, but no date object: only our method sets one
        if isinstance(start, date):
            date_from = start
        return super()._get_hours_per_day(date_from)

    def _hpe_service_tiles(self):
        tiles = super()._hpe_service_tiles()
        tiles.append(
            {
                "key": "time_off",
                "sequence": 50,
                "title": self.env._("Time Off"),
                "url": "/my/ess/time-off",
                "icon": "fa-calendar",
                "badge": False,
            }
        )
        return tiles

    def _hpe_offered_leave_types(self, used_up=False):
        """Return the types this employee may request, as a sudo recordset.

        With `used_up` also those without a day left: their balance stays on the page.

        A type that needs an allocation counts when one is valid today or later: in
        December an employee asks for January. The balance check looks at the dates.
        Internal: callers reduce the result to plain values.
        """
        self.ensure_one()
        # sudo: no ACL on hr.leave.type for the employee; the domain is bound to the
        # employee's company and the employee is fixed in the context
        employee = self.sudo()
        company = employee.company_id
        leave_types = (
            employee.env["hr.leave.type"]
            .with_context(employee_id=employee.id, default_employee_id=employee.id)
            .search(
                [
                    ("active", "=", True),
                    ("hpe_portal_available", "=", True),
                    "|",
                    ("company_id", "=", company.id),
                    "&",
                    ("company_id", "=", False),
                    ("country_id", "in", [False, company.country_id.id]),
                ],
                order="sequence, id",
            )
        )
        # The native cache of this field does not know which employee it was made for.
        leave_types.invalidate_recordset(["has_valid_allocation"], flush=False)
        # Odoo keeps allocations that start before the first date and end after the
        # second one: here every one that has not ended.
        dated_types = leave_types.with_context(
            default_date_from=date.max, default_date_to=self._hpe_today()
        )
        allocated = (
            used_up
            and employee.env["hr.leave.allocation"]
            .search(
                [
                    ("employee_id", "=", employee.id),
                    ("holiday_status_id", "in", leave_types.ids),
                    ("state", "=", "validate"),
                    ("number_of_days", ">", 0),
                    ("date_from", "<=", self._hpe_today()),
                    "|",
                    ("date_to", "=", False),
                    ("date_to", ">=", self._hpe_today()),
                ]
            )
            .holiday_status_id
        )
        return leave_types & dated_types.filtered(
            lambda leave_type: (
                not leave_type.requires_allocation
                or leave_type.has_valid_allocation
                or (used_up and leave_type in allocated)
            )
            and (
                leave_type.request_unit != "hour"
                or leave_type == company.hpe_authorization_type_id
            )
        )

    def _hpe_time_off_balances(self):
        """Return one plain dict per offered type that needs an allocation."""
        self.ensure_one()
        leave_types = self._hpe_offered_leave_types(used_up=True).filtered(
            "requires_allocation"
        )
        if not leave_types:
            return []
        # sudo: no ACL on allocations; offered types only, and the employee is self
        employee = self.sudo()
        data = leave_types.get_allocation_data(employee, self._hpe_today())[employee]
        # What is left after the approved requests, and what the pending ones would take
        amounts = {
            type_id: (
                values["remaining_leaves"],
                values["remaining_leaves"] - values["virtual_remaining_leaves"],
            )
            for _name, values, _requires_allocation, type_id in data
        }
        # The number of the month, as on the pages of an authorization.
        authorization_type = employee.company_id.hpe_authorization_type_id
        for leave_type in leave_types & authorization_type:
            left = self._hpe_authorization_left(leave_type, self._hpe_today())
            if left:
                pending = left["pending"]
                amounts[leave_type.id] = (left["amount"] + pending, pending)
        balances = []
        for leave_type in leave_types:
            remaining, pending = amounts[leave_type.id]
            unit = leave_type.request_unit
            balances.append(
                {
                    "type_id": leave_type.id,
                    "name": leave_type.name,
                    "remaining": remaining,
                    "unit": "hours" if unit == "hour" else "days",
                    "remaining_text": self._hpe_amount_text(remaining, unit),
                    "pending_text": self._hpe_pending_text(pending, unit),
                    "available_text": self._hpe_amount_text(remaining - pending, unit),
                }
            )
        return balances

    def _hpe_pending_text(self, amount, request_unit):
        """Return "5 days pending approval", or "" when nothing is pending."""
        if round(amount, 2) <= 0:
            return ""
        return self.env._(
            "%(amount)s pending approval",
            amount=self._hpe_amount_text(amount, request_unit),
        )

    def _hpe_authorization_left(self, leave_type, day):
        """Return what is left for authorizations in the month of `day`, or None.

        {"amount": hours, "pending": hours of it that wait for an approval and are
        already taken off, "amount_text", "text": the sentence for the page, "monthly":
        an accrual plan fills it again}. None for a type without allocation, a day
        without one, and a past month: Odoo has only the number of today.

        The number is Odoo's, on the last day of the month: with an earlier day Odoo
        leaves out the later requests of the month on an accrual plan (research D29).
        """
        self.ensure_one()
        today = self._hpe_today()
        month, this_month = day.replace(day=1), today.replace(day=1)
        if not leave_type.requires_allocation or month < this_month:
            return None
        # sudo: no ACL on allocations and leaves; the employee is self and the type is
        # the one of the settings or of an own request
        employee = self.sudo()
        consumed, extra = employee._get_consumed_leaves(
            leave_type, date_utils.end_of(day, "month")
        )
        data = consumed[employee][leave_type]
        valid = [
            allocation
            for allocation in data
            if allocation.date_from <= day
            and (not allocation.date_to or allocation.date_to >= day)
        ]
        if not valid:
            return None
        amount = sum(data[item]["virtual_remaining_leaves"] for item in valid)
        pending = sum(data[item]["remaining_leaves"] for item in valid) - amount
        if leave_type.allows_negative:
            excess = extra[employee][leave_type]["excess_days"].values()
            amount -= sum(item["amount"] for item in excess)
            pending += sum(item["amount"] for item in excess if item["is_virtual"])
        amount_text = self._hpe_amount_text(amount, leave_type.request_unit)
        monthly = any(item.allocation_type == "accrual" for item in valid)
        if not monthly:
            text = self.env._("Left: %(amount)s.", amount=amount_text)
        elif month == this_month:
            text = self.env._("Left this month: %(amount)s.", amount=amount_text)
        else:
            text = self.env._(
                "Left in %(month)s: %(amount)s.",
                month=format_date(self.env, day, date_format="LLLL yyyy"),
                amount=amount_text,
            )
        return {
            "amount": amount,
            "pending": pending,
            "amount_text": amount_text,
            "text": text,
            "monthly": monthly,
        }

    def _hpe_authorization_check_left(self, new_leave):
        """Refuse an authorization that is longer than what is left in its month.

        Only with an accrual plan; _hpe_leave_has_balance checks every other allocation.
        """
        leave_type = new_leave.holiday_status_id
        left = self._hpe_authorization_left(leave_type, new_leave.request_date_from)
        if not left or not left["monthly"]:
            return
        allowed = left["amount"]
        if leave_type.allows_negative:
            allowed += leave_type.max_allowed_negative
        if float_compare(new_leave.number_of_hours, allowed, precision_digits=2) > 0:
            raise HpeUserError(
                self.env._(
                    "This authorization is longer than what is left. %(left)s "
                    "You can request time off instead.",
                    left=left["text"],
                )
            )

    def _hpe_leave_balance_text(self, new_leave):
        """Return the balance on the first day, or "" for a type without allocation."""
        leave_type = new_leave.holiday_status_id
        if not leave_type.requires_allocation:
            return ""
        employee = new_leave.employee_id._origin
        [(_name, data, _requires, _type_id)] = leave_type.get_allocation_data(
            employee, new_leave.request_date_from
        )[employee]
        return self._hpe_amount_text(
            data["virtual_remaining_leaves"], leave_type.request_unit
        )

    def _hpe_number_text(self, number):
        """Return "8", "2.5" or "2.25": no zeros at the end."""
        decimals = f"{number:.2f}".rstrip("0").partition(".")[2]
        return formatLang(self.env, number, digits=len(decimals))

    def _hpe_amount_text(self, amount, request_unit):
        """Return "Half a day", "8 days" or "1:30 hours" in the language of the page.

        Each form is a text of its own: Arabic has more of them than English.
        """
        # "+ 0.0" turns -0.0 into 0.0: it would be shown as "-0".
        if request_unit == "hour":
            amount = round(amount * 60) / 60 + 0.0
            number = self._hpe_number_text(amount)
            if amount % 1:
                hours, minutes = divmod(round(abs(amount) * 60), 60)
                number = f"{'-' if amount < 0 else ''}{hours}:{minutes:02d}"
            texts = {
                "half": self.env._("Half an hour"),
                "one": self.env._("1 hour"),
                "two": self.env._("2 hours"),
                "few": self.env._("%(few)s hours", few=number),
                "many": self.env._("%(many)s hours", many=number),
                "other": self.env._("%(amount)s hours", amount=number),
            }
        else:
            amount = round(amount, 2) + 0.0
            number = self._hpe_number_text(amount)
            texts = {
                "half": self.env._("Half a day"),
                "one": self.env._("1 day"),
                "two": self.env._("2 days"),
                "few": self.env._("%(few)s days", few=number),
                "many": self.env._("%(many)s days", many=number),
                "other": self.env._("%(amount)s days", amount=number),
            }
        return texts[amount_form(amount)]

    def _hpe_leave_duration_text(self, leave):
        """Return the length of a request.

        Not `duration_display`: Odoo stores it in the language of the last change.
        """
        unit = leave.holiday_status_id.request_unit
        amount = leave.number_of_hours if unit == "hour" else leave.number_of_days
        if leave.request_unit_hours and leave.hpe_schedule_change == "refused":
            # Outside the new working hours Odoo counts 0 hours
            amount = leave.request_hour_to - leave.request_hour_from
        return self._hpe_amount_text(amount, unit)

    def _hpe_annual_leave_balance(self):
        """Return the balance of the company's annual leave type, or None.

        {"remaining": after the approved requests, "pending": what the requests that
        wait for an approval would take, "unit"}.
        """
        self.ensure_one()
        # sudo: no ACL on the company settings, types and allocations; only the type of
        # the own company is read, and only for self
        employee = self.sudo()
        leave_type = employee.company_id.hpe_annual_leave_type_id
        if (
            not leave_type.active
            or leave_type.company_id - employee.company_id
            or not leave_type.requires_allocation
        ):
            return None
        data = leave_type.get_allocation_data(employee, self._hpe_today())[employee]
        remaining = sum(values["remaining_leaves"] for _name, values, *_rest in data)
        available = sum(
            values["virtual_remaining_leaves"] for _name, values, *_rest in data
        )
        return {
            "remaining": float(remaining),
            "pending": float(remaining - available),
            "unit": "hours" if leave_type.request_unit == "hour" else "days",
        }

    def _hpe_annual_leave_remaining_days(self):
        """Return the remaining annual leave in the unit of its type, or None."""
        balance = self._hpe_annual_leave_balance()
        return balance and balance["remaining"]

    def _hpe_pending_leave_count(self):
        """Return how many own requests still wait for an approval."""
        self.ensure_one()
        # sudo: no ACL on hr.leave; the domain is pinned to this employee
        return (
            self.env["hr.leave"]
            .sudo()
            .search_count(
                [
                    ("employee_id", "=", self.id),
                    ("state", "in", ("confirm", "validate1")),
                ]
            )
        )

    def _hpe_find_own_leave(self, leave_id):
        """Return this employee's leave as a sudo record, or an empty recordset.

        The only way the portal reaches a leave by id: a missing one and one of
        somebody else give the same answer. Internal.
        """
        self.ensure_one()
        # sudo: no ACL on hr.leave; the owner is part of the domain
        leaves = self.env["hr.leave"].sudo()
        if not isinstance(leave_id, int) or isinstance(leave_id, bool):
            return leaves
        return leaves.search(
            [("id", "=", leave_id), ("employee_id", "=", self.id)], limit=1
        )

    def _hpe_leave_is_authorization(self, leave_id):
        """Tell if this own request is an authorization; False if it is not found."""
        return bool(self._hpe_find_own_leave(leave_id).request_unit_hours)

    def _hpe_authorization_type(self):
        """Return the company's authorization type if this employee may use it.

        Internal: a sudo record, or an empty recordset.
        """
        self.ensure_one()
        # sudo: no ACL on res.company settings; only the type of the own company is read
        authorization_type = self.sudo().company_id.hpe_authorization_type_id
        return self._hpe_offered_leave_types().filtered(
            lambda leave_type: leave_type == authorization_type
            and leave_type.request_unit == "hour"
        )

    def _hpe_has_authorizations(self):
        return bool(self._hpe_authorization_type())

    def _hpe_status_labels(self):
        return {
            "pending": self.env._("Pending"),
            "approved": self.env._("Approved"),
            "refused": self.env._("Refused"),
            "cancelled": self.env._("Cancelled"),
        }

    def _hpe_leave_row(self, leave):
        """Reduce one leave to the plain values shared by the list and the detail."""
        portal_status = leave._hpe_portal_status()
        status_label = self._hpe_status_labels()[portal_status]
        state_label = leave._hpe_time_off_state_labels()[leave.state]
        if leave.hpe_closed_label:
            status_label = state_label = leave.hpe_closed_label
        return {
            "id": leave.id,
            "type_name": leave.holiday_status_id.name,
            "date_from": format_date(self.env, leave.request_date_from),
            "date_to": format_date(self.env, leave.request_date_to),
            "duration": self._hpe_leave_duration_text(leave),
            "period_text": self._hpe_leave_period_text(leave),
            "portal_status": portal_status,
            "status_label": status_label,
            "state_label": state_label,
            "schedule_label": leave.hpe_schedule_label or "",
            "schedule_note": leave.hpe_schedule_note or "",
        }

    def _hpe_time_off_page_values(self, page=1):
        """Return the plain values of the time off page: balances and own requests."""
        self.ensure_one()
        # sudo: no ACL on hr.leave; the domain is pinned to this employee
        leaves_sudo = self.env["hr.leave"].sudo()
        domain = [("employee_id", "=", self.id)]
        leaves = leaves_sudo.search(
            domain,
            order="request_date_from desc, id desc",
            limit=HPE_LEAVE_PAGE_SIZE,
            offset=(page - 1) * HPE_LEAVE_PAGE_SIZE,
        )
        return {
            "can_request_authorization": bool(self._hpe_authorization_type()),
            "balances": self._hpe_time_off_balances(),
            "rows": [
                {**self._hpe_leave_row(leave), "url": f"/my/ess/time-off/{leave.id}"}
                for leave in leaves
            ],
            "total": leaves_sudo.search_count(domain),
            "page": page,
            "step": HPE_LEAVE_PAGE_SIZE,
        }

    def _hpe_leave_can_withdraw(self, leave):
        """A request nobody approved yet, also when its days have passed.

        It would wait for ever and keep its days out of the balance.
        """
        return leave.state == "confirm"

    def _hpe_leave_can_cancel(self, leave):
        """A request with an approval, that has not started.

        The hour counts: an authorization that was used does not give its hours back.
        """
        return (
            leave.state in ("validate1", "validate")
            and leave.request_date_from >= self._hpe_today()
            and leave.date_from > fields.Datetime.now()
        )

    def _hpe_hour_text(self, hour):
        """Return 8.5 as "08:30"."""
        return float_to_time_text(hour)

    def _hpe_leave_period_text(self, leave):
        """Return the part of the day of a half day or an authorization, else ""."""
        if leave.request_unit_hours:
            return self.env._(
                "%(start)s to %(end)s",
                start=self._hpe_hour_text(leave.request_hour_from),
                end=self._hpe_hour_text(leave.request_hour_to),
            )
        if leave._hpe_is_half_day():
            if leave.request_date_from_period == "am":
                return self.env._("Morning")
            return self.env._("Afternoon")
        return ""

    def _hpe_leave_own_documents(self, leave):
        """Return the files of this leave that the employee added; internal."""
        # S-09: a file added by HR may belong to an internal note, so own files only
        return leave.attachment_ids.filtered(
            lambda attachment: attachment.create_uid == leave.employee_id.user_id
        )

    def _hpe_leave_document(self, leave_id, attachment_id):
        """Return (name, mimetype, content) of an own file, or None if not found."""
        self.ensure_one()
        attachment = self._hpe_leave_own_documents(
            self._hpe_find_own_leave(leave_id)
        ).filtered(lambda document: document.id == attachment_id)
        if not attachment:
            return None
        return attachment.name, attachment.mimetype, attachment.raw or b""

    def _hpe_leave_detail_values(self, leave_id):
        """Return the plain values of one own leave, or None if it is not found."""
        self.ensure_one()
        leave = self._hpe_find_own_leave(leave_id)
        if not leave:
            return None
        # sudo: no ACL on the working calendar; only its timezone is used
        tz_env = self.with_context(tz=self.sudo()._get_tz()).env
        left = leave.request_unit_hours and self._hpe_authorization_left(
            leave.holiday_status_id, leave.request_date_from
        )
        return {
            **self._hpe_leave_row(leave),
            "is_authorization": leave.request_unit_hours,
            "left_text": left["text"] if left else "",
            "description": leave.private_name or "",
            "attachments": [
                {"id": attachment.id, "name": attachment.name}
                for attachment in self._hpe_leave_own_documents(leave)
            ],
            "can_withdraw": self._hpe_leave_can_withdraw(leave),
            "can_cancel": self._hpe_leave_can_cancel(leave),
            "created": format_date(tz_env, leave.create_date),
        }

    def _hpe_half_day_hours(self):
        """Return {"am": "08:00 - 12:00", "pm": ...}, or {} if the days differ."""
        self.ensure_one()
        # sudo: no ACL on resource.calendar; only the hours of the own schedule are read
        calendar = self.sudo().resource_calendar_id
        if not calendar or calendar.flexible_hours:
            return {}
        today = self._hpe_today()
        found = set()
        for offset in range(7):
            day = today + timedelta(days=offset)
            if calendar._works_on_date(day):
                found.add(
                    tuple(
                        calendar._get_hours_for_date(day, period)
                        for period in ("morning", "afternoon")
                    )
                )
        if len(found) != 1:
            return {}
        [periods] = found
        return {
            key: " - ".join(self._hpe_hour_text(hour) for hour in hours)
            for key, hours in zip(("am", "pm"), periods, strict=True)
        }

    def _hpe_leave_form_values(self):
        """Return the plain values of the request form."""
        self.ensure_one()
        leave_types = self._hpe_offered_leave_types() - self._hpe_authorization_type()
        # Pending requests count here: Odoo refuses a request for the same days twice
        available = {
            balance["type_id"]: balance["available_text"]
            for balance in self._hpe_time_off_balances()
        }
        # sudo: no ACL on the company settings; one number of the own company is read
        max_upload_mb = self.sudo().company_id.hpe_max_upload_mb
        first_days = {
            leave_type: self._hpe_leave_open_from(leave_type)
            for leave_type in leave_types
        }
        first_day = self._hpe_leave_open_from()
        return {
            "types": [
                {
                    "id": leave_type.id,
                    "name": leave_type.name,
                    "request_unit": leave_type.request_unit,
                    "support_document": leave_type.support_document,
                    "requires_allocation": leave_type.requires_allocation,
                    "available_text": available.get(leave_type.id, ""),
                    "first_day": first_days[leave_type].isoformat(),
                }
                for leave_type in leave_types
            ],
            "half_day_hours": self._hpe_half_day_hours(),
            # Without a type; and the earliest one, for a page without its script
            "first_day": first_day.isoformat(),
            "earliest_day": min([first_day, *first_days.values()]).isoformat(),
            "description_max": HPE_LEAVE_DESCRIPTION_MAX,
            "max_upload_mb": max_upload_mb,
        }

    def _hpe_working_hours(self, day=None):
        """Return the first and last half hour of the own schedule, as float hours.

        Only for the choices and the hint of the form: the check is Odoo's own count.
        """
        self.ensure_one()
        calendar = self._hpe_calendar_on(day or self._hpe_today())
        lines = calendar.attendance_ids.filtered(
            lambda line: not line.display_type and line.day_period != "lunch"
        )
        if not lines or calendar.flexible_hours:
            return 0.0, HPE_LAST_HALF_HOUR
        start = math.ceil(min(lines.mapped("hour_from")) * 2) / 2
        end = math.floor(max(lines.mapped("hour_to")) * 2) / 2
        return start, min(end, HPE_LAST_HALF_HOUR)

    def _hpe_authorization_limits(self):
        """Return the shortest and longest authorization of the company, in hours."""
        # sudo: no ACL on the company settings; two numbers of the own company are read
        company = self.sudo().company_id
        return company.hpe_authorization_min_hours, company.hpe_authorization_max_hours

    def _hpe_authorization_notice(self):
        """Return how many hours before its start an authorization is asked for."""
        # sudo: no ACL on the company settings; one number of the own company is read
        return self.sudo().company_id.hpe_authorization_notice_hours

    def _hpe_hours_left_today(self, with_second=False):
        """Return the hours until the end of today's work, or None without an end.

        `with_second` counts the second allowed schedule too: its later end is used.
        """
        # sudo: no ACL on resource.calendar; only the hours of the own schedule are read
        employee = self.sudo()
        calendars = employee.resource_calendar_id.filtered(
            lambda calendar: not calendar.flexible_hours
        )
        if with_second and calendars:
            calendars |= calendars._hpe_valid_second_calendar()
        tz = pytz.timezone(employee._get_tz())
        now = datetime.now(tz).replace(second=0, microsecond=0)
        start, stop = (
            tz.localize(datetime.combine(now.date() + timedelta(days=days), time.min))
            for days in (0, 1)
        )
        ends = [
            interval[1]
            for calendar in calendars
            for interval in calendar._attendance_intervals_batch(start, stop, tz=tz)[
                False
            ]
        ]
        return (max(ends) - now).total_seconds() / 3600 if ends else None

    def _hpe_leave_open_from(self, leave_type=None):
        """Return the first day on which time off (of this type) can start.

        It is today or tomorrow, or a past day for a type that allows it.
        """
        if leave_type and leave_type.hpe_past_days:
            return self._hpe_today() - timedelta(days=leave_type.hpe_past_days)
        # sudo: no ACL on the company settings; one number of the own company is read
        needed = self.sudo().company_id.hpe_time_off_today_hours
        left = self._hpe_hours_left_today(with_second=True)
        closed = left is not None and (left < needed or left <= 0)
        return self._hpe_today() + timedelta(days=closed)

    def _hpe_authorization_open_from(self):
        """Return the first day of the calendar of the authorization form."""
        needed = self._hpe_authorization_notice() + self._hpe_authorization_limits()[0]
        left = self._hpe_hours_left_today()
        return self._hpe_today() + timedelta(days=left is not None and left < needed)

    def _hpe_calendar_on(self, day):
        """Return the schedule of this day (sudo): a new one can start tomorrow."""
        # sudo: no ACL on resource.calendar; only the hours of the own schedule are read
        employee = self.sudo()
        return (
            employee._get_calendars(day).get(employee.id)
            or self.env["resource.calendar"].sudo()
        )

    def _hpe_is_working_day(self, day):
        """Return whether the schedule has work on this day (not a public holiday)."""
        calendar = self._hpe_calendar_on(day)
        if not calendar or calendar.flexible_hours:
            return True
        tz = pytz.timezone(calendar.tz or "UTC")
        start, stop = (
            tz.localize(datetime.combine(day + timedelta(days=days), time.min))
            for days in (0, 1)
        )
        return bool(calendar._work_intervals_batch(start, stop, tz=tz)[False])

    def _hpe_authorization_days_ahead(self):
        """Return for how many working days after today an authorization can be."""
        # sudo: no ACL on the company settings; one number of the own company is read
        return self.sudo().company_id.hpe_authorization_days_ahead

    def _hpe_authorization_last_day(self):
        """Return the last day of an authorization: a later one is time off."""
        day = last = self._hpe_today()
        ahead = self._hpe_authorization_days_ahead()
        # A long public holiday does not make the search endless
        for _step in range(ahead and ahead * 2 + 30):
            day += timedelta(days=1)
            if self._hpe_is_working_day(day):
                last, ahead = day, ahead - 1
                if not ahead:
                    break
        return last

    def _hpe_authorization_days_text(self):
        """Say for which days an authorization can be requested."""
        today, last = self._hpe_today(), self._hpe_authorization_last_day()
        if last == today:
            return self.env._(
                "You can request an authorization for today only. For a later day, "
                "please request time off."
            )
        if self._hpe_authorization_days_ahead() == 1:
            if (
                last == today + timedelta(days=1)
                and self._hpe_authorization_open_from() == today
                and self._hpe_is_working_day(today)
            ):
                return self.env._(
                    "You can request an authorization for today or tomorrow only. For "
                    "a later day, please request time off."
                )
            return self.env._(
                "You can request an authorization until the next working day only, "
                "%(date)s. For a later day, please request time off.",
                date=format_date(self.env, last, date_format="EEEE d MMMM"),
            )
        return self.env._(
            "You can request an authorization until %(date)s. For a later day, please "
            "request time off.",
            date=format_date(self.env, last),
        )

    def _hpe_authorization_form_values(self):
        """Return the plain values of the authorization form, or None without a type."""
        self.ensure_one()
        leave_type = self._hpe_authorization_type()
        if not leave_type:
            return None
        left = self._hpe_authorization_left(leave_type, self._hpe_today())
        shortest, longest = self._hpe_authorization_limits()
        notice = self._hpe_authorization_notice()
        last_day = self._hpe_authorization_last_day()
        first_day = min(self._hpe_authorization_open_from(), last_day)
        work_start, work_end = self._hpe_working_hours(first_day)
        # The last day can have a new schedule: its hours can be chosen too
        last_hours = self._hpe_working_hours(last_day)
        start, end = min(work_start, last_hours[0]), max(work_end, last_hours[1])
        return {
            "hour_options": [
                {"value": str(half / 2), "label": self._hpe_hour_text(half / 2)}
                for half in range(int(start * 2), int(end * 2) + 1)
            ],
            "work_start": self._hpe_hour_text(work_start),
            "work_end": self._hpe_hour_text(work_end),
            "new_hours_text": last_hours != (work_start, work_end)
            and self.env._(
                "On %(date)s the working hours are %(start)s to %(end)s.",
                date=format_date(self.env, last_day),
                start=self._hpe_hour_text(last_hours[0]),
                end=self._hpe_hour_text(last_hours[1]),
            )
            or "",
            "min_hours": shortest,
            "max_hours": longest,
            "length_text": self.env._(
                "From %(min)s to %(max)s.",
                min=self._hpe_amount_text(shortest, "hour"),
                max=self._hpe_amount_text(longest, "hour"),
            ),
            "notice_text": notice
            and self.env._(
                "Ask for it at least %(amount)s before it starts.",
                amount=self._hpe_amount_text(notice, "hour"),
            )
            or "",
            "has_quota": leave_type.requires_allocation,
            "remaining_text": left["amount_text"] if left else "",
            "left_text": left["text"] if left else "",
            "first_day": first_day.isoformat(),
            "last_day": last_day.isoformat(),
            "days_text": self._hpe_authorization_days_text(),
            "description_max": HPE_LEAVE_DESCRIPTION_MAX,
        }

    def _hpe_leave_check_type(self, values, authorization=False):
        """Return the type of the request if the employee is offered it (sudo record).

        An authorization has the type of the settings; a posted one is not read.
        """
        leave_type = self._hpe_authorization_type()
        if not authorization:
            try:
                type_id = parse_int(values.get("holiday_status_id"), 1, 2**31 - 1)
            except HpeUserError:
                type_id = 0
            offered = self._hpe_offered_leave_types() - leave_type
            leave_type = offered.filtered(lambda offer: offer.id == type_id)
        if not leave_type:
            raise HpeUserError(self.env._("This time off type is not available."))
        return leave_type

    def _hpe_leave_first_day(self, value):
        """Return the posted first day of a request, if it is not too far from today."""
        day = parse_date(value)
        if abs((day - self._hpe_today()).days) > HPE_LEAVE_MAX_DISTANCE:
            raise HpeUserError(self.env._("Please enter a valid date."))
        return day

    def _hpe_leave_check_open(self, day, leave_type):
        """Refuse time off that starts before the first day of the calendar."""
        if day >= self._hpe_leave_open_from(leave_type):
            return
        if leave_type.hpe_past_days:
            raise HpeUserError(
                self.env._(
                    "This time off type can start at most %(amount)s ago. For earlier "
                    "days, please contact HR.",
                    amount=self._hpe_amount_text(leave_type.hpe_past_days, "day"),
                )
            )
        if day < self._hpe_today():
            raise HpeUserError(
                self.env._(
                    "Time off cannot start on a day that has passed. For earlier days, "
                    "please contact HR."
                )
            )
        if (
            self._hpe_authorization_type()
            and self._hpe_authorization_open_from() == self._hpe_today()
        ):
            raise HpeUserError(
                self.env._(
                    "It is too late to request time off for today. You can request an "
                    "authorization instead, or choose another day."
                )
            )
        raise HpeUserError(
            self.env._(
                "It is too late to request time off for today. Please choose another "
                "day or contact HR."
            )
        )

    def _hpe_leave_check_dates(self, values, leave_type):
        """Return the native date and period values of a full or half day request."""
        period_error = self.env._("The selected period is not valid.")
        length = values.get("leave_length") or "full"
        if length not in ("full", "half"):
            raise HpeUserError(period_error)
        if length == "half":
            if leave_type.request_unit != "half_day":
                raise HpeUserError(
                    self.env._("This time off type cannot be taken as a half day.")
                )
            date_from = date_to = self._hpe_leave_first_day(values.get("half_day_date"))
            period_from = period_to = values.get("half_day_period")
            if period_from not in ("am", "pm"):
                raise HpeUserError(period_error)
        else:
            date_from = self._hpe_leave_first_day(values.get("request_date_from"))
            date_to = parse_date(values.get("request_date_to"))
            if date_to < date_from:
                raise HpeUserError(
                    self.env._("The end date must be on or after the start date.")
                )
            # Odoo works out the duration day by day: a far end would block the server.
            if (date_to - date_from).days >= HPE_LEAVE_MAX_DAYS:
                raise HpeUserError(self.env._("Please enter a valid date."))
            period_from, period_to = "am", "pm"
        self._hpe_leave_check_open(date_from, leave_type)
        vals = {"request_date_from": date_from, "request_date_to": date_to}
        if leave_type.request_unit == "half_day":
            vals["request_date_from_period"] = period_from
            vals["request_date_to_period"] = period_to
        return vals

    def _hpe_leave_check_hours(self, values):
        """Return the native date and hour values of an authorization."""
        day = self._hpe_leave_first_day(values.get("request_date_from"))
        if day > self._hpe_authorization_last_day():
            raise HpeUserError(self._hpe_authorization_days_text())
        try:
            start, end = (
                parse_float(values.get(key), 0, HPE_LAST_HALF_HOUR)
                for key in ("request_hour_from", "request_hour_to")
            )
        except HpeUserError:
            start = end = 0.0
        if end <= start or (start * 2) % 1 or (end * 2) % 1:
            raise HpeUserError(
                self.env._(
                    "Please choose a start and end time. "
                    "The end must be after the start."
                )
            )
        shortest, longest = self._hpe_authorization_limits()
        if not shortest <= end - start <= longest:
            raise HpeUserError(
                self.env._(
                    "An authorization must be from %(min)s to %(max)s.",
                    min=self._hpe_amount_text(shortest, "hour"),
                    max=self._hpe_amount_text(longest, "hour"),
                )
            )
        return {
            "request_date_from": day,
            "request_date_to": day,
            "request_hour_from": start,
            "request_hour_to": end,
        }

    def _hpe_authorization_check_day(self, new_leave):
        """Refuse a second authorization on the same day."""
        same_day = new_leave.search(
            [
                ("employee_id", "=", self.id),
                ("holiday_status_id", "=", new_leave.holiday_status_id.id),
                ("request_unit_hours", "=", True),
                ("request_date_from", "=", new_leave.request_date_from),
                ("state", "in", HPE_LEAVE_ACTIVE_STATES),
            ],
            limit=1,
        )
        if same_day:
            raise HpeUserError(
                " ".join(
                    [
                        self._hpe_leave_conflict_text(same_day),
                        self.env._("Only one authorization a day is possible."),
                    ]
                )
            )

    def _hpe_authorization_check_notice(self, new_leave):
        """Refuse an authorization in the past or too soon after now."""
        # The timezone in which Odoo reads the hours of a request
        tz = pytz.timezone(new_leave.employee_id.tz)
        now = datetime.now(tz).replace(second=0, microsecond=0, tzinfo=None)
        start = pytz.utc.localize(new_leave.date_from).astimezone(tz)
        start = start.replace(tzinfo=None)
        day = start.date()
        notice = self._hpe_authorization_notice()
        if start < now:
            raise HpeUserError(
                self.env._(
                    "An authorization cannot start in the past. For an earlier time, "
                    "please contact HR."
                )
            )
        first = now + timedelta(hours=notice)
        if start >= first:
            return
        # The next half hour of the form
        first += timedelta(minutes=-first.minute % 30)
        amount = self._hpe_amount_text(notice, "hour")
        first_hour = first.hour + first.minute / 60
        last = self._hpe_working_hours()[1] - self._hpe_authorization_limits()[0]
        if day == now.date() and (first.date() > day or first_hour > last):
            raise HpeUserError(
                self.env._(
                    "An authorization must be asked for at least %(amount)s before it "
                    "starts. It is too late for today: please choose another day or "
                    "contact HR.",
                    amount=amount,
                )
            )
        moment = self._hpe_hour_text(first_hour)
        if first.date() != now.date():
            moment = f"{format_date(self.env, first.date())}, {moment}"
        raise HpeUserError(
            self.env._(
                "An authorization must be asked for at least %(amount)s before it "
                "starts. The first one can start at %(time)s.",
                amount=amount,
                time=moment,
            )
        )

    def _hpe_leave_check_worked(self, new_leave):
        """Refuse time off on time that the employee has already worked."""
        days = new_leave._hpe_worked_days()
        if not days:
            return
        day = format_date(self.env, days[0])
        one_day = new_leave.request_date_from == new_leave.request_date_to
        half_days = new_leave.holiday_status_id.request_unit == "half_day"
        first, last = (
            new_leave.request_date_from_period,
            new_leave.request_date_to_period,
        )
        if half_days and one_day and first == last:
            raise HpeUserError(
                self.env._(
                    "You have attendance on %(date)s. You cannot request time off for "
                    "a half day in which you already worked.",
                    date=day,
                )
            )
        if half_days and one_day:
            raise HpeUserError(
                self.env._(
                    "You have attendance on %(date)s. You cannot request a full day "
                    "of time off when you have already checked in. You can request "
                    "the half day that you did not work.",
                    date=day,
                )
            )
        raise HpeUserError(
            self.env._(
                "You have attendance on %(date)s. You cannot request a full day of "
                "time off when you have already checked in.",
                date=day,
            )
        )

    def _hpe_leave_check_working_time(self, new_leave, authorization):
        """Refuse a request that Odoo counts as no time, or shorter than asked."""
        if authorization:
            asked = new_leave.request_hour_to - new_leave.request_hour_from
            fits = not float_compare(
                new_leave.number_of_hours, asked, precision_digits=2
            )
        else:
            fits = new_leave.number_of_days > 0
        if fits:
            return
        # Odoo counts time that is already approved as free: name the real reason.
        self._hpe_leave_check_overlap(new_leave)
        if authorization:
            raise HpeUserError(
                self.env._(
                    "Please choose a working day and a time inside your working "
                    "hours. For another time, please contact HR."
                )
            )
        raise HpeUserError(self.env._("The selected dates contain no working time."))

    def _hpe_leave_check_description(self, values):
        try:
            return clean_text(values.get("name"), HPE_LEAVE_DESCRIPTION_MAX)
        except HpeUserError:
            raise HpeUserError(
                self.env._(
                    "The description is too long. The maximum is %(max)s characters.",
                    max=HPE_LEAVE_DESCRIPTION_MAX,
                )
            ) from None

    def _hpe_leave_check(self, values, full=True, upload=None, authorization=False):
        """Validate a posted request; the only gate before a leave is created.

        Return (type id, native values, transient sudo leave, document); the document is
        the answer of validate_upload, or None. Only the keys read here count, every
        other posted key is ignored. Raises HpeUserError with a fixed text at the first
        problem. Without `full` (the preview) it stops after the duration. An
        `authorization` has a date and two hours, and no document.
        """
        self.ensure_one()
        leave_type = self._hpe_leave_check_type(values, authorization)
        if authorization:
            period = self._hpe_leave_check_hours(values)
        else:
            period = self._hpe_leave_check_dates(values, leave_type)
        vals = {
            "holiday_status_id": leave_type.id,
            **period,
            "private_name": self._hpe_leave_check_description(values),
        }
        # sudo: the transient record reads the type, the schedule and other leaves of
        # this employee, who has no ACL on them; the employee is always self
        new_leave = self.env["hr.leave"].sudo().new({**vals, "employee_id": self.id})
        self._hpe_leave_check_working_time(new_leave, authorization)
        if authorization:
            self._hpe_authorization_check_notice(new_leave)
        document = None
        if full:
            self._hpe_leave_check_rules(leave_type, new_leave, authorization)
        if full and not authorization:
            document = self._hpe_leave_check_document(leave_type, upload)
        return leave_type.id, vals, new_leave, document

    def _hpe_leave_conflicts(self, new_leave):
        """Return the own requests that Odoo's check counts, the first day first.

        Internal: sudo records, because the caller holds `new_leave` under sudo.
        """
        # The conditions of hr.leave._compute_dashboard_warning_message.
        return new_leave.search(
            [
                ("employee_id", "=", self.id),
                ("date_from", "<", new_leave.date_to),
                ("date_to", ">", new_leave.date_from),
                ("holiday_status_id.allow_request_on_top", "=", False),
                ("state", "in", HPE_LEAVE_ACTIVE_STATES),
            ],
            order="date_from, id",
        )

    def _hpe_leave_conflict_text(self, leave):
        """Return the sentence that names one own request that is in the way."""
        status = self._hpe_status_labels()[leave._hpe_portal_status()]
        first_day = format_date(self.env, leave.request_date_from)
        if leave.request_unit_hours:
            return self.env._(
                "You already have an authorization on %(date)s from %(start)s to "
                "%(end)s (%(status)s).",
                date=first_day,
                start=self._hpe_hour_text(leave.request_hour_from),
                end=self._hpe_hour_text(leave.request_hour_to),
                status=status,
            )
        type_name = leave.holiday_status_id.name
        if leave.request_date_from == leave.request_date_to:
            return self.env._(
                "You already have time off on %(date)s: %(type)s (%(status)s).",
                date=first_day,
                type=type_name,
                status=status,
            )
        return self.env._(
            "You already have time off from %(start)s to %(end)s: %(type)s "
            "(%(status)s).",
            start=first_day,
            end=format_date(self.env, leave.request_date_to),
            type=type_name,
            status=status,
        )

    def _hpe_leave_check_overlap(self, new_leave):
        """Refuse a request on time that is taken, and name what is in the way."""
        # Only its truth is used: the native text may name another employee.
        if not new_leave.dashboard_warning_message:
            return
        conflicts = self._hpe_leave_conflicts(new_leave)
        if not conflicts:
            raise HpeUserError(
                self.env._("You already have time off on some of these days.")
            )
        message = self._hpe_leave_conflict_text(conflicts[0])
        if len(conflicts) > 1:
            more = self.env._("There are more requests in this period.")
            message = f"{message} {more}"
        raise HpeUserError(message)

    def _hpe_leave_has_balance(self, new_leave):
        """Tell if the allocations cover this request, counted as Odoo does at create.

        Odoo takes each part of a request from the allocations valid on those days, so
        one request may use the balance of two years. hr.leave._check_validity counts
        only stored leaves: this puts the new one, and those after it, on top.
        """
        employee = new_leave.employee_id._origin
        leave_type = new_leave.holiday_status_id
        first_day = new_leave.date_from.date()
        later = new_leave.search(
            [
                ("employee_id", "=", employee.id),
                ("holiday_status_id", "=", leave_type.id),
                ("state", "in", HPE_LEAVE_ACTIVE_STATES),
                ("date_from", ">", new_leave.date_from),
            ],
            order="date_from, id",
        )
        consumed, extra = employee.with_context(
            ignored_leave_ids=later.ids
        )._get_consumed_leaves(leave_type, first_day)
        data = consumed[employee][leave_type]
        # Odoo's order: the allocation that ends first, then accruals, then the others.
        allocations = sorted(
            data,
            key=lambda allocation: (
                allocation.date_to or date.max,
                allocation.allocation_type != "accrual",
            ),
        )
        valid = [
            allocation
            for allocation in allocations
            if allocation.date_from <= first_day
            and (not allocation.date_to or allocation.date_to >= first_day)
        ]
        if not sum(data[allocation]["max_leaves"] for allocation in valid):
            return False
        # Odoo leaves later requests on an accrual plan out: more is earned until then.
        accruals = [
            a
            for a in allocations
            if a.allocation_type == "accrual"
            and (not a.date_to or a.date_to >= first_day)
        ]
        later = later.filtered(
            lambda leave: (
                leave.date_from.date() == first_day
                or not any(a.date_from <= leave.date_to.date() for a in accruals)
            )
        )

        def missing(leaves):
            """Return what these leaves lack and what is left in each allocation."""
            left = {a: data[a]["virtual_remaining_leaves"] for a in allocations}
            lacking = sum(self._hpe_leave_take(leave, left) for leave in leaves)
            return lacking, left

        lacking, left = missing([new_leave, *later])
        if leave_type.allows_negative:
            excess = extra[employee][leave_type]["excess_days"].values()
            lacking += sum(day["amount"] for day in excess)
            balance = sum(left[allocation] for allocation in valid) - lacking
            allowed = -leave_type.max_allowed_negative
            return float_compare(balance, allowed, precision_digits=2) >= 0
        return float_compare(lacking, missing(later)[0], precision_digits=2) <= 0

    def _hpe_leave_take(self, leave, left):
        """Take a leave from the allocations in `left`; return what is missing."""
        employee = leave.employee_id._origin
        by_hour = leave.holiday_status_id.request_unit == "hour"
        needed = leave.number_of_hours if by_hour else leave.number_of_days
        whole = needed
        for allocation, remaining in left.items():
            start = max(
                leave.date_from, datetime.combine(allocation.date_from, time.min)
            )
            end = leave.date_to
            if allocation.date_to:
                end = min(end, datetime.combine(allocation.date_to, time.max))
            if start > end or remaining <= 0:
                continue
            part = whole
            if (start, end) != (leave.date_from, leave.date_to):
                part = employee._get_calendar_attendances(
                    start.replace(tzinfo=pytz.UTC), end.replace(tzinfo=pytz.UTC)
                )["hours" if by_hour else "days"]
            taken = min(part, remaining, needed)
            left[allocation] -= taken
            needed -= taken
        return needed

    def _hpe_leave_check_rules(self, leave_type, new_leave, authorization=False):
        """Refuse an overlap, worked time, a missing balance and a mandatory day.

        Odoo checks the same at create, but its texts may name employees.
        """
        self._hpe_leave_check_overlap(new_leave)
        self._hpe_leave_check_worked(new_leave)
        if authorization:
            self._hpe_authorization_check_day(new_leave)
            self._hpe_authorization_check_left(new_leave)
        needs_balance = leave_type.requires_allocation
        if needs_balance and not self._hpe_leave_has_balance(new_leave):
            raise HpeUserError(
                self.env._("You do not have enough balance for this time off type.")
            )
        if new_leave.has_mandatory_day:
            raise HpeUserError(
                self.env._("These dates include a mandatory working day.")
            )

    def _hpe_leave_check_document(self, leave_type, upload):
        """Return (name, mimetype, content) of the upload, or None without one.

        The upload is a stream: it can be read only once, so callers reuse the result.
        """
        if upload is None:
            if leave_type.support_document:
                raise HpeUserError(
                    self.env._(
                        "Please attach a supporting document for this time off type."
                    )
                )
            return None
        # sudo: no ACL on the company settings; one number of the own company is read
        max_mb = self.sudo().company_id.hpe_max_upload_mb
        return validate_upload(upload, max_bytes=max_mb * 1024 * 1024)

    def _hpe_leave_lock(self):
        """Let the requests of one employee run one after the other.

        SELECT ... FOR UPDATE is not enough: the second request would wait, then go on
        with its old view of the data and miss the first leave. After an update of the
        row PostgreSQL refuses the second one, and Odoo runs it again from the start.
        """
        self.env.cr.execute(
            SQL("UPDATE hr_employee SET id = id WHERE id = %s", self.id)
        )

    def _hpe_leave_create(self, values, upload=None, authorization=False):
        """Create the checked request of this employee and return its id.

        Raises HpeUserError with a fixed text when the request is refused.
        """
        self.ensure_one()
        self._hpe_leave_lock()
        _type_id, vals, _new_leave, document = self._hpe_leave_check(
            values, upload=upload, authorization=authorization
        )
        try:
            with self.env.cr.savepoint():
                # sudo: no ACL on hr.leave; the values are the checked ones only and the
                # employee is always self
                leave = (
                    self.env["hr.leave"].sudo().create({**vals, "employee_id": self.id})
                )
                if document:
                    self._hpe_leave_attach(leave, document)
        except UserError as error:
            # The native text may name employees: it goes to the log, never to the page.
            _logger.info("time off create refused: %s", error)
            if authorization:
                raise HpeUserError(
                    self.env._(
                        "Your authorization request could not be submitted. "
                        "Please check the date and the times and try again."
                    )
                ) from None
            raise HpeUserError(
                self.env._(
                    "Your time off request could not be submitted. "
                    "Please check the dates and try again."
                )
            ) from None
        return leave.id

    def _hpe_leave_attach(self, leave, document):
        filename, mimetype, content = document
        # sudo: no ACL on hr.leave; the file is linked to the leave just created
        self.env["ir.attachment"].sudo().create(
            {
                "name": filename,
                "raw": content,
                "mimetype": mimetype,
                "res_model": "hr.leave",
                "res_id": leave.id,
            }
        )

    def _hpe_leave_locked_error(self):
        return HpeUserError(
            self.env._(
                "This request can no longer be changed from the portal. "
                "Please contact HR."
            )
        )

    def _hpe_leave_withdraw(self, leave_id):
        """Withdraw an own request nobody approved yet; it stays in the list.

        Return False if it is not found; raise HpeUserError if it is too late.
        """
        self.ensure_one()
        leave = self._hpe_find_own_leave(leave_id)
        if not leave:
            return False
        if leave.hpe_withdrawn and leave.state == "cancel":
            # A second click
            return True
        if not self._hpe_leave_can_withdraw(leave):
            raise self._hpe_leave_locked_error()
        try:
            # An approval or a second click at the same moment changes the same row:
            # PostgreSQL refuses the later one, and Odoo runs it again from the start.
            with self.env.cr.savepoint():
                # Nobody needs the files any more, and they can be medical
                self._hpe_leave_own_documents(leave).unlink()
                leave.hpe_withdrawn = True
                leave._force_cancel(
                    self.env._("The employee withdrew this request."), "mail.mt_note"
                )
        except UserError as error:
            _logger.info("time off withdraw refused: %s", error)
            raise self._hpe_leave_locked_error() from None
        return True

    def _hpe_leave_cancel(self, leave_id, reason=None):
        """Cancel an own request that has an approval, and keep the reason as a note.

        Return False if it is not found; raise HpeUserError if it is too late.
        """
        self.ensure_one()
        leave = self._hpe_find_own_leave(leave_id)
        if not leave:
            return False
        if reason and len(reason) > HPE_LEAVE_REASON_MAX:
            raise HpeUserError(
                self.env._("The reason is too long. The maximum is 500 characters.")
            )
        # Odoo allows every transition under sudo: this check is the only one.
        if not self._hpe_leave_can_cancel(leave):
            raise self._hpe_leave_locked_error()
        try:
            # Odoo posts the reason before it writes the state, so both are undone
            # together. Two changes at the same moment: as in _hpe_leave_withdraw.
            # Without a reason Odoo tells no approver, so there is always one.
            with self.env.cr.savepoint():
                leave._action_user_cancel(
                    reason or self.env._("The employee gave no reason.")
                )
        except UserError as error:
            _logger.info("time off cancel refused: %s", error)
            raise self._hpe_leave_locked_error() from None
        return True

    def _hpe_leave_preview(self, values, authorization=False):
        """Return the duration Odoo will count for the posted values, creating nothing.

        An answer for the page: {"ok": True, display, days, hours} or
        {"ok": False, "message": fixed text}. A type with an allocation also gives its
        "balance" on the first day, which can differ from today's; for an authorization
        that is what is left in its month, "" for a month without a quota.
        """
        self.ensure_one()
        try:
            new_leave = self._hpe_leave_check(
                values, full=False, authorization=authorization
            )[2]
            result = {
                "ok": True,
                "display": self._hpe_leave_duration_text(new_leave),
                "days": new_leave.number_of_days,
                "hours": new_leave.number_of_hours,
            }
            if authorization:
                leave_type = new_leave.holiday_status_id
                left = self._hpe_authorization_left(
                    leave_type, new_leave.request_date_from
                )
                if leave_type.requires_allocation:
                    result["balance"] = left["text"] if left else ""
                return result
            balance = self._hpe_leave_balance_text(new_leave)
            return {**result, "balance": balance} if balance else result
        except HpeUserError as error:
            return {"ok": False, "message": str(error)}
        except OperationalError:
            # Odoo runs the request again after a serialization failure.
            raise
        except Exception:
            _logger.exception("time off preview failed")
            return {
                "ok": False,
                "message": self.env._("The duration could not be calculated."),
            }
