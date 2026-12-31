from psycopg2.errors import CheckViolation

from odoo.exceptions import ValidationError
from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import HpeLeaveCommon


@tagged("post_install", "-at_install", "hpe_security")
class TestAnnualLeaveSetting(HpeLeaveCommon):
    def test_default_empty(self):
        company = self.env["res.company"].create({"name": "HPE New Company"})
        self.assertFalse(company.hpe_annual_leave_type_id)
        self.assertFalse(company.hpe_authorization_type_id)

    def test_shared_type_accepted(self):
        shared = self._hpe_new_type("HPE Shared", company_id=False)
        self.company_a.hpe_annual_leave_type_id = shared
        self.assertEqual(self.company_a.hpe_annual_leave_type_id, shared)

    def test_own_company_type_accepted(self):
        self.company_a.hpe_annual_leave_type_id = self.type_paid
        self.assertEqual(self.company_a.hpe_annual_leave_type_id, self.type_paid)

    def test_other_company_type_refused(self):
        with self.assertRaises(ValidationError) as caught:
            self.company_a.hpe_annual_leave_type_id = self.type_other_company
        self.assertEqual(
            str(caught.exception),
            "The annual leave type must be shared or belong to this company.",
        )

    def test_ondelete_set_null(self):
        leave_type = self._hpe_new_type("HPE Short-lived")
        self.company_a.hpe_annual_leave_type_id = leave_type
        self.env.flush_all()
        leave_type.unlink()
        self.company_a.invalidate_recordset()
        self.assertFalse(self.company_a.hpe_annual_leave_type_id)

    def test_settings_related_field(self):
        self.env["res.config.settings"].with_company(self.company_a).create(
            {"hpe_annual_leave_type_id": self.type_paid.id}
        ).execute()
        self.assertEqual(self.company_a.hpe_annual_leave_type_id, self.type_paid)
        self.assertFalse(self.company_b.hpe_annual_leave_type_id)

    def test_settings_view_has_block(self):
        view = self.env["res.config.settings"].get_view(view_type="form")
        self.assertIn("hpe_time_off_block", view["arch"])


@tagged("post_install", "-at_install", "hpe_security")
class TestAuthorizationSetting(HpeLeaveCommon):
    def assertTypeRefused(self, leave_type, message):
        with self.assertRaises(ValidationError) as caught:
            self.company_a.hpe_authorization_type_id = leave_type
        self.assertEqual(str(caught.exception), message)

    def test_default_hours(self):
        self.assertEqual(self.company_a.hpe_authorization_min_hours, 1.0)
        self.assertEqual(self.company_a.hpe_authorization_max_hours, 3.0)
        self.assertEqual(self.company_a.hpe_authorization_notice_hours, 1.0)
        self.assertEqual(self.company_a.hpe_authorization_days_ahead, 1)
        self.assertEqual(self.company_a.hpe_time_off_today_hours, 3.0)

    def test_day_type_refused(self):
        for leave_type in (self.type_free, self.type_half):
            with self.subTest(unit=leave_type.request_unit):
                self.assertTypeRefused(
                    leave_type, "The authorization type must be counted in hours."
                )

    def test_other_company_type_refused(self):
        foreign = self._hpe_new_type(
            "HPE Foreign Hours", request_unit="hour", company_id=self.company_b.id
        )
        self.assertTypeRefused(
            foreign, "The authorization type must be shared or belong to this company."
        )

    def test_shared_hour_type_accepted(self):
        shared = self._hpe_new_type(
            "HPE Shared Hours", request_unit="hour", company_id=False
        )
        self.company_a.hpe_authorization_type_id = shared
        self.assertEqual(self.company_a.hpe_authorization_type_id, shared)

    def test_invalid_hours_refused(self):
        for values in (
            {"hpe_authorization_min_hours": 0},
            {"hpe_authorization_min_hours": 2, "hpe_authorization_max_hours": 1},
            {"hpe_authorization_max_hours": 25},
        ):
            with (
                self.subTest(values=values),
                mute_logger("odoo.sql_db"),
                self.assertRaisesRegex(CheckViolation, "hpe_authorization_hours_check"),
                self.env.cr.savepoint(),
            ):
                self.company_a.write(values)
                self.env.flush_all()
            self.company_a.invalidate_recordset()

    def test_settings_write_company(self):
        self.env["res.config.settings"].with_company(self.company_a).create(
            {
                "hpe_authorization_type_id": self.type_hours_other.id,
                "hpe_authorization_min_hours": 0.5,
                "hpe_authorization_max_hours": 4,
            }
        ).execute()
        self.assertEqual(
            self.company_a.hpe_authorization_type_id, self.type_hours_other
        )
        self.assertEqual(self.company_a.hpe_authorization_min_hours, 0.5)
        self.assertEqual(self.company_a.hpe_authorization_max_hours, 4)
