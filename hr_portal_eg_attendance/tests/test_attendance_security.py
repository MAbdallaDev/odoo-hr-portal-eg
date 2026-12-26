import ast
import csv
import os
from unittest.mock import patch

from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged
from odoo.tools import file_open, file_path

from odoo.addons.hr_attendance.models.hr_employee import (
    HrEmployee as HrEmployeeAttendance,
)

from .common import ALEXANDRIA, CAIRO, HpeAttendanceCommon, HpeAttendanceHttpCommon
from .test_attendance_controller import (
    CHECK,
    GENERIC_ERROR,
    NO_ACCESS,
    PAGE,
    HpeAttendancePageMixin,
)

MODEL_LOGGER = "odoo.addons.hr_portal_eg_attendance.models.hr_employee"


@tagged("post_install", "-at_install", "hpe_security")
class TestAttendanceAcl(HpeAttendanceCommon):
    def test_officer_can_create_and_edit_location(self):
        model = self.env["hr.work.location"].with_user(self.user_officer)
        location = model.create(
            {
                "name": "Officer Location",
                "address_id": self.company_a.partner_id.id,
                "company_id": self.company_a.id,
            }
        )
        location.write(
            {
                "hpe_latitude": 30.05,
                "hpe_longitude": 31.25,
                "hpe_radius_m": 300,
                "hpe_max_accuracy_m": 80,
            }
        )
        self.assertEqual(location.hpe_radius_m, 300)
        self.assertTrue(location.hpe_geofence_enabled)

    def test_officer_cannot_delete_location(self):
        with self.assertRaises(AccessError):
            self.loc_alex.with_user(self.user_officer).unlink()

    def test_internal_user_reads_but_cannot_write_location(self):
        location = self.loc_cairo.with_user(self.user_internal_plain)
        self.assertEqual(location.name, "Cairo HQ Test")
        with self.assertRaises(AccessError):
            location.write({"hpe_radius_m": 500})

    def test_employee_group_has_no_acl(self):
        for model in ("hr.work.location", "hr.attendance", "hr.employee"):
            with self.subTest(model=model), self.assertRaises(AccessError):
                self.env[model].with_user(self.user_a).search([])

    def test_no_acl_row_names_portal_or_employee_group(self):
        path = "hr_portal_eg_attendance/security/ir.model.access.csv"
        with file_open(path) as handle:
            rows = list(csv.DictReader(handle))
        self.assertTrue(rows)
        forbidden = {"base.group_portal", "hr_portal_eg.group_hpe_employee"}
        for row in rows:
            self.assertNotIn(row["group_id:id"], forbidden, row["id"])


@tagged("post_install", "-at_install", "hpe_security")
class TestAttendanceSecurity(HpeAttendancePageMixin, HpeAttendanceHttpCommon):
    def _assert_no_access(self, login):
        """No page and no punch: a redirect, a JSON refusal, nothing stored."""
        attendance = self.env["hr.attendance"].sudo()
        before = attendance.search_count([])
        self._hpe_login(login)
        response = self.url_open(PAGE, allow_redirects=False)
        self.assertEqual(response.status_code, 303)
        self.assertTrue(
            response.headers.get("Location", "").endswith("/my?hpe_notice=no_access")
        )
        self.assertNotIn("Cairo HQ Test", response.text)
        response = self._hpe_post(CHECK, self._position())
        self.assertEqual(response.json()["code"], "no_access")
        self.assertIs(response.json()["ok"], False)
        self.assertEqual(attendance.search_count([]), before)

    def test_anonymous_redirected_to_login(self):
        self.assertRedirectsToLogin(PAGE)
        attendance = self.env["hr.attendance"].sudo()
        before = attendance.search_count([])
        self.authenticate(None, None)
        response = self.url_open(CHECK, data=self._position(), allow_redirects=False)
        self.assertIn(response.status_code, (302, 303))
        self.assertIn("/web/login", response.headers.get("Location", ""))
        self.assertEqual(attendance.search_count([]), before)

    def test_customer_redirected_from_page(self):
        self._assert_no_access("hpe_customer")
        followed = self.url_open(PAGE)
        self.assertEqual(followed.status_code, 200)
        self.assertIn(NO_ACCESS, followed.text)
        self.assertNotIn("o_hpe_punch", followed.text)

    def test_internal_plain_user_gets_no_page(self):
        self._assert_no_access("hpe_plain")

    def _assert_rpc_denied(self, model, calls):
        for login in ("hpe_emp_a", "hpe_customer"):
            for method, args in calls:
                with self.subTest(login=login, model=model, method=method):
                    self.assertCallKwDenied(login, model, method, args)

    def test_call_kw_denied_attendance(self):
        self.assertTrue(self._hpe_check(self.employee_a)["ok"])
        attendance = self._attendances(self.employee_a)
        self._assert_rpc_denied(
            "hr.attendance",
            (
                ("search_read", [[], ["employee_id", "check_in"]]),
                (
                    "create",
                    [{"employee_id": self.employee_a.id, "check_in": "2026-12-01"}],
                ),
                ("write", [attendance.ids, {"in_mode": "manual"}]),
                ("unlink", [attendance.ids]),
            ),
        )
        self.assertTrue(attendance.exists())
        self.assertEqual(attendance.in_mode, "hpe_portal")

    def test_call_kw_denied_work_location(self):
        self._assert_rpc_denied(
            "hr.work.location",
            (
                ("search_read", [[], ["name", "hpe_latitude"]]),
                ("write", [self.loc_cairo.ids, {"hpe_radius_m": 5000}]),
            ),
        )
        self.assertEqual(self.loc_cairo.hpe_radius_m, 150)

    def test_call_kw_denied_employee(self):
        self._assert_rpc_denied("hr.employee", (("search_read", [[], ["name"]]),))

    def test_private_methods_not_callable(self):
        for method, args in (
            ("_hpe_attendance_check", ["check_in", CAIRO[0], CAIRO[1], 10, 0]),
            ("_hpe_attendance_page_values", []),
            ("_hpe_attendance_status_card", []),
            ("_hpe_allowed_work_locations", []),
        ):
            with self.subTest(method=method):
                self.assertCallKwDenied(
                    "hpe_emp_a", "hr.employee", method, [self.employee_a.ids, *args]
                )
        self.assertFalse(self._attendances(self.employee_a))

    def test_other_employee_attendance_not_on_page(self):
        self.loc_alex.name = "Alexandria Marker"
        result = self._hpe_check(self.employee_b, lat=ALEXANDRIA[0], lon=ALEXANDRIA[1])
        self.assertTrue(result["ok"])
        self._hpe_login("hpe_emp_a")
        html = self._page()
        self.assertNotIn("Alexandria Marker", html)
        self.assertNotIn("HPE Employee B", html)
        self.assertIn('data-action="check_in"', html)
        self.assertIn("You have no attendance yet.", html)

    def test_other_company_location_not_listed(self):
        # As old or imported data could: employee C (company B) at company A's office.
        self.employee_c.work_location_id = self.loc_cairo
        self._hpe_login("hpe_emp_c")
        html = self._page()
        self.assertNotIn("Cairo HQ Test", html)
        self.assertNotIn('data-action="check_in"', html)

    def test_cross_company_check_in_refused(self):
        self.employee_c.work_location_id = self.loc_cairo
        self._hpe_login("hpe_emp_c")
        response = self._hpe_post(CHECK, self._position())
        result = response.json()
        self.assertIs(result["ok"], False)
        self.assertIn(result["code"], ("no_location", "outside"))
        self.assertNotIn("Cairo HQ Test", response.text)
        self.assertFalse(self._attendances(self.employee_c))

    def test_check_does_not_touch_other_employee(self):
        # Same office, so a forged employee id would really check employee B in.
        self.employee_b.work_location_id = self.loc_cairo
        self._hpe_login("hpe_emp_a")
        response = self._hpe_post(
            CHECK, self._position(employee_id=str(self.employee_b.id))
        )
        self.assertEqual(response.json()["code"], "checked_in")
        self.assertEqual(len(self._attendances(self.employee_a)), 1)
        self.assertFalse(self._attendances(self.employee_b))
        self.employee_b.invalidate_recordset()
        self.assertEqual(self.employee_b.attendance_state, "checked_out")

    def test_script_in_location_name_is_escaped(self):
        script = "<script>alert(1)</script>"
        self.loc_cairo.name = script
        self.assertTrue(self._hpe_check(self.employee_a)["ok"])
        self._hpe_login("hpe_emp_a")
        html = self._page()
        self.assertNotIn(script, html)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)

    def test_error_message_is_fixed_text(self):
        secret = "secret native detail of HPE Employee B"

        def refuse(employee, geo_information=None):
            raise UserError(secret)

        self._hpe_login("hpe_emp_a")
        with (
            patch.object(HrEmployeeAttendance, "_attendance_action_change", refuse),
            self.assertLogs(MODEL_LOGGER, "WARNING") as logs,
        ):
            response = self._hpe_post(CHECK, self._position())
        result = response.json()
        self.assertEqual(result["code"], "error")
        self.assertEqual(result["message"], GENERIC_ERROR)
        self.assertNotIn("secret", response.text)
        self.assertNotIn("secret", "\n".join(logs.output))
        self.assertFalse(self._attendances(self.employee_a))


@tagged("post_install", "-at_install", "hpe_security")
class TestSudoInventory(HpeAttendanceCommon):
    ADDON = "hr_portal_eg_attendance"
    # The sudo inventory of plan.md: file -> methods that may call sudo().
    INVENTORY = {
        "models/hr_employee.py": {
            "_hpe_attendance_check",
            "_hpe_allowed_work_locations",
            "_hpe_attendance_page_values",
            "_hpe_attendance_status_card",
        },
        "models/hr_attendance.py": {"_cron_hpe_clear_old_locations"},
        # Spec 018, fourth round
        "models/hr_employee_shifts.py": {
            "_hpe_attendance_shifts",
            "_hpe_attendance_status",
            "_hpe_attendance_end_left_open",
        },
    }

    def _sources(self, folder):
        """Relative path -> text of every .py file of a folder of the addon."""
        directory = file_path(f"{self.ADDON}/{folder}")
        sources = {}
        for name in sorted(os.listdir(directory)):
            if name.endswith(".py"):
                with file_open(f"{self.ADDON}/{folder}/{name}") as handle:
                    sources[f"{folder}/{name}"] = handle.read()
        return sources

    def _sudo_methods(self, source):
        """Names of the functions whose body calls sudo()."""
        names = set()
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.FunctionDef):
                for call in ast.walk(node):
                    if (
                        isinstance(call, ast.Call)
                        and isinstance(call.func, ast.Attribute)
                        and call.func.attr == "sudo"
                    ):
                        names.add(node.name)
        return names

    def test_sudo_calls_are_documented(self):
        controllers = self._sources("controllers")
        self.assertTrue(controllers)
        for path, source in controllers.items():
            with self.subTest(path=path):
                self.assertNotIn("sudo(", source)
        models = self._sources("models")
        with_sudo = set()
        for path, source in models.items():
            lines = source.splitlines()
            for number, line in enumerate(lines):
                if "sudo(" not in line:
                    continue
                with_sudo.add(path)
                previous = lines[number - 1] if number else ""
                with self.subTest(path=path, line=number + 1):
                    self.assertTrue(
                        "# sudo:" in line or "# sudo:" in previous,
                        f"{path}:{number + 1} has no '# sudo:' comment",
                    )
        self.assertLessEqual(with_sudo, set(self.INVENTORY))

    def test_sudo_only_in_inventory_methods(self):
        for path, source in self._sources("models").items():
            with self.subTest(path=path):
                self.assertLessEqual(
                    self._sudo_methods(source), self.INVENTORY.get(path, set())
                )
