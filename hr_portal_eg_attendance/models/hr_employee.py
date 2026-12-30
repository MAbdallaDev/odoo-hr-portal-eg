import logging
from datetime import timedelta, timezone
from decimal import Decimal

import psycopg2

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.fields import Domain
from odoo.tools import SQL
from odoo.tools.misc import format_date, format_datetime, format_duration, format_time

from odoo.addons.hr_portal_eg.tools.validation import parse_float, parse_int

from ..tools.geo import MAX_FUTURE_SKEW_MS, MAX_POSITION_AGE_MS, haversine_m
from ..tools.shifts import DAY

_logger = logging.getLogger(__name__)

HPE_CHECK_ACTIONS = ("check_in", "check_out")
HPE_MAX_POSITION_TS = 4102444800000
HPE_MAX_ACCURACY_INPUT = 100000
HPE_PAGE_ROW_LIMIT = 700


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


def _hpe_hours_text(hours):
    """Worked hours as "8:06": format_duration gives "08:06" (gap G-L1-121)."""
    whole, minutes = format_duration(hours or 0.0).split(":")
    return f"{int(whole)}:{minutes}"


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
            "checked_out_external": self.env._(
                "You are checked out away from your work location. HR sees it as "
                "external work."
            ),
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
            "stale_position": self.env._(
                "Your device sent an old reading of your location, so nothing was "
                "recorded. Please try again."
            ),
            "already_checked_in": self.env._("You are already checked in."),
            "not_checked_in": self.env._("You are not checked in."),
            "already_today": self.env._(
                "You already checked in and out today. If this is a mistake, please "
                "contact HR."
            ),
            "too_early": self.env._("Check-in opens at %(time)s."),
            "too_late": self.env._("Check-in closed at %(time)s. Please contact HR."),
            "day_off": self.env._(
                "Today is not a working day for you. If you are working today, please "
                "contact HR."
            ),
            "public_holiday": self.env._(
                "Today is a public holiday. If you are working today, please contact "
                "HR."
            ),
            "time_off": self.env._(
                "You have approved time off today. If you are working today, please "
                "contact HR."
            ),
            "missed_check_out": self.env._(
                "You did not check out on %(date)s. Please contact HR."
            ),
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
                "You are %(distance)s away from %(location)s. "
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

    def _hpe_attendance_inputs(
        self, action, latitude, longitude, accuracy, position_ts
    ):
        """Steps 1-3: parse the raw inputs.

        Returns (code, values): the refusal code or False, and the parsed
        latitude, longitude and accuracy.
        """
        if action not in HPE_CHECK_ACTIONS:
            return "invalid_action", {}
        try:
            latitude = parse_float(_hpe_number_text(latitude), -90, 90)
            longitude = parse_float(_hpe_number_text(longitude), -180, 180)
        except UserError:
            return "invalid_position", {}
        try:
            accuracy = parse_float(
                _hpe_number_text(accuracy), 0, HPE_MAX_ACCURACY_INPUT
            )
        except UserError:
            return "invalid_accuracy", {}
        try:
            position_ts = parse_int(
                _hpe_number_text(position_ts), 0, HPE_MAX_POSITION_TS
            )
        except UserError:
            return "invalid_timestamp", {}
        # Server clock and position time, both UTC in ms
        now = fields.Datetime.now().replace(tzinfo=timezone.utc)
        age = int(now.timestamp() * 1000) - position_ts
        if age > MAX_POSITION_AGE_MS:
            return "stale_position", {}
        if age < -MAX_FUTURE_SKEW_MS:
            return "invalid_timestamp", {}
        return False, {
            "latitude": latitude,
            "longitude": longitude,
            "accuracy": accuracy,
        }

    def _hpe_attendance_decide(self, usable, latitude, longitude, accuracy, state):
        """Step 7: the nearest geofenced location decides; a location without
        geofence is the fallback (D15).

        Returns (matched, distance, refusal): the accepted location and its
        rounded distance, or False and the refusal result.
        """
        geofenced = usable.filtered("hpe_geofence_enabled")
        distances = {
            location.id: haversine_m(
                latitude, longitude, location.hpe_latitude, location.hpe_longitude
            )
            for location in geofenced
        }
        geofenced = geofenced.sorted(
            lambda location: (distances[location.id], location.id)
        )
        nearest = geofenced[:1]
        distance = round(distances[nearest.id]) if nearest else 0
        accuracy_ok = not nearest or accuracy <= nearest.hpe_max_accuracy_m
        if nearest and accuracy_ok and distance <= nearest.hpe_radius_m:
            return nearest, distance, False
        open_locations = usable - geofenced
        if open_locations:
            return open_locations[0], 0, False
        refusal = {
            "state": state,
            "location_name": nearest._hpe_local_name(),
            "distance_m": distance,
            # Surely outside: a weak position near the location is not
            "external": distance > nearest.hpe_radius_m + (not accuracy_ok) * accuracy,
        }
        if not accuracy_ok:
            params = {"accuracy": round(accuracy), "max": nearest.hpe_max_accuracy_m}
            return (
                False,
                distance,
                self._hpe_attendance_result(
                    "low_accuracy", False, params=params, **refusal
                ),
            )
        params = {
            "distance": self._hpe_distance_text(distance),
            "location": nearest._hpe_local_name(),
            "radius": nearest.hpe_radius_m,
        }
        return (
            False,
            distance,
            self._hpe_attendance_result("outside", False, params=params, **refusal),
        )

    def _hpe_distance_text(self, metres):
        """Return "350 m", "2.4 km" or "164 km"."""
        if metres < 1000:
            return self.env._("%(metres)s m", metres=metres)
        kilometres = metres / 1000
        digits = 1 if kilometres < 10 else 0
        return self.env._("%(kilometres)s km", kilometres=f"{kilometres:.{digits}f}")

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
        dict and never raises for business reasons. Nothing is written before
        step 8.
        """
        self.ensure_one()
        # 1-3. Action, position, accuracy and position time
        code, values = self._hpe_attendance_inputs(
            action, latitude, longitude, accuracy, position_ts
        )
        if code:
            return self._hpe_attendance_result(code, False)
        # sudo: no ACL for portal employees; bounded by self.id and the checks above.
        employee = self.sudo()
        # 4. Waiting row lock, so two taps cannot open two attendances (D7)
        self.env.cr.execute(
            SQL("SELECT id FROM hr_employee WHERE id = %s FOR UPDATE", employee.id)
        )
        employee.invalidate_recordset(["last_attendance_id", "attendance_state"])
        # 5. State, working day and time against the action (spec 018, D21)
        status = self._hpe_attendance_status()
        state = status["state"]
        refusal = False
        if action == "check_in":
            refusal = status["refusal"]
            if state == "checked_in":
                refusal = ("already_checked_in", {})
        elif status["left_open"]:
            date = format_date(self.env, status["left_open"].date)
            refusal = ("missed_check_out", {"date": date})
        elif state == "checked_out":
            refusal = ("not_checked_in", {})
        if refusal:
            code, params = refusal
            return self._hpe_attendance_result(code, False, params=params, state=state)
        # 6. Allowed locations, then those ready for a punch
        locations = employee._hpe_allowed_work_locations()
        if not locations:
            return self._hpe_attendance_result("no_location", False, state=state)
        usable = locations.filtered(lambda location: location._hpe_is_usable())
        if not usable:
            return self._hpe_attendance_result(
                "location_not_configured", False, state=state
            )
        # 7. Decision
        matched, distance, refusal = self._hpe_attendance_decide(
            usable, values["latitude"], values["longitude"], values["accuracy"], state
        )
        external = refusal and action == "check_out" and refusal["external"]
        if external:
            # The work day can end at a customer: accepted and marked (019, decision 41)
            matched = usable.browse()
        elif refusal:
            refusal.pop("external")
            return refusal
        # 8. Open or close the native attendance; a native refusal undoes the
        # savepoint and answers the fixed "error" text (S-12).
        # HR reads the stored location in the backend: the normal name, no translation.
        geo_information = {
            "mode": "hpe_portal",
            "location": "External work" if external else matched.name,
            "latitude": values["latitude"],
            "longitude": values["longitude"],
            "ip_address": ip_address if isinstance(ip_address, str) else False,
            "browser": browser[:255] if isinstance(browser, str) else False,
        }
        prefix = "hpe_in_" if action == "check_in" else "hpe_out_"
        marks = {} if action == "check_in" else {"hpe_out_external": bool(external)}
        try:
            with self.env.cr.savepoint():
                if status["left_open"]:
                    # Only an accepted check-in ends a forgotten attendance (D24)
                    self._hpe_attendance_end_left_open(status["left_open"])
                attendance = employee._attendance_action_change(geo_information)
                attendance.write(
                    {
                        prefix + "work_location_id": matched.id,
                        prefix + "distance_m": distance,
                        prefix + "accuracy_m": round(values["accuracy"]),
                        **marks,
                    }
                )
        except (UserError, ValidationError):
            # No coordinates in the log.
            _logger.warning(
                "Portal %s of employee %s was refused by hr_attendance.",
                action,
                employee.id,
            )
            return self._hpe_attendance_result("error", False, state=state)
        # 9. Success
        employee.invalidate_recordset(["last_attendance_id", "attendance_state"])
        if action == "check_in":
            return self._hpe_attendance_result(
                "checked_in",
                True,
                params={"location": matched._hpe_local_name()},
                state=employee.attendance_state,
                location_name=matched._hpe_local_name(),
                distance_m=distance,
            )
        return self._hpe_attendance_result(
            "checked_out_external" if external else "checked_out",
            True,
            state=employee.attendance_state,
            location_name=not external and matched._hpe_local_name(),
            distance_m=distance,
        )

    def _hpe_attendance_since(self, attendance, today):
        """Check-in time of an open attendance: the time alone when it is dated
        today in the employee's timezone, otherwise the date and the time."""
        tz = attendance.employee_id._get_tz()
        if attendance.date == today:
            return format_time(
                self.env, attendance.check_in, tz=tz, time_format="short"
            )
        return format_datetime(self.env, attendance.check_in, tz=tz, dt_format="short")

    def _hpe_attendance_row(self, attendance, tz, missed=False):
        """One line of the page; a forgotten check-out has no time and no hours."""
        return {
            "check_in": format_time(
                self.env, attendance.check_in, tz=tz, time_format="short"
            ),
            "check_out": not missed
            and attendance.check_out
            and format_time(self.env, attendance.check_out, tz=tz, time_format="short"),
            "hours": not missed and _hpe_hours_text(attendance.worked_hours),
            "location": attendance.hpe_in_work_location_id._hpe_local_name() or False,
            "missed": missed,
            "external": not missed and attendance.hpe_out_external,
        }

    def _hpe_week_label(self, start, today):
        """ "This week", "Last week", or the week by the month of its middle day, so
        that a week over two months is counted once."""
        env = self.env
        weeks_ago = (today - start).days // 7
        if not weeks_ago:
            return env._("This week")
        if weeks_ago == 1:
            return env._("Last week")
        middle = start + timedelta(days=3)
        labels = (
            env._("First week of %(month)s"),
            env._("Second week of %(month)s"),
            env._("Third week of %(month)s"),
            env._("Fourth week of %(month)s"),
            env._("Fifth week of %(month)s"),
        )
        month = format_date(env, middle, date_format="LLLL")
        return labels[(middle.day - 1) // 7] % {"month": month}

    def _hpe_attendance_periods(self, today):
        """The days of the history: [(label, start, [days])], the newest first.

        Whole weeks up to today, back to the week with the first day of last month,
        but not before the employee was here (spec 019, decision 23). The caller
        passes the own employee under sudo.
        """
        lang = self.env["res.lang"]._lang_get(self.env.lang or "en_US")
        [[first_date]] = self.env["hr.attendance"]._read_group(
            Domain("employee_id", "=", self.id), aggregates=["date:min"]
        )
        dates = [today, first_date, *self.version_ids.mapped("date_version")]
        known = min(filter(None, dates))
        oldest = max((today.replace(day=1) - DAY).replace(day=1), known)
        start = today - (today.weekday() + 1 - int(lang.week_start or 7)) % 7 * DAY
        weeks = []
        stop = today
        while stop >= oldest:
            days = [stop - n * DAY for n in range((stop - start).days + 1)]
            days = [day for day in days if day >= known]
            weeks.append((self._hpe_week_label(start, today), start, days))
            start, stop = start - 7 * DAY, start - DAY
        return weeks

    def _hpe_attendance_day(self, day, rows, hours, plan, is_today):
        """One day of the history: worked, off with a reason, or without attendance."""
        env = self.env
        reason, names = plan
        counted = any(not row["missed"] for row in rows)
        status, tone = False, False
        if not rows:
            if reason in ("time_off", "public_holiday"):
                status, tone = ", ".join(names), "off"
                names = []
            elif is_today:
                status, tone = env._("Not checked in"), "free"
            else:
                status, tone = env._("No attendance"), "absent"
        return {
            "date": format_date(env, day, date_format="EEEE d MMMM"),
            "total": counted and _hpe_hours_text(hours),
            "rows": rows,
            "status": status,
            "tone": tone,
            "absences": names,
        }

    def _hpe_attendance_page_values(self):
        """Plain values of the attendance page; spec 004, contracts/methods.md §3.3,
        and spec 019, decision 23."""
        self.ensure_one()
        env = self.env
        # sudo: no ACL for portal employees; domain pinned to self.id
        employee = self.sudo()
        tz = employee._get_tz()
        today = self._hpe_today()
        status = self._hpe_attendance_status()
        first = today.replace(day=1)
        periods = employee._hpe_attendance_periods(today)
        attendances = employee.env["hr.attendance"].search(
            Domain("employee_id", "=", self.id)
            & Domain("date", ">=", periods[-1][1])
            & Domain("date", "<=", today),
            order="check_in desc, id desc",
            limit=HPE_PAGE_ROW_LIMIT,
        )
        rows_by_day = {}
        hours_by_day = {}
        for attendance in attendances:
            day = attendance.date
            missed = attendance == status["left_open"] or attendance._hpe_is_missed()
            rows_by_day.setdefault(day, []).append(
                self._hpe_attendance_row(attendance, tz, missed)
            )
            hours_by_day[day] = hours_by_day.get(day, 0.0) + (
                0.0 if missed else attendance.worked_hours or 0.0
            )
        plans = employee._hpe_attendance_days(
            [day for _label, _start, days in periods for day in days]
        )
        # A day off is a line only when the employee worked on it
        periods = [
            (label, shown)
            for label, _start, days in periods
            if (
                shown := [
                    day
                    for day in days
                    if day in rows_by_day or plans[day][0] != "day_off"
                ]
            )
        ]
        weeks = [
            {
                "label": label,
                "dates": f"{format_date(env, days[-1])} - {format_date(env, days[0])}",
                "total": _hpe_hours_text(
                    sum(hours_by_day.get(day, 0.0) for day in days)
                ),
                "days": [
                    self._hpe_attendance_day(
                        day,
                        rows_by_day.get(day, []),
                        hours_by_day.get(day, 0.0),
                        plans[day],
                        day == today,
                    )
                    for day in days
                ],
            }
            for label, days in periods
        ]

        def month_hours(start, end):
            return _hpe_hours_text(
                sum(hours for day, hours in hours_by_day.items() if start <= day <= end)
            )

        open_attendance = status["open"]
        locations = employee._hpe_allowed_work_locations()
        messages = self._hpe_attendance_messages()
        refusal = status["refusal"]
        return {
            "state": status["state"],
            # The words of the card: "Checked out at 16:03", "Day off", ...
            "status": status["state"] == "checked_out"
            and self._hpe_attendance_card_texts(status)[0],
            "since": bool(open_attendance)
            and self._hpe_attendance_since(open_attendance, today),
            "since_location": open_attendance.hpe_in_work_location_id._hpe_local_name()
            or False,
            "can_punch": bool(locations),
            "can_check_in": bool(locations)
            and status["state"] == "checked_out"
            and not refusal,
            "refusal": refusal and messages[refusal[0]] % refusal[1],
            "missed": [
                messages["missed_check_out"] % {"date": format_date(env, day)}
                for day in status["missed"]
            ],
            # With several a day a mistake is easy to repair: no question (FR-038)
            "confirm_check_out": not employee.company_id.hpe_several_check_ins,
            "has_authorizations": self._hpe_has_authorizations(),
            "location_names": [location._hpe_local_name() for location in locations],
            "today_rows": rows_by_day.get(today, []),
            "today_total": _hpe_hours_text(hours_by_day.get(today, 0.0)),
            "month_label": format_date(env, first, date_format="LLLL yyyy"),
            "month_total": month_hours(first, today),
            # Also before the first check-in: days without attendance are days too
            "has_history": bool(weeks),
            "weeks": weeks,
        }

    def _hpe_attendance_status_card(self):
        """Dashboard card of the attendance state; spec 018, contracts/methods.md
        §12.5."""
        self.ensure_one()
        status = self._hpe_attendance_status()
        card = {
            "key": "attendance_status",
            "sequence": 30,
            "title": self.env._("Attendance"),
            "url": "/my/ess/attendance",
            "tone": "neutral",
        }
        if status["state"] == "checked_in":
            attendance = status["open"]
            since = self._hpe_attendance_since(attendance, self._hpe_today())
            card.update(
                value=self.env._("Checked in since %(time)s", time=since),
                subtitle=attendance.hpe_in_work_location_id._hpe_local_name(),
                tone="success",
            )
            return card
        card["value"], card["subtitle"] = self._hpe_attendance_card_texts(status)
        if status["missed"]:
            card.update(
                subtitle=self._hpe_attendance_messages()["missed_check_out"]
                % {"date": format_date(self.env, status["missed"][0])},
                tone="warning",
            )
        return card

    def _hpe_attendance_card_texts(self, status):
        """Value and second line of the card for somebody who is not at work."""
        if not status["refusal"]:
            # The page has no button without a location: do not invite to check in.
            invite = self._hpe_allowed_work_locations()
            return (
                self.env._("Not checked in"),
                self.env._("Tap to check in") if invite else "",
            )
        code, params = status["refusal"]
        if code == "too_early":
            return (
                self.env._("Not checked in"),
                self._hpe_attendance_messages()[code] % params,
            )
        if code == "too_late":
            return (
                self.env._("Not checked in"),
                self.env._("Check-in is closed for today"),
            )
        if code == "already_today":
            last = status["last"]
            tz = last.employee_id._get_tz()
            time = format_time(self.env, last.check_out, tz=tz, time_format="short")
            return self.env._("Checked out at %(time)s", time=time), ""
        return {
            "day_off": self.env._("Day off"),
            "public_holiday": self.env._("Public holiday"),
            "time_off": self.env._("Time off"),
        }[code], ""

    def _hpe_service_tiles(self):
        tiles = super()._hpe_service_tiles()
        tiles.append(
            {
                "key": "attendance",
                "sequence": 40,
                "title": self.env._("Attendance"),
                "url": "/my/ess/attendance",
                "icon": "fa-clock-o",
                "badge": False,
            }
        )
        return tiles

    def _hpe_dashboard_cards(self):
        cards = super()._hpe_dashboard_cards()
        try:
            cards.append(self._hpe_attendance_status_card())
        except psycopg2.Error:
            # The transaction is aborted: Odoo has to retry or fail the request.
            raise
        except Exception:
            # deliberate: a card must never break the portal
            _logger.exception("Attendance card failed for employee %s", self.id)
        return cards
