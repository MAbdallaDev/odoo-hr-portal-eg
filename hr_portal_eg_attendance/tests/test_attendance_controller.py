import re
import time
from datetime import date, datetime, timedelta
from unittest.mock import patch

import psycopg2
from lxml import html

from odoo import fields
from odoo.tests import tagged
from odoo.tools import file_open, mute_logger
from odoo.tools.misc import format_date

from odoo.addons.hr_portal_eg_attendance.models.hr_employee import HrEmployee
from odoo.addons.hr_portal_eg_attendance.models.hr_employee_shifts import (
    HrEmployee as HrEmployeeShifts,
)

from .common import CAIRO, HpeAttendanceHttpCommon

PAGE = "/my/ess/attendance"
CHECK = "/my/ess/attendance/check"
CONTROLLER_LOGGER = "odoo.addons.hr_portal_eg_attendance.controllers.portal"
GENERIC_ERROR = "Something went wrong. Please try again or contact HR."
NO_ACCESS = (
    "Your account does not have access to Employee Self-Service. Please contact HR."
)


class HpeAttendancePageMixin:
    def _position(self, action="check_in", lat=None, **values):
        return {
            "action": action,
            "latitude": str(CAIRO[0] if lat is None else lat),
            "longitude": str(CAIRO[1]),
            "accuracy": "10",
            "position_ts": str(int(time.time() * 1000)),
            **values,
        }

    def _attendances(self, employee):
        return (
            self.env["hr.attendance"].sudo().search([("employee_id", "=", employee.id)])
        )

    def _page(self):
        response = self.url_open(PAGE, allow_redirects=False)
        self.assertEqual(response.status_code, 200)
        return response.text


@tagged("post_install", "-at_install")
class TestAttendanceController(HpeAttendancePageMixin, HpeAttendanceHttpCommon):
    def test_page_renders_for_employee(self):
        self._hpe_login("hpe_emp_a")
        page = self._page()
        self.assertIn("o_hpe_punch", page)
        self.assertIn("Check in", page)
        self.assertIn('data-action="check_in"', page)
        self.assertIn("Cairo HQ Test", page)

    def test_page_shows_check_out_when_checked_in(self):
        self.assertTrue(self._hpe_check(self.employee_a)["ok"])
        self._hpe_login("hpe_emp_a")
        page = self._page()
        self.assertIn('data-action="check_out"', page)
        self.assertIn("Check out", page)
        self.assertIn("Checked in since", page)
        self.assertIn('data-hpe-state="checked_in"', page)

    def test_page_is_not_cached(self):
        self._hpe_login("hpe_emp_a")
        response = self.url_open(PAGE, allow_redirects=False)
        self.assertEqual(response.headers.get("Cache-Control"), "no-store")

    def test_post_check_in_success_json(self):
        self._hpe_login("hpe_emp_a")
        response = self._hpe_post(CHECK, self._position())
        self.assertEqual(response.status_code, 200)
        self.assertIn("application/json", response.headers.get("Content-Type"))
        result = response.json()
        self.assertIs(result["ok"], True)
        self.assertEqual(result["code"], "checked_in")
        self.assertEqual(result["message"], "You are checked in at Cairo HQ Test.")
        self.assertEqual(result["state"], "checked_in")
        self.assertEqual(result["location_name"], "Cairo HQ Test")
        attendance = self._attendances(self.employee_a)
        self.assertEqual(len(attendance), 1)
        self.assertEqual(attendance.in_mode, "hpe_portal")

    def test_post_check_out_success_json(self):
        self.assertTrue(self._hpe_check(self.employee_a)["ok"])
        self._hpe_login("hpe_emp_a")
        result = self._hpe_post(CHECK, self._position("check_out")).json()
        self.assertEqual(result["code"], "checked_out")
        self.assertTrue(self._attendances(self.employee_a).check_out)

    def test_post_outside_returns_json_refusal(self):
        self._hpe_login("hpe_emp_a")
        far = self._hpe_offset_lat(CAIRO[0], 900)
        response = self._hpe_post(CHECK, self._position(lat=far))
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertIs(result["ok"], False)
        self.assertEqual(result["code"], "outside")
        self.assertEqual(result["location_name"], "Cairo HQ Test")
        self.assertFalse(self._attendances(self.employee_a))

    def test_post_invalid_values_return_json_refusal(self):
        self._hpe_login("hpe_emp_a")
        for values, code in (
            ({"action": "delete"}, "invalid_action"),
            ({"latitude": ""}, "invalid_position"),
            ({"latitude": "abc"}, "invalid_position"),
            ({"longitude": "0x10"}, "invalid_position"),
            ({"accuracy": "-1"}, "invalid_accuracy"),
            ({"position_ts": "now"}, "invalid_timestamp"),
            ({"position_ts": "0"}, "stale_position"),
        ):
            with self.subTest(values=values):
                result = self._hpe_post(CHECK, self._position(**values)).json()
                self.assertEqual(result["code"], code)
        data = self._position()
        del data["latitude"]
        self.assertEqual(self._hpe_post(CHECK, data).json()["code"], "invalid_position")
        self.assertFalse(self._attendances(self.employee_a))

    def test_post_values_as_file_parts(self):
        # A file part has no text value for kwargs.get: nothing is recorded.
        self._hpe_login("hpe_emp_a")
        data = self._position()
        latitude = data.pop("latitude")
        response = self.url_open(
            CHECK,
            data={**data, "csrf_token": self._hpe_csrf()},
            files={"latitude": ("", latitude)},
            allow_redirects=False,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["code"], "invalid_position")
        self.assertFalse(self._attendances(self.employee_a))

    def test_post_extra_fields_ignored(self):
        self._hpe_login("hpe_emp_a")
        result = self._hpe_post(
            CHECK,
            self._position(
                employee_id=str(self.employee_b.id),
                state="checked_out",
                company_id=str(self.company_b.id),
                distance="0",
            ),
        ).json()
        self.assertEqual(result["code"], "checked_in")
        self.assertEqual(len(self._attendances(self.employee_a)), 1)
        self.assertFalse(self._attendances(self.employee_b))

    def test_post_ip_and_browser_from_request(self):
        self._hpe_login("hpe_emp_a")
        self._hpe_post(
            CHECK, self._position(browser="evil", ip_address="6.6.6.6")
        ).json()
        attendance = self._attendances(self.employee_a)
        self.assertEqual(len(attendance), 1)
        self.assertNotEqual(attendance.in_browser, "evil")
        self.assertEqual(attendance.in_ip_address, "127.0.0.1")

    def test_post_without_csrf_is_400(self):
        self._hpe_login("hpe_emp_a")
        with mute_logger("odoo.http"):
            response = self.url_open(
                CHECK, data=self._position(), allow_redirects=False
            )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(self._attendances(self.employee_a))

    def test_get_check_route_is_405(self):
        self._hpe_login("hpe_emp_a")
        response = self.url_open(CHECK, allow_redirects=False)
        self.assertEqual(response.status_code, 405)
        self.assertFalse(self._attendances(self.employee_a))

    def test_customer_post_returns_no_access_json(self):
        attendance = self.env["hr.attendance"].sudo()
        before = attendance.search_count([])
        self._hpe_login("hpe_customer")
        response = self._hpe_post(CHECK, self._position())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "ok": False,
                "code": "no_access",
                "message": NO_ACCESS,
                "state": False,
                "location_name": False,
                "distance_m": False,
            },
        )
        self.assertEqual(attendance.search_count([]), before)

    def test_customer_page_redirects_with_notice(self):
        self._hpe_login("hpe_customer")
        response = self.url_open(PAGE, allow_redirects=False)
        self.assertEqual(response.status_code, 303)
        self.assertIn("/my?hpe_notice=no_access", response.headers["Location"])

    def test_unexpected_exception_returns_fixed_error(self):
        self._hpe_login("hpe_emp_a")
        with (
            patch.object(
                HrEmployee,
                "_hpe_attendance_check",
                side_effect=RuntimeError("secret detail"),
            ),
            self.assertLogs(CONTROLLER_LOGGER, level="ERROR") as logs,
        ):
            response = self._hpe_post(CHECK, self._position())
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual(result["code"], "error")
        self.assertEqual(result["message"], GENERIC_ERROR)
        self.assertIs(result["ok"], False)
        self.assertNotIn("secret", response.text)
        self.assertIn("Attendance check failed", logs.output[0])
        self.assertFalse(self._attendances(self.employee_a))

    def test_operational_error_is_reraised(self):
        self._hpe_login("hpe_emp_a")
        with (
            patch.object(
                HrEmployee,
                "_hpe_attendance_check",
                side_effect=psycopg2.OperationalError("secret detail"),
            ),
            mute_logger("odoo.http", CONTROLLER_LOGGER),
        ):
            response = self._hpe_post(CHECK, self._position())
        self.assertEqual(response.status_code, 500)
        self.assertNotIn('"code": "error"', response.text)
        self.assertNotIn("secret detail", response.text)

    def test_hpe_notice_not_needed(self):
        # The page shows results in place: an unknown notice code is not echoed.
        self._hpe_login("hpe_emp_a")
        response = self.url_open(
            PAGE + "?hpe_notice=<b>forged</b>", allow_redirects=False
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("forged", response.text)


@tagged("post_install", "-at_install")
class TestAttendanceTemplate(HpeAttendancePageMixin, HpeAttendanceHttpCommon):
    MESSAGE_KEYS = (
        "denied",
        "unavailable",
        "timeout",
        "unsupported",
        "insecure",
        "network",
        "sending",
    )

    def _section(self):
        page = self._page()
        start = page.index('<section class="o_hpe_page o_hpe_attendance"')
        return page[start : page.index("</section>", start)]

    def test_messages_present(self):
        self._hpe_login("hpe_emp_a")
        section = self._section()
        for key in self.MESSAGE_KEYS:
            self.assertIn(f'class="o_hpe_msg" data-key="{key}"', section)
        self.assertIn("Checking your location...", section)
        self.assertIn("Location permission is blocked.", section)

    def test_no_left_right_classes(self):
        self.assertTrue(self._hpe_check(self.employee_a)["ok"])
        self._hpe_login("hpe_emp_a")
        section = self._section()
        classes = " ".join(re.findall(r'class="([^"]*)"', section)).split()
        self.assertTrue(classes)
        for name in classes:
            self.assertNotIn(
                name, ("text-left", "text-right", "float-left", "float-right")
            )
            self.assertIsNone(re.match(r"^[mp][lr]-", name), name)

    def test_security_statement_texts(self):
        self._hpe_login("hpe_emp_a")
        section = self._section()
        self.assertIn("read only when you press the button", section)
        self.assertIn("can be faked", section)
        self.assertIn("Allowed locations:", section)

    def test_no_location_shows_empty_state_without_button(self):
        self.employee_a.work_location_id = False
        self._hpe_login("hpe_emp_a")
        section = self._section()
        self.assertIn("No work location is set for you. Please contact HR.", section)
        self.assertNotIn("o_hpe_punch", section)
        self.assertNotIn("Allowed locations:", section)

    def test_status_shown_without_location(self):
        # FR-006: HR may remove the location while the employee is checked in.
        self.employee_a.work_location_id = False
        self._hpe_login("hpe_emp_a")
        self.assertIn("Not checked in", self._section())
        self.employee_a.work_location_id = self.loc_cairo
        self.assertTrue(self._hpe_check(self.employee_a)["ok"])
        self.employee_a.work_location_id = False
        section = self._section()
        self.assertIn('data-hpe-state="checked_in"', section)
        self.assertIn("Checked in since", section)
        self.assertNotIn("Not checked in", section)
        self.assertIn("No work location is set for you. Please contact HR.", section)
        self.assertNotIn("o_hpe_punch", section)

    def test_days_without_any_attendance(self):
        self.employee_a.version_id.date_version = date(2026, 1, 1)
        with patch.object(
            type(self.env["hr.employee"]),
            "_hpe_today",
            lambda employee: date(2026, 12, 16),
        ):
            self._hpe_login("hpe_emp_a")
            section = self._section()
        self.assertIn("o_hpe_weeks", section)
        self.assertIn("o_hpe_week_move", section)
        self.assertIn("Tuesday 15 December", section)
        self.assertNotIn("No attendance yet", section)

    def test_empty_history_without_a_day_of_work(self):
        # Hired today, on a day off
        employee = self.employee_a
        today = employee._hpe_today()
        other_day = str((today.weekday() + 1) % 7)
        # The same timezone as before, else "today" can change with the schedule
        employee.resource_calendar_id = self._hpe_schedule(
            [(other_day, 8, 16)], tz=employee.resource_calendar_id.tz
        )
        employee.version_id.date_version = today
        self._hpe_login("hpe_emp_a")
        section = self._section()
        self.assertIn("No attendance yet", section)
        self.assertIn("Your check-ins will be shown here.", section)
        self.assertNotIn("o_hpe_weeks", section)
        self.assertNotIn("o_hpe_week_move", section)

    def test_one_week_at_a_time(self):
        self.employee_a.version_id.date_version = date(2026, 1, 1)
        with patch.object(
            type(self.env["hr.employee"]),
            "_hpe_today",
            lambda employee: date(2026, 12, 16),
        ):
            self.env["hr.attendance"].create(
                {
                    "employee_id": self.employee_a.id,
                    "check_in": datetime(2026, 12, 16, 6),
                    "check_out": datetime(2026, 12, 16, 7),
                }
            )
            self._hpe_login("hpe_emp_a")
            section = self._section()
        self.assertIn('class="table table-sm mb-0"', section)
        self.assertNotIn("No attendance yet", section)
        section = html.fromstring(section + "</section>")
        for name in ("o_hpe_week", "o_hpe_week_title"):
            with self.subTest(name=name):
                nodes = section.find_class(name)
                self.assertEqual(len(nodes), 7)
                hidden = ["d-none" in node.get("class") for node in nodes]
                self.assertEqual(hidden, [False] + 6 * [True])
        older, newer = section.find_class("o_hpe_week_move")
        self.assertEqual(older.get("aria-label"), "Previous week")
        self.assertEqual(older.get("aria-disabled"), "false")
        self.assertEqual(newer.get("aria-label"), "Next week")
        self.assertEqual(newer.get("aria-disabled"), "true")
        text = section.text_content()
        for label in ("This week", "Last week", "Wednesday 16"):
            self.assertIn(label, text)
        # The total of last month looked like a part of every week
        self.assertNotIn("November 2026", text)

    def test_value_of_month_is_not_shown(self):
        self._hpe_login("hpe_emp_a")
        response = self.url_open(
            PAGE + "?month=<b>forged</b>&month=previous", allow_redirects=False
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("forged", response.text)

    def test_reason_instead_of_the_button(self):
        reason = "Check-in opens at 07:00 <b>."
        with patch.object(
            HrEmployeeShifts,
            "_hpe_check_in_refusal",
            return_value=("too_early", {"time": "07:00 <b>"}),
        ):
            self._hpe_login("hpe_emp_a")
            section = self._section()
        self.assertIn(reason.replace("<b>", "&lt;b&gt;"), section)
        self.assertNotIn("<b>", section)
        self.assertNotIn("o_hpe_punch", section)
        self.assertNotIn("Your location is read only", section)

    def test_missed_day_is_shown(self):
        attendance = self.env["hr.attendance"].create(
            {
                "employee_id": self.employee_a.id,
                "check_in": fields.Datetime.now() - timedelta(hours=30),
            }
        )
        day = format_date(self.env, attendance.date)
        self._hpe_login("hpe_emp_a")
        section = self._section()
        self.assertIn(f"You did not check out on {day}. Please contact HR.", section)
        self.assertIn("alert alert-warning", section)
        self.assertIn('data-action="check_in"', section)
        self.assertNotIn("Checked in since", section)

    def test_dialog_only_with_one_a_day(self):
        self._hpe_login("hpe_emp_a")
        # Nothing to ask before a check-in
        self.assertNotIn("<dialog", self._section())
        self.assertTrue(self._hpe_check(self.employee_a)["ok"])
        self.assertIn("<dialog", self._section())
        self.company_a.hpe_several_check_ins = True
        section = self._section()
        self.assertNotIn("<dialog", section)
        self.assertIn('data-action="check_out"', section)

    def test_dialog_with_authorizations(self):
        # Somebody who comes back must not end the day; who goes home checks out
        self.assertTrue(self._hpe_check(self.employee_a)["ok"])
        self._hpe_login("hpe_emp_a")
        with patch.object(
            type(self.env["hr.employee"]), "_hpe_has_authorizations", lambda self: True
        ):
            page = html.fromstring(self._page())
        [text] = page.xpath("//dialog//*[@id='hpe_confirm_text']")
        self.assertEqual(
            text.text_content().strip(),
            "You cannot check in again today. If you are out on an authorization and "
            "will come back today, do not check out.",
        )

    def test_dialog_markup(self):
        self.assertTrue(self._hpe_check(self.employee_a)["ok"])
        self._hpe_login("hpe_emp_a")
        page = html.fromstring(self._page())
        [dialog] = page.xpath("//section//dialog")
        self.assertIsNone(dialog.get("open"))
        self.assertIn("o_hpe_confirm", dialog.get("class").split())
        [title] = dialog.xpath(f".//*[@id='{dialog.get('aria-labelledby')}']")
        self.assertEqual(title.text_content().strip(), "Check out now?")
        [text] = dialog.xpath(f".//*[@id='{dialog.get('aria-describedby')}']")
        self.assertEqual(
            text.text_content().strip(), "You cannot check in again today."
        )
        # The browser closes the dialog itself: no address, nothing to send
        [form] = dialog.xpath(".//form")
        self.assertEqual(form.get("method"), "dialog")
        self.assertFalse(dialog.xpath(".//input"))
        cancel, confirm = dialog.xpath(".//button")
        self.assertEqual(cancel.text_content().strip(), "Cancel")
        self.assertEqual(cancel.get("value"), "cancel")
        self.assertIsNotNone(cancel.get("autofocus"))
        self.assertEqual(confirm.text_content().strip(), "Check out")
        self.assertEqual(confirm.get("value"), "check_out")
        self.assertIsNone(confirm.get("autofocus"))
        with file_open(TestAttendanceAssets.SCSS) as source:
            code = source.read()
        self.assertRegex(
            code, r"\.o_hpe_confirm \{[^}]*?button \{\s*min-block-size: 2\.75rem;"
        )

    def test_location_names_are_escaped(self):
        self.loc_cairo.name = "<b>Cairo</b>"
        self.assertTrue(self._hpe_check(self.employee_a)["ok"])
        self._hpe_login("hpe_emp_a")
        section = self._section()
        self.assertNotIn("<b>Cairo</b>", section)
        self.assertIn("&lt;b&gt;Cairo&lt;/b&gt;", section)


@tagged("post_install", "-at_install")
class TestAttendanceAssets(HpeAttendanceHttpCommon):
    JS = "hr_portal_eg_attendance/static/src/interactions/attendance_punch.js"
    SCSS = "hr_portal_eg_attendance/static/src/scss/hpe_attendance.scss"

    def _bundle(self):
        return self.env["ir.qweb"]._get_asset_bundle("web.assets_frontend")

    def test_interaction_file_is_in_frontend_bundle(self):
        urls = [asset["url"] for asset in self._bundle().files]
        self.assertIn("/" + self.JS, urls)
        self.assertIn("/" + self.SCSS, urls)

    def test_interaction_source_rules(self):
        with file_open(self.JS) as source:
            code = source.read()
        for text in (
            '.category("public.interactions")',
            '"hr_portal_eg_attendance.punch"',
            'static selector = ".o_hpe_attendance"',
            "enableHighAccuracy: true",
            "maximumAge: 0",
            "timeout: TIMEOUT_MS",
            "odoo.csrf_token",
            '"/my/ess/attendance/check"',
        ):
            self.assertIn(text, code)
        for text in (
            "publicWidget",
            "console.log",
            "jQuery",
            "$(",
            "http://",
            "https://",
        ):
            self.assertNotIn(text, code)
        # The position is read only inside the click handler.
        self.assertEqual(code.count("getCurrentPosition"), 1)
        self.assertNotIn("watchPosition", code)
        self.assertLess(code.index("async onPunch"), code.index("readPosition()"))

    def test_scss_uses_no_left_or_right(self):
        with file_open(self.SCSS) as source:
            code = source.read()
        self.assertIsNone(re.search(r"\b(left|right)\b", code))

    def test_frontend_css_compiles(self):
        css = self._bundle().css()
        self.assertTrue(css)
        with file_open(self.SCSS) as source:
            self.assertIn("o_hpe_week_total", source.read())

    def test_last_day_keeps_its_space(self):
        """The line of the total follows the last day, so that row keeps its space."""
        css = "".join(part.raw.decode() for part in self._bundle().css())
        self.assertRegex(
            css,
            r"\.o_hpe_week \.o_hpe_day:last-child\s*\{\s*padding-block-end:\s*0?\.5rem",
        )
