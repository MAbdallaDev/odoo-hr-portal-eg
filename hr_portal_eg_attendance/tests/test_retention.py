from datetime import timedelta
from unittest.mock import patch

from psycopg2 import IntegrityError

from odoo import fields
from odoo.tests import tagged
from odoo.tools import mute_logger

from odoo.addons.hr_portal_eg_attendance.models import (
    hr_attendance as hr_attendance_module,
)

from .common import HpeAttendanceCommon


@tagged("post_install", "-at_install")
class TestRetentionSetting(HpeAttendanceCommon):
    def _set_days(self, days):
        self.company_a.hpe_location_retention_days = days
        self.env.flush_all()

    def test_default(self):
        self.assertEqual(self.company_a.hpe_location_retention_days, 180)
        self.assertEqual(self.company_b.hpe_location_retention_days, 180)

    def test_valid_values(self):
        for days in (0, 30, 3650):
            self._set_days(days)
            self.assertEqual(self.company_a.hpe_location_retention_days, days)

    def test_negative_rejected(self):
        with (
            mute_logger("odoo.sql_db"),
            self.assertRaises(IntegrityError),
            self.env.cr.savepoint(),
        ):
            self._set_days(-1)

    def test_too_large_rejected(self):
        with (
            mute_logger("odoo.sql_db"),
            self.assertRaises(IntegrityError),
            self.env.cr.savepoint(),
        ):
            self._set_days(3651)

    def test_settings_related_field(self):
        settings = (
            self.env["res.config.settings"]
            .with_company(self.company_a)
            .create({"hpe_location_retention_days": 30})
        )
        settings.execute()
        self.company_a.invalidate_recordset()
        self.assertEqual(self.company_a.hpe_location_retention_days, 30)
        self.assertEqual(self.company_b.hpe_location_retention_days, 180)


@tagged("post_install", "-at_install")
class TestRetentionCron(HpeAttendanceCommon):
    CLEARED = {
        "in_latitude": 0.0,
        "in_longitude": 0.0,
        "out_latitude": 0.0,
        "out_longitude": 0.0,
        "in_location": False,
        "out_location": False,
        "in_ip_address": False,
        "out_ip_address": False,
        "hpe_in_accuracy_m": 0,
        "hpe_out_accuracy_m": 0,
    }
    KEPT = (
        "check_in",
        "check_out",
        "in_mode",
        "out_mode",
        "in_browser",
        "out_browser",
        "hpe_in_work_location_id",
        "hpe_out_work_location_id",
        "hpe_in_distance_m",
        "hpe_out_distance_m",
    )

    def _attendance(self, employee, days_ago, location):
        start = fields.Datetime.now() - timedelta(days=days_ago)
        return self.env["hr.attendance"].create(
            {
                "employee_id": employee.id,
                "check_in": start,
                "check_out": start + timedelta(hours=8),
                "in_mode": "hpe_portal",
                "out_mode": "hpe_portal",
                "in_latitude": 30.0712,
                "in_longitude": 31.0175,
                "out_latitude": 30.0713,
                "out_longitude": 31.0176,
                "in_location": "Cairo",
                "out_location": "Cairo",
                "in_ip_address": "10.0.0.1",
                "out_ip_address": "10.0.0.2",
                "in_browser": "chrome",
                "out_browser": "firefox",
                "hpe_in_work_location_id": location.id,
                "hpe_out_work_location_id": location.id,
                "hpe_in_distance_m": 12,
                "hpe_out_distance_m": 14,
                "hpe_in_accuracy_m": 20,
                "hpe_out_accuracy_m": 25,
            }
        )

    def _values(self, attendance, names):
        attendance.invalidate_recordset()
        return {name: attendance[name] for name in names}

    def _run(self):
        result = self.env["hr.attendance"]._cron_hpe_clear_old_locations()
        self.env.flush_all()
        return result

    def _assert_cleared(self, attendance):
        self.assertEqual(self._values(attendance, self.CLEARED), self.CLEARED)

    def _assert_not_cleared(self, attendance):
        values = self._values(attendance, self.CLEARED)
        for name, empty in self.CLEARED.items():
            with self.subTest(field=name):
                self.assertNotEqual(values[name], empty)

    def test_zero_retention_changes_nothing(self):
        self.company_a.hpe_location_retention_days = 0
        old = self._attendance(self.employee_a, 40, self.loc_cairo)
        before = self._values(old, (*self.CLEARED, *self.KEPT))
        self.assertTrue(self._run())
        self.assertEqual(self._values(old, (*self.CLEARED, *self.KEPT)), before)

    def test_old_attendance_cleared_recent_kept(self):
        self.company_a.hpe_location_retention_days = 30
        old = self._attendance(self.employee_a, 40, self.loc_cairo)
        recent = self._attendance(self.employee_a, 10, self.loc_cairo)
        kept_before = self._values(old, self.KEPT)
        self.assertTrue(self._run())
        self._assert_cleared(old)
        self.assertEqual(self._values(old, self.KEPT), kept_before)
        self._assert_not_cleared(recent)

    def test_only_companies_with_setting(self):
        self.company_a.hpe_location_retention_days = 30
        old_a = self._attendance(self.employee_a, 40, self.loc_cairo)
        old_b = self._attendance(self.employee_c, 40, self.loc_riyadh)
        self._run()
        self._assert_cleared(old_a)
        self._assert_not_cleared(old_b)

    def test_cron_registered(self):
        cron = self.env.ref("hr_portal_eg_attendance.ir_cron_hpe_clear_old_locations")
        self.assertTrue(cron.active)
        self.assertEqual(cron.model_id.model, "hr.attendance")
        self.assertEqual(cron.state, "code")
        self.assertEqual(cron.interval_number, 1)
        self.assertEqual(cron.interval_type, "days")
        self.assertIn("model._cron_hpe_clear_old_locations()", cron.code)

    def test_limit_5000_per_company(self):
        self.company_a.hpe_location_retention_days = 30
        olds = self.env["hr.attendance"]
        for days_ago in (40, 41, 42):
            olds |= self._attendance(self.employee_a, days_ago, self.loc_cairo)
        with patch.object(hr_attendance_module, "HPE_CRON_BATCH", 2):
            self._run()
        olds.invalidate_recordset()
        cleared = olds.filtered(lambda att: not att.in_ip_address)
        self.assertEqual(len(cleared), 2)
        self.assertEqual(hr_attendance_module.HPE_CRON_BATCH, 5000)
