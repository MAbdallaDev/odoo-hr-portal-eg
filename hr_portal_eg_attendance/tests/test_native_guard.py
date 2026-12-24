from odoo.tests import tagged
from odoo.tests.common import JsonRpcException
from odoo.tools import mute_logger

from .common import HpeAttendanceHttpCommon
from .test_attendance_controller import HpeAttendancePageMixin

SYSTRAY_CHECK = "/hr_attendance/systray_check_in_out"
SYSTRAY_DATA = "/hr_attendance/attendance_user_data"
PORTAL_LOGINS = ("hpe_emp_a", "hpe_customer")


@tagged("post_install", "-at_install", "hpe_security")
class TestNativeAttendanceGuard(HpeAttendancePageMixin, HpeAttendanceHttpCommon):
    """FR-014: hr_attendance's own entry points do not serve portal users."""

    def _call_kw(self, model, method, args):
        return self.make_jsonrpc_request(
            f"/web/dataset/call_kw/{model}/{method}",
            {"model": model, "method": method, "args": args, "kwargs": {}},
        )

    def _assert_not_found(self, route, params=None):
        with mute_logger("odoo.http"), self.assertRaises(JsonRpcException) as caught:
            self.make_jsonrpc_request(route, params or {})
        self.assertEqual(caught.exception.code, 404)

    def test_portal_user_cannot_check_in_natively(self):
        attendance = self.env["hr.attendance"].sudo()
        before = attendance.search_count([])
        for login in PORTAL_LOGINS:
            self._hpe_login(login)
            for params in ({}, {"latitude": 30.0712, "longitude": 31.0175}):
                with self.subTest(login=login, params=params):
                    self._assert_not_found(SYSTRAY_CHECK, params)
        self.assertEqual(attendance.search_count([]), before)

    def test_portal_employee_cannot_check_out_natively(self):
        self.assertTrue(self._hpe_check(self.employee_a)["ok"])
        self._hpe_login("hpe_emp_a")
        self._assert_not_found(SYSTRAY_CHECK)
        self.assertFalse(self._attendances(self.employee_a).check_out)

    def test_employee_without_portal_access_cannot_check_in_natively(self):
        self.employee_a.hpe_portal_enabled = False
        self._hpe_login("hpe_emp_a")
        self._assert_not_found(SYSTRAY_CHECK)
        self.assertFalse(self._attendances(self.employee_a))

    def test_portal_user_gets_no_native_attendance_data(self):
        for login in PORTAL_LOGINS:
            with self.subTest(login=login):
                self._hpe_login(login)
                self._assert_not_found(SYSTRAY_DATA)
                info = self._call_kw("ir.http", "lazy_session_info", [])
                self.assertNotIn("attendance_user_data", info)

    def test_portal_user_cannot_read_kiosk_address(self):
        # The kiosk address lets anyone who has it record any employee.
        for field in ("attendance_kiosk_key", "attendance_kiosk_url"):
            for login in PORTAL_LOGINS:
                with self.subTest(login=login, field=field):
                    self.assertCallKwDenied(
                        login, "res.company", "read", [self.company_a.ids, [field]]
                    )

    def test_internal_user_keeps_native_check_in(self):
        # Gap G-L1-040: the native systray still works for internal users.
        employee = self._hpe_new_employee("HPE Internal", self.user_internal_plain)
        self._hpe_login("hpe_plain")
        self.make_jsonrpc_request(SYSTRAY_CHECK, {})
        self.assertEqual(self._attendances(employee).in_mode, "systray")
        data = self.make_jsonrpc_request(SYSTRAY_DATA, {})
        self.assertEqual(data["attendance_state"], "checked_in")
        info = self._call_kw("ir.http", "lazy_session_info", [])
        self.assertEqual(info["attendance_user_data"]["id"], employee.id)
