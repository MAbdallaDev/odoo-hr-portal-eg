from datetime import date, timedelta

from odoo.tests import BaseCase, tagged

from odoo.addons.hr_portal_eg.tools import profile


@tagged("post_install", "-at_install")
class TestProfileHelpers(BaseCase):
    def test_status_none(self):
        today = date(2026, 6, 15)
        self.assertEqual(profile.contract_status(today, False, False), "none")

    def test_status_upcoming(self):
        today = date(2026, 6, 15)
        self.assertEqual(
            profile.contract_status(today, today + timedelta(days=1), False),
            "upcoming",
        )

    def test_status_active_open_ended(self):
        today = date(2026, 6, 15)
        self.assertEqual(
            profile.contract_status(today, today - timedelta(days=10), False),
            "active",
        )

    def test_status_active_until_today(self):
        today = date(2026, 6, 15)
        self.assertEqual(
            profile.contract_status(today, today - timedelta(days=10), today), "active"
        )

    def test_status_ended(self):
        today = date(2026, 6, 15)
        self.assertEqual(
            profile.contract_status(
                today, today - timedelta(days=10), today - timedelta(days=1)
            ),
            "ended",
        )

    def test_status_start_today_is_active(self):
        today = date(2026, 6, 15)
        self.assertEqual(profile.contract_status(today, today, False), "active")

    def test_hhmm(self):
        self.assertEqual(profile.float_to_hhmm(8.0), "08:00")
        self.assertEqual(profile.float_to_hhmm(16.5), "16:30")
        self.assertEqual(profile.float_to_hhmm(13.25), "13:15")
        self.assertEqual(profile.float_to_hhmm(24.0), "24:00")
        self.assertEqual(profile.float_to_hhmm(0.0), "00:00")
        self.assertEqual(profile.float_to_hhmm(None), "00:00")
        self.assertEqual(profile.float_to_hhmm(25), "24:00")
        self.assertEqual(profile.float_to_hhmm(-1), "00:00")

    def test_hhmm_rounds_minutes(self):
        self.assertEqual(profile.float_to_hhmm(7.999), "08:00")

    def test_format_hours(self):
        self.assertEqual(profile.format_hours(40.0), "40")
        self.assertEqual(profile.format_hours(37.5), "37.5")
        self.assertEqual(profile.format_hours(38.25), "38.25")
        self.assertEqual(profile.format_hours(0), "")
        self.assertEqual(profile.format_hours(None), "")
        self.assertEqual(profile.format_hours(-3), "")

    def test_limit_constant(self):
        self.assertEqual(profile.HPE_DEPARTMENT_MEMBERS_LIMIT, 100)

    def test_company_initials(self):
        cases = {
            "Nile Heights Developments": "NH",
            "(acme) - 7 sons": "A7",
            "شركة النيل": "شا",
            "Acme": "A",
            "  nile   heights  ": "NH",
            None: "",
            False: "",
            "": "",
            "---": "",
        }
        for name, initials in cases.items():
            with self.subTest(name=name):
                self.assertEqual(profile.company_initials(name), initials)

    def test_local_name(self):
        cases = [
            (("ar_001", "Mona Adel", " منى عادل "), "منى عادل"),
            (("ar_001", "Mona Adel", "   "), "Mona Adel"),
            (("ar_001", "Mona Adel", ""), "Mona Adel"),
            (("ar_SY", "Mona Adel", "منى عادل"), "منى عادل"),
            (("en_US", "Mona Adel", "منى عادل"), "Mona Adel"),
            (("ar_001", "", "منى عادل"), "منى عادل"),
        ]
        for empty in (None, False):
            cases += [
                ((empty, "Mona Adel", "منى عادل"), "Mona Adel"),
                (("ar_001", "Mona Adel", empty), "Mona Adel"),
                (("ar_001", empty, "منى عادل"), "منى عادل"),
                (("en_US", empty, "منى عادل"), ""),
                (("ar_001", empty, empty), ""),
            ]
        for args, expected in cases:
            with self.subTest(args=args):
                self.assertEqual(profile.local_name(*args), expected)

    def test_job_title_text(self):
        job = "Sales Representative"
        cases = [
            ((job, job, False), job),
            ((job, "Key Account Lead", True), "Key Account Lead"),
            ((job, "Key Account Lead", False), job),
            ((job, "", True), job),
            (("", "Consultant", False), "Consultant"),
        ]
        for empty in (None, False):
            cases += [
                ((job, empty, True), job),
                ((job, empty, False), job),
                ((empty, "Consultant", False), "Consultant"),
                ((empty, "Consultant", True), "Consultant"),
                ((job, "Key Account Lead", empty), job),
                ((empty, empty, empty), ""),
            ]
        for args, expected in cases:
            with self.subTest(args=args):
                self.assertEqual(profile.job_title_text(*args), expected)

    def test_day_position(self):
        # 0 is Monday in both; a week starts on 1 (Monday) to 7 (Sunday).
        for week_start, first in (("1", "0"), ("6", "5"), ("7", "6")):
            with self.subTest(week_start=week_start):
                days = sorted(
                    "0123456", key=lambda day: profile.day_position(day, week_start)
                )
                self.assertEqual(days[0], first)
                self.assertIn("0123456", "".join(days * 2))
