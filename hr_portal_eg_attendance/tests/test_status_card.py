from datetime import date, datetime
from unittest.mock import patch

import psycopg2
from freezegun import freeze_time

from odoo.tests import tagged
from odoo.tools.misc import format_date

from odoo.addons.hr_portal_eg.controllers.portal import HPE_CARD_TONES
from odoo.addons.hr_portal_eg.models.hr_employee import HrEmployee as HrEmployeeCore

from .common import HpeAttendanceCommon, HpeShiftCommon

# Wednesday 16 December 2026, 12:00 in Cairo (UTC+2)
NOW = "2026-12-16 10:00:00"
MODEL_LOGGER = "odoo.addons.hr_portal_eg_attendance.models.hr_employee"
CARD_KEYS = {"key", "sequence", "title", "value", "subtitle", "url", "tone"}


@tagged("post_install", "-at_install")
class TestStatusCardAndTile(HpeAttendanceCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Without fixed hours, so that the tests with the real clock always pass
        calendar = cls._hpe_schedule([], schedule_type="flexible")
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
        self.assertEqual(card["subtitle"], "Tap to check in")
        self.assertEqual(card["url"], "/my/ess/attendance")
        self.assertEqual(card["tone"], "neutral")
        self.assertFalse(any(char.isdigit() for char in card["value"]))

    @freeze_time(NOW)
    def test_card_after_check_out(self):
        self._open("2026-12-16 06:00:00", check_out=datetime(2026, 12, 16, 7))
        card = self.employee._hpe_attendance_status_card()
        self.assertEqual(card["value"], "Checked out at 09:00")
        self.assertEqual(card["subtitle"], "")
        self.assertEqual(card["tone"], "neutral")
        # With several a day the next check-in is possible
        self.company_a.hpe_several_check_ins = True
        card = self.employee._hpe_attendance_status_card()
        self.assertEqual(card["value"], "Not checked in")
        self.assertEqual(card["subtitle"], "Tap to check in")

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
        # 23:00 Cairo on Tuesday 15 December, still open
        self._open("2026-12-15 21:00:00", hpe_in_work_location_id=self.loc_cairo.id)
        card = self.employee._hpe_attendance_status_card()
        self.assertTrue(card["value"].startswith("Checked in since "), card)
        self.assertIn(format_date(self.env, date(2026, 12, 15)), card["value"])
        self.assertIn("23:00", card["value"])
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

    def test_card_without_allowed_location(self):
        self.employee_a.work_location_id = False
        card = self.employee._hpe_attendance_status_card()
        self.assertEqual(card["value"], "Not checked in")
        self.assertEqual(card["subtitle"], "")
        self.assertEqual(card["url"], "/my/ess/attendance")

    def test_card_with_archived_location_only(self):
        self.assertEqual(self.employee_a.work_location_id, self.loc_cairo)
        self.loc_cairo.active = False
        card = self.employee._hpe_attendance_status_card()
        self.assertEqual(card["value"], "Not checked in")
        self.assertEqual(card["subtitle"], "")

    def test_card_with_extra_location_only(self):
        self.employee_a.work_location_id = False
        self.employee_a.sudo().hpe_extra_work_location_ids = self.loc_cairo
        card = self.employee._hpe_attendance_status_card()
        self.assertEqual(card["value"], "Not checked in")
        self.assertEqual(card["subtitle"], "Tap to check in")

    @freeze_time(NOW)
    def test_checked_in_does_not_read_allowed_locations(self):
        self._open("2026-12-16 06:00:00", hpe_in_work_location_id=self.loc_cairo.id)
        with patch.object(
            type(self.env["hr.employee"]), "_hpe_allowed_work_locations"
        ) as allowed:
            card = self.employee._hpe_attendance_status_card()
        allowed.assert_not_called()
        self.assertEqual(card["value"], "Checked in since 08:00")
        self.assertEqual(card["subtitle"], "Cairo HQ Test")

    def _patch_since(self, error):
        return patch.object(
            type(self.env["hr.employee"]), "_hpe_attendance_since", side_effect=error
        )

    @freeze_time(NOW)
    def test_card_failure_is_isolated(self):
        self._open("2026-12-16 06:00:00")
        with (
            self._patch_since(ValueError("secret detail")),
            self.assertLogs(MODEL_LOGGER, "ERROR") as logs,
        ):
            cards = self.employee._hpe_dashboard_cards()
        self.assertNotIn("attendance_status", [card["key"] for card in cards])
        self.assertEqual(
            [record.getMessage() for record in logs.records],
            [f"Attendance card failed for employee {self.employee_a.id}"],
        )

    @freeze_time(NOW)
    def test_card_database_error_is_raised(self):
        self._open("2026-12-16 06:00:00")
        error = psycopg2.errors.SerializationFailure
        with self._patch_since(error("retry")), self.assertRaises(error):
            self.employee._hpe_dashboard_cards()

    def test_card_keeps_other_cards(self):
        core_card = {"key": "core", "url": "/my/ess"}
        with patch.object(
            HrEmployeeCore, "_hpe_dashboard_cards", lambda _: [core_card]
        ):
            cards = self.employee._hpe_dashboard_cards()
        keys = [card["key"] for card in cards]
        self.assertEqual(keys[0], "core")
        self.assertIn("attendance_status", keys)

    @freeze_time(NOW)
    def test_card_without_timezone(self):
        self.employee_a.resource_calendar_id = False
        self.employee_a.tz = False
        self._open("2026-12-16 06:00:00")
        card = self.employee._hpe_attendance_status_card()
        self.assertTrue(card["value"].startswith("Checked in since "), card)
        self.assertEqual(card["tone"], "success")

    @freeze_time(NOW)
    def test_card_has_no_position(self):
        self._open(
            "2026-12-16 06:00:00",
            in_latitude=30.04321,
            in_longitude=31.23456,
            in_ip_address="203.0.113.77",
            hpe_in_distance_m=8765,
            hpe_in_work_location_id=self.loc_cairo.id,
        )
        text = repr(self.employee._hpe_attendance_status_card())
        self.assertIn("Cairo HQ Test", text)
        for secret in ("30.04", "31.23", "203.0.113.77", "8765"):
            self.assertNotIn(secret, text)


@tagged("post_install", "-at_install")
class TestCardStates(HpeShiftCommon):
    """The table of contracts/methods.md §12.5 (FR-049)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["res.lang"]._lang_get("en_US").time_format = "%H:%M:%S"
        cls.employee = cls.employee_a.with_user(cls.user_a)

    def _card_at(self, local_text):
        with freeze_time(self._hpe_at(local_text)):
            card = self.employee._hpe_attendance_status_card()
        self.assertEqual(set(card), CARD_KEYS)
        self.assertIn(card["tone"], HPE_CARD_TONES)
        return card["value"], card["subtitle"], card["tone"]

    def _absence(self, first, last, **values):
        self.env["resource.calendar.leaves"].with_company(self.company_a).create(
            {
                "name": "HPE Test Absence",
                "company_id": self.company_a.id,
                "date_from": self._hpe_at(first),
                "date_to": self._hpe_at(last),
                **values,
            }
        )

    def test_card_in_every_state(self):
        # A public holiday on Sunday and approved time off on Monday
        self._absence("2026-12-20 00:00", "2026-12-20 23:59:59")
        self._absence(
            "2026-12-21 08:00",
            "2026-12-21 16:00",
            resource_id=self.employee_a.resource_id.id,
            calendar_id=self.schedule.id,
        )
        for name, at, expected in (
            (
                "too early",
                "2026-12-16 06:00",
                ("Not checked in", "Check-in opens at 07:00."),
            ),
            ("possible", "2026-12-16 08:00", ("Not checked in", "Tap to check in")),
            (
                "too late",
                "2026-12-16 16:01",
                ("Not checked in", "Check-in is closed for today"),
            ),
            ("day off", "2026-12-18 10:00", ("Day off", "")),
            ("public holiday", "2026-12-20 10:00", ("Public holiday", "")),
            ("time off", "2026-12-21 10:00", ("Time off", "")),
        ):
            with self.subTest(state=name):
                self.assertEqual(self._card_at(at), (*expected, "neutral"))
        with self.subTest(state="checked in"):
            self.assertTrue(self._hpe_check_at("2026-12-16 08:00")["ok"])
            self.assertEqual(
                self._card_at("2026-12-16 21:00"),
                ("Checked in since 08:00", "Cairo HQ Test", "success"),
            )
        with self.subTest(state="checked in and out"):
            self.assertTrue(self._hpe_check_at("2026-12-16 13:05", "check_out")["ok"])
            self.assertEqual(
                self._card_at("2026-12-16 14:00"),
                ("Checked out at 13:05", "", "neutral"),
            )
        self.employee_a.work_location_id = False
        with self.subTest(state="no location"):
            self.assertEqual(
                self._card_at("2026-12-17 08:00"), ("Not checked in", "", "neutral")
            )
        with self.subTest(state="no location, too early"):
            self.assertEqual(
                self._card_at("2026-12-17 06:00")[1], "Check-in opens at 07:00."
            )

    def test_card_with_a_forgotten_day(self):
        self.assertTrue(self._hpe_check_at("2026-12-15 08:00")["ok"])
        day = format_date(self.env, date(2026, 12, 15))
        missed = f"You did not check out on {day}. Please contact HR."
        self.assertEqual(
            self._card_at("2026-12-16 08:00"), ("Not checked in", missed, "warning")
        )
        self.assertEqual(
            self._card_at("2026-12-18 10:00"), ("Day off", missed, "warning")
        )
        self.assertTrue(self._hpe_check_at("2026-12-16 08:00")["ok"])
        # At work again: the card shows that, the page still names the day
        self.assertEqual(
            self._card_at("2026-12-16 08:01"),
            ("Checked in since 08:00", "Cairo HQ Test", "success"),
        )

    def test_card_and_server_agree(self):
        """The card invites exactly when the server accepts the check-in."""
        for day in range(15, 20):
            for hour in ("06:59", "07:00", "12:00", "16:00", "16:01", "23:30"):
                at = f"2026-12-{day} {hour}"
                with self.subTest(at=at):
                    invites = self._card_at(at)[1] == "Tap to check in"
                    with freeze_time(self._hpe_at(at)):
                        page = self.employee._hpe_attendance_page_values()
                    with self.env.cr.savepoint() as savepoint:
                        accepted = self._hpe_check_at(at)["ok"]
                        savepoint.rollback()
                    self.env.invalidate_all()
                    self.assertEqual(invites, accepted)
                    self.assertEqual(page["can_check_in"], accepted)
