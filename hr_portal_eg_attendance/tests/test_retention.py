from psycopg2 import IntegrityError

from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import HpeAttendanceCommon


@tagged("post_install", "-at_install")
class TestRetentionSetting(HpeAttendanceCommon):
    def _set_days(self, days):
        self.company_a.hpe_location_retention_days = days
        self.env.flush_all()

    def test_default_zero(self):
        self.assertEqual(self.company_a.hpe_location_retention_days, 0)
        self.assertEqual(self.company_b.hpe_location_retention_days, 0)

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
        self.assertEqual(self.company_b.hpe_location_retention_days, 0)
