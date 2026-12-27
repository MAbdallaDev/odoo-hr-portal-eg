"""Demo data of the attendance addon, and the dashboard of every persona.

Runs only where demo data is loaded: `make demo-test`, or `make demo-ci` in Docker.
"""

import re
from datetime import date, datetime, time, timedelta
from unittest import SkipTest

import pytz
from freezegun import freeze_time
from lxml import html

from odoo import fields
from odoo.tests import TransactionCase, tagged
from odoo.tests.common import loaded_demo_data

from odoo.addons.hr_portal_eg.tests.common import HpeHttpCommon
from odoo.addons.hr_portal_eg.tests.translation_helpers import HPE_ARABIC_LANG

LOGINS = (
    "mona",
    "youssef",
    "mostafa",
    "karim",
    "hala",
    "omar",
    "ahmed",
    "sara.customer",
)


@tagged("post_install", "-at_install")
class TestAttendanceDemo(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if not loaded_demo_data(cls.env):
            raise SkipTest("Demo data is not loaded")

    def _location(self, name):
        return self.env.ref(f"hr_portal_eg.hpe_work_location_{name}")

    def _employee(self, name):
        return self.env.ref(f"hr_portal_eg.hpe_employee_{name}")

    def test_geofences(self):
        for name, latitude, longitude, radius, accuracy in (
            ("cairo_hq", 30.0712, 31.0175, 150, 50),
            ("alexandria", 31.2001, 29.9187, 200, 50),
            ("riyadh", 24.7136, 46.6753, 150, 50),
            ("minya", 28.1099, 30.7503, 5000, 500),
        ):
            with self.subTest(location=name):
                location = self._location(name)
                self.assertTrue(location.hpe_geofence_enabled)
                self.assertAlmostEqual(location.hpe_latitude, latitude, places=4)
                self.assertAlmostEqual(location.hpe_longitude, longitude, places=4)
                self.assertEqual(location.hpe_radius_m, radius)
                self.assertEqual(location.hpe_max_accuracy_m, accuracy)
        self.assertFalse(self._location("home").hpe_geofence_enabled)

    def test_closed_attendances(self):
        week_ago = fields.Datetime.now() - timedelta(days=8)
        for name, count in (("mona", 3), ("youssef", 3), ("ahmed", 0)):
            with self.subTest(employee=name):
                attendances = self.env["hr.attendance"].search(
                    [("employee_id", "=", self._employee(name).id)]
                )
                self.assertEqual(len(attendances), count)
                for attendance in attendances:
                    self.assertTrue(attendance.check_out)
                    self.assertGreater(attendance.check_in, week_ago)
                    self.assertEqual(attendance.in_mode, "hpe_portal")

    def test_allowed_locations(self):
        for name, *locations in (
            ("mona", "cairo_hq"),
            ("youssef", "alexandria"),
            ("mostafa", "cairo_hq", "minya"),
            ("ahmed", "riyadh"),
        ):
            with self.subTest(employee=name):
                allowed = self._employee(name)._hpe_allowed_work_locations()
                self.assertEqual(
                    set(allowed), {self._location(location) for location in locations}
                )

    def test_any_time_schedule(self):
        """HR sets it, and the page can be tried on a Friday night (quickstart §7)."""
        mostafa = self._employee("mostafa")
        schedule = self.env.ref("hr_portal_eg_attendance.hpe_calendar_any_time")
        self.assertEqual(schedule.company_id, mostafa.company_id)
        self.assertFalse(
            self.env["hr.employee"].search([("resource_calendar_id", "=", schedule.id)])
        )
        friday = fields.Date.today()
        friday += timedelta(days=(4 - friday.weekday()) % 7)
        moment = pytz.timezone("Africa/Cairo").localize(
            datetime.combine(friday, time(23))
        )
        employee = mostafa.with_user(mostafa.user_id)
        with freeze_time(moment.astimezone(pytz.utc)):
            self.assertEqual(
                employee._hpe_attendance_status()["refusal"], ("day_off", {})
            )
            mostafa.resource_calendar_id = schedule
            location = self._location("minya")
            answer = employee._hpe_attendance_check(
                "check_in",
                location.hpe_latitude,
                location.hpe_longitude,
                10,
                int(moment.timestamp() * 1000),
            )
        self.assertEqual(answer["code"], "checked_in", answer)
        self.assertEqual(mostafa.last_attendance_id.date, friday)

    def test_hala_is_attendance_officer(self):
        hala = self.env.ref("hr_portal_eg.hpe_user_hala")
        self.assertTrue(hala.has_group("hr_attendance.group_hr_attendance_user"))


@tagged("post_install", "-at_install")
class TestPersonaDashboards(HpeHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if not loaded_demo_data(cls.env):
            raise SkipTest("Demo data is not loaded")
        if cls.env["ir.module.module"]._get("hr_portal_eg_leave").state != "installed":
            raise SkipTest("needs hr_portal_eg_leave")

    @staticmethod
    def _working_moment():
        """10:00 or 11:00 of the next working day: the card depends on the hour."""
        day = date.today()
        while day.weekday() in (4, 5):
            day += timedelta(days=1)
        return datetime.combine(day, time(8))

    def test_cards_of_each_persona(self):
        for login, values in (
            ("mona", ["10 days", "1", "Not checked in"]),
            ("youssef", ["14 days", "0", "Not checked in"]),
            ("mostafa", ["14 days", "0", "Not checked in"]),
            ("ahmed", ["14 days", "0", "Not checked in"]),
        ):
            with (
                self.subTest(login=login),
                freeze_time(self._working_moment(), tick=True),
            ):
                self.authenticate(login, "demo")
                response = self.url_open("/my/ess", allow_redirects=False)
                self.assertEqual(response.status_code, 200)
                page = html.fromstring(response.text)
                self.assertEqual(
                    [
                        " ".join(value.text_content().split())
                        for value in page.find_class("o_hpe_card_value")
                    ],
                    values,
                )
                self.assertEqual(len(page.find_class("o_hpe_tile")), 5)

    def test_no_access_personas(self):
        for login in ("sara.customer", "omar"):
            with self.subTest(login=login):
                self.authenticate(login, "demo")
                response = self.url_open("/my/ess", allow_redirects=False)
                self.assertEqual(response.status_code, 303)
                self.assertEqual(
                    response.headers["Location"], "/my?hpe_notice=no_access"
                )
                home = self.url_open("/my", allow_redirects=False)
                self.assertEqual(home.status_code, 200)
                self.assertNotIn("portal_hpe_category", home.text)

    def test_every_login_works(self):
        for login in LOGINS:
            with self.subTest(login=login):
                session = self.authenticate(login, "demo")
                user = self.env["res.users"].search([("login", "=", login)])
                self.assertEqual(session.uid, user.id)
                response = self.url_open("/my", allow_redirects=False)
                self.assertEqual(response.status_code, 200)


@tagged("post_install", "-at_install")
class TestArabicPersonaPages(HpeHttpCommon):
    """The five pages of Mona as she reads them, in Arabic and in English."""

    PAGES = (
        "/my/ess",
        "/my/ess/profile",
        "/my/ess/contract",
        "/my/ess/department",
        "/my/ess/attendance",
    )
    LATIN_WORD = re.compile(r"[A-Za-z][A-Za-z0-9.@_-]*")
    ARABIC_LETTER = re.compile("[\u0600-\u06ff]")
    # The company name and its initials in the header are not translated (glossary);
    # the others are the same words in Arabic. _text leaves out the languages of
    # the menu, each in its own words (G-L1-133).
    ALLOWED = {"Nile", "Heights", "Developments", "NH", "GPS", "HTTPS", "PDF"}

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if not loaded_demo_data(cls.env):
            raise SkipTest("Demo data is not loaded")
        cls.env["res.lang"]._activate_lang(HPE_ARABIC_LANG)
        cls.env["ir.module.module"].search(
            [("state", "=", "installed")]
        )._update_translations([HPE_ARABIC_LANG])
        cls.mona = cls.env.ref("hr_portal_eg.hpe_user_mona")

    def _text(self, path, direction):
        response = self.url_open(path, allow_redirects=False)
        self.assertEqual(response.status_code, 200, path)
        page = html.fromstring(response.text)
        self.assertEqual(page.get("dir") or "ltr", direction, path)
        for node in page.xpath(
            "//head | //script | //style | //a[hasclass('js_change_lang')]"
        ):
            node.drop_tree()
        return " ".join(page.xpath("string(//body)").split())

    def test_no_english_left(self):
        self.mona.lang = HPE_ARABIC_LANG
        email = self.env.ref("hr_portal_eg.hpe_employee_mona").work_email
        self.authenticate("mona", "demo")
        for path in self.PAGES:
            with self.subTest(path=path):
                text = self._text(f"/ar{path}", "rtl")
                self.assertIn("منى عادل", text)
                words = set(self.LATIN_WORD.findall(text))
                self.assertFalse(words - self.ALLOWED - {email})

    def test_english_pages_unchanged(self):
        self.mona.lang = "en_US"
        self.authenticate("mona", "demo")
        for path in self.PAGES:
            with self.subTest(path=path):
                text = self._text(path, "ltr")
                self.assertIn("Mona Adel", text)
                self.assertFalse(self.ARABIC_LETTER.findall(text))
