"""Security of the attendance rules of spec 018 (fourth round)."""

from datetime import timedelta

from freezegun import freeze_time

from odoo import Command, fields
from odoo.tests import tagged

from .common import (
    ALEXANDRIA,
    WORK_DAYS,
    HpeAttendanceHttpCommon,
    HpeShiftCommon,
)
from .test_attendance_controller import CHECK, PAGE, HpeAttendancePageMixin

ADDON_LOGGER = "odoo.addons.hr_portal_eg_attendance"
SETTINGS = (
    "hpe_check_in_early_minutes",
    "hpe_several_check_ins",
    "hpe_location_retention_days",
)
NOON = "2026-12-16 12:00"


@tagged("post_install", "-at_install", "hpe_security")
class TestAttendanceRulesOwner(HpeShiftCommon):
    """Whose data and whose company decide; with a frozen clock."""

    def _status(self, moment=NOON, **context):
        employee = self.employee_a.with_user(self.user_a).with_context(**context)
        with freeze_time(self._hpe_at(moment)):
            status = employee._hpe_attendance_status()
            shifts = employee._hpe_attendance_shifts()
            page = employee._hpe_attendance_page_values()
        return status, shifts, page

    def test_data_of_a_colleague_has_no_effect(self):
        before = self._status()
        self.assertIs(before[0]["refusal"], False)
        colleague = self.employee_b
        # Everything that would refuse the check-in, if it were the employee's own
        self.env["hr.attendance"].create(
            [
                {
                    "employee_id": colleague.id,
                    "check_in": self._hpe_at(f"{day} 08:00"),
                    "check_out": out and self._hpe_at(f"{day} {out}"),
                }
                for day, out in (("2026-12-16", "09:00"), ("2026-12-15", "16:00"))
            ]
        )
        self.env["resource.calendar.leaves"].create(
            {
                "name": "HPE colleague",
                "resource_id": colleague.resource_id.id,
                "calendar_id": self.schedule.id,
                "date_from": self._hpe_at("2026-12-16 08:00"),
                "date_to": self._hpe_at("2026-12-16 16:00"),
            }
        )
        self.assertEqual(self._status(), before)
        colleague.resource_calendar_id = self._hpe_schedule([("5", 8, 16)])
        self.assertEqual(self._status(), before)
        self._hpe_attendances(colleague).unlink()
        self._hpe_check_at(
            "2026-12-15 08:00",
            employee=colleague.with_user(self.user_b),
            lat=ALEXANDRIA[0],
            lon=ALEXANDRIA[1],
        )
        self.assertEqual(self._status(), before)

    def test_settings_of_another_company_have_no_effect(self):
        self.company_b.write(dict(zip(SETTINGS, (720, True, 30), strict=True)))
        self.user_a.company_ids = [Command.link(self.company_b.id)]
        # The session may name another company: the one of the employee decides
        for companies in (
            [self.company_a.id],
            [self.company_b.id],
            [self.company_b.id, self.company_a.id],
        ):
            with self.subTest(companies=companies):
                context = {"allowed_company_ids": companies}
                status, _shifts, page = self._status("2026-12-16 06:30", **context)
                self.assertEqual(status["refusal"][0], "too_early")
                self.assertIs(page["confirm_check_out"], True)
        self.assertTrue(self._hpe_check_at("2026-12-16 08:00")["ok"])
        self.assertTrue(self._hpe_check_at("2026-12-16 09:00", "check_out")["ok"])
        status = self._status(allowed_company_ids=[self.company_b.id])[0]
        self.assertEqual(status["refusal"][0], "already_today")

    def test_nothing_personal_in_logs(self):
        with self.assertNoLogs(ADDON_LOGGER, "DEBUG"):
            self._hpe_check_at("2026-12-15 06:00")
            self._hpe_check_at("2026-12-15 08:00")
            # Ends the forgotten day, then a refusal of every kind
            self._hpe_check_at("2026-12-16 08:00")
            self._hpe_check_at("2026-12-16 08:10")
            self._hpe_check_at("2026-12-18 08:00", "check_out")
            self._status()


@tagged("post_install", "-at_install", "hpe_security")
class TestAttendanceRulesSecurity(HpeAttendancePageMixin, HpeAttendanceHttpCommon):
    def _day_off(self, employee):
        """A fixed schedule that has no work around today."""
        far_day = str((employee._hpe_today().weekday() + 3) % 7)
        employee.resource_calendar_id = self._hpe_schedule([(far_day, 8, 16)])

    def test_values_of_the_request_ignored(self):
        self._day_off(self.employee_a)
        self.employee_b.work_location_id = self.loc_cairo
        self._hpe_login("hpe_emp_a")
        extra = {
            "employee_id": str(self.employee_b.id),
            "company_id": str(self.company_b.id),
            "date": "2026-12-16",
            "several": "1",
            "hpe_several_check_ins": "1",
            "now": "2026-12-16 10:00:00",
            "refusal": "",
        }
        result = self._hpe_post(CHECK, self._position(**extra)).json()
        self.assertEqual(result["code"], "day_off")
        self.assertFalse(self._attendances(self.employee_a))
        self.assertFalse(self._attendances(self.employee_b))
        # A page with the same values in the address
        query = "&".join(f"{name}={value}" for name, value in extra.items())
        page = self.url_open(f"{PAGE}?{query}", allow_redirects=False).text
        self.assertIn("Today is not a working day for you.", page)
        self.assertNotIn("o_hpe_punch", page)
        # And the rule of one a day
        self.employee_a.resource_calendar_id = self.employee_b.resource_calendar_id
        for action, code in (
            ("check_in", "checked_in"),
            ("check_out", "checked_out"),
            ("check_in", "already_today"),
        ):
            result = self._hpe_post(CHECK, self._position(action, **extra)).json()
            self.assertEqual(result["code"], code)
        self.assertEqual(len(self._attendances(self.employee_a)), 1)

    def test_customer_visitor_and_revoked(self):
        self.assertRedirectsToLogin(PAGE)
        self.env["hr.attendance"].create(
            {
                "employee_id": self.employee_a.id,
                "check_in": fields.Datetime.now() - timedelta(hours=30),
            }
        )
        group = self.env.ref("hr_portal_eg.group_hpe_employee")
        self.user_a.group_ids = [Command.unlink(group.id)]
        for login in ("hpe_customer", "hpe_emp_a"):
            with self.subTest(login=login):
                self._hpe_login(login)
                for url in (PAGE, PAGE + "?month=previous"):
                    response = self.url_open(url, allow_redirects=False)
                    self.assertEqual(response.status_code, 303)
                    self.assertNotIn("You did not check out", response.text)
                for action in ("check_in", "check_out"):
                    result = self._hpe_post(CHECK, self._position(action)).json()
                    self.assertEqual(result["code"], "no_access")
        attendance = self._attendances(self.employee_a)
        self.assertEqual(len(attendance), 1)
        self.assertFalse(attendance.check_out)

    def test_private_methods_not_callable(self):
        ids = self.employee_a.ids
        attendance = self.env["hr.attendance"].create(
            {
                "employee_id": self.employee_a.id,
                "check_in": fields.Datetime.now() - timedelta(hours=30),
            }
        )
        for method, args in (
            ("_hpe_attendance_status", []),
            ("_hpe_attendance_shifts", []),
            ("_hpe_attendance_end_left_open", [attendance.id]),
            ("_hpe_attendance_page_values", ["previous"]),
            ("_hpe_attendance_card_texts", [{}]),
            ("_hpe_check_in_refusal", [[], {}, []]),
            ("_hpe_missed_dates", [attendance.id]),
        ):
            with self.subTest(method=method):
                self.assertCallKwDenied(
                    "hpe_emp_a", "hr.employee", method, [ids, *args]
                )
        self.assertCallKwDenied(
            "hpe_emp_a", "hr.attendance", "_hpe_is_missed", [attendance.ids]
        )
        self.assertFalse(attendance.check_out)

    def test_settings_not_readable_or_writable_by_rpc(self):
        # Odoo lets a portal user read the own company, so the fields need a group
        company = self.company_a
        for login in ("hpe_emp_a", "hpe_customer"):
            for name in SETTINGS:
                for method, args in (
                    ("read", [company.ids, [name]]),
                    ("search_read", [[(name, "=", True)], ["name"]]),
                    ("write", [company.ids, {name: 5}]),
                ):
                    with self.subTest(login=login, field=name, method=method):
                        self.assertCallKwDenied(login, "res.company", method, args)
            self.assertCallKwDenied(
                login, "res.config.settings", "create", [{SETTINGS[1]: True}]
            )
        self.assertEqual([company[name] for name in SETTINGS], [60, False, 180])

    def test_opening_the_page_writes_nothing(self):
        self.employee_a.resource_calendar_id = self._hpe_schedule(
            [(day, 0, 24) for day in (*WORK_DAYS, "4", "5")]
        )
        attendance = self.env["hr.attendance"].create(
            {
                "employee_id": self.employee_a.id,
                "check_in": fields.Datetime.now() - timedelta(hours=40),
            }
        )
        self.env.flush_all()
        before = attendance.read()
        messages = len(attendance.message_ids)
        self._hpe_login("hpe_emp_a")
        for url in (PAGE, PAGE + "?month=previous", "/my/ess"):
            response = self.url_open(url, allow_redirects=False)
            self.assertEqual(response.status_code, 200)
            if url != PAGE + "?month=previous":
                self.assertIn("You did not check out on", response.text)
        self.env.invalidate_all()
        self.assertEqual(attendance.read(), before)
        self.assertEqual(len(attendance.message_ids), messages)
        self.assertEqual(self._attendances(self.employee_a), attendance)
