from datetime import date, datetime

from freezegun import freeze_time

from odoo.tests import tagged
from odoo.tools.misc import format_date

from .common import HpeAttendanceCommon

# Wednesday 16 December 2026, 12:00 in Cairo (UTC+2)
NOW = "2026-12-16 10:00:00"
CARD_KEYS = {"key", "sequence", "title", "value", "subtitle", "url", "tone"}


@tagged("post_install", "-at_install")
class TestStatusCardAndTile(HpeAttendanceCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        calendar = cls.env["resource.calendar"].create(
            {
                "name": "Cairo Test Calendar",
                "tz": "Africa/Cairo",
                "company_id": cls.company_a.id,
            }
        )
        cls.employee_a.sudo().write(
            {"resource_calendar_id": calendar.id, "tz": "Africa/Cairo"}
        )
        # en_US ships with a 12-hour clock; times follow the language format.
        cls.env["res.lang"]._lang_get("en_US").time_format = "%H:%M:%S"
        cls.employee = cls.employee_a.with_user(cls.user_a)

    def _open(self, check_in, **values):
        return (
            self.env["hr.attendance"]
            .sudo()
            .create(
                {
                    "employee_id": self.employee_a.id,
                    "check_in": datetime.fromisoformat(check_in),
                    **values,
                }
            )
        )

    def test_tile_present(self):
        self.assertIn(
            {
                "key": "attendance",
                "sequence": 40,
                "title": "Attendance",
                "url": "/my/ess/attendance",
                "icon": "fa-clock-o",
                "badge": False,
            },
            self.employee._hpe_service_tiles(),
        )

    def test_tile_keeps_other_tiles(self):
        keys = [tile["key"] for tile in self.employee._hpe_service_tiles()]
        self.assertIn("profile", keys)
        self.assertEqual(keys.count("attendance"), 1)

    @freeze_time(NOW)
    def test_card_not_checked_in(self):
        card = self.employee._hpe_attendance_status_card()
        self.assertEqual(set(card), CARD_KEYS)
        self.assertEqual(card["key"], "attendance_status")
        self.assertEqual(card["sequence"], 30)
        self.assertEqual(card["title"], "Attendance")
        self.assertEqual(card["value"], "Not checked in")
        self.assertEqual(card["subtitle"], "")
        self.assertEqual(card["url"], "/my/ess/attendance")
        self.assertEqual(card["tone"], "neutral")
        self.assertFalse(any(char.isdigit() for char in card["value"]))

    @freeze_time(NOW)
    def test_card_after_check_out_is_not_checked_in(self):
        self._open("2026-12-16 06:00:00", check_out=datetime(2026, 12, 16, 7))
        card = self.employee._hpe_attendance_status_card()
        self.assertEqual(card["value"], "Not checked in")
        self.assertEqual(card["tone"], "neutral")

    @freeze_time(NOW)
    def test_card_checked_in_today(self):
        result = self._hpe_check(self.employee_a)
        self.assertTrue(result["ok"], result)
        card = self.employee._hpe_attendance_status_card()
        self.assertEqual(card["value"], "Checked in since 12:00")
        self.assertEqual(card["tone"], "success")
        self.assertEqual(card["subtitle"], "Cairo HQ Test")

    @freeze_time(NOW)
    def test_card_checked_in_yesterday_has_date(self):
        # 08:00 Cairo on Tuesday 15 December, still open
        self._open("2026-12-15 06:00:00", hpe_in_work_location_id=self.loc_cairo.id)
        card = self.employee._hpe_attendance_status_card()
        self.assertTrue(card["value"].startswith("Checked in since "), card)
        self.assertIn(format_date(self.env, date(2026, 12, 15)), card["value"])
        self.assertIn("08:00", card["value"])
        self.assertEqual(card["tone"], "success")
        self.assertEqual(card["subtitle"], "Cairo HQ Test")

    @freeze_time(NOW)
    def test_card_open_attendance_without_location_has_empty_subtitle(self):
        self._open("2026-12-16 06:00:00")
        card = self.employee._hpe_attendance_status_card()
        self.assertEqual(card["value"], "Checked in since 08:00")
        self.assertEqual(card["subtitle"], "")

    @freeze_time(NOW)
    def test_card_shows_only_own_attendance(self):
        self.env["hr.attendance"].sudo().create(
            {"employee_id": self.employee_b.id, "check_in": datetime(2026, 12, 16, 6)}
        )
        card = self.employee._hpe_attendance_status_card()
        self.assertEqual(card["value"], "Not checked in")

    def test_card_in_dashboard_cards(self):
        cards = self.employee._hpe_dashboard_cards()
        self.assertIn(self.employee._hpe_attendance_status_card(), cards)
        self.assertEqual([card["key"] for card in cards].count("attendance_status"), 1)

    def test_card_never_raises_without_location(self):
        self.employee_a.work_location_id = False
        card = self.employee._hpe_attendance_status_card()
        self.assertEqual(card["value"], "Not checked in")
        self.assertEqual(card["tone"], "neutral")
