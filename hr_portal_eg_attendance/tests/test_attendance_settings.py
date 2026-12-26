from lxml import etree
from psycopg2 import IntegrityError

from odoo.exceptions import AccessError
from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import HpeAttendanceCommon

EARLY = "hpe_check_in_early_minutes"
SEVERAL = "hpe_several_check_ins"


@tagged("post_install", "-at_install")
class TestAttendanceSettings(HpeAttendanceCommon):
    def test_defaults(self):
        for company in (self.company_a, self.company_b):
            self.assertEqual(company[EARLY], 60)
            self.assertIs(company[SEVERAL], False)

    def test_minutes_range(self):
        for minutes in (0, 720):
            self.company_a[EARLY] = minutes
            self.env.flush_all()
            self.assertEqual(self.company_a[EARLY], minutes)
        for minutes in (-1, 721):
            with (
                self.subTest(minutes=minutes),
                mute_logger("odoo.sql_db"),
                self.assertRaises(IntegrityError),
                self.env.cr.savepoint(),
            ):
                self.company_a[EARLY] = minutes
                self.env.flush_all()

    def test_settings_write_own_company_only(self):
        settings = (
            self.env["res.config.settings"]
            .with_company(self.company_a)
            .create({EARLY: 90, SEVERAL: True})
        )
        settings.execute()
        self.assertEqual(self.company_a[EARLY], 90)
        self.assertIs(self.company_a[SEVERAL], True)
        self.assertEqual(self.company_b[EARLY], 60)
        self.assertIs(self.company_b[SEVERAL], False)
        # An officer of the portal does not change the rules of a company
        with self.assertRaises(AccessError):
            self.company_a.with_user(self.user_officer).write({SEVERAL: False})

    def test_view_shows_both(self):
        arch = self.env["res.config.settings"].get_view(view_type="form")["arch"]
        block = etree.fromstring(arch).xpath("//block[@name='hpe_attendance_block']")
        self.assertEqual(len(block), 1)
        for name in (EARLY, SEVERAL):
            self.assertEqual(len(block[0].xpath(f".//field[@name='{name}']")), 1, name)
