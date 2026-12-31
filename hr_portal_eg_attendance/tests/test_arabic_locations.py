"""The Arabic name of a work location on the page, the card and in the messages."""

from lxml import html

from odoo.tests import tagged

from odoo.addons.hr_portal_eg.tests.translation_helpers import (
    HPE_ARABIC_LANG,
    HpeArabicMixin,
)

from .common import CAIRO, HpeAttendanceCommon, HpeAttendanceHttpCommon
from .test_attendance_controller import CHECK, HpeAttendancePageMixin

CAIRO_AR = "المقر الرئيسي بالقاهرة"
ALEX_AR = "فرع الإسكندرية"


@tagged("post_install", "-at_install")
class TestArabicLocations(HpeAttendanceCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["res.lang"]._activate_lang(HPE_ARABIC_LANG)
        cls.loc_cairo.hpe_name_ar = CAIRO_AR
        cls.loc_alex.hpe_name_ar = ALEX_AR
        cls.employee_a.hpe_extra_work_location_ids = cls.loc_alex

    def _as_a(self, lang=HPE_ARABIC_LANG):
        """The employee as a page of the portal has it: no superuser, one language."""
        return self.employee_a.with_user(self.user_a).with_context(lang=lang)

    def _shown(self, lang=HPE_ARABIC_LANG):
        """Check in; return every shown location: page, rows, card and answer."""
        employee = self._as_a(lang)
        answer = self._hpe_check(employee)
        self.assertTrue(answer["ok"], answer)
        page = employee._hpe_attendance_page_values()
        return {
            "answer": answer["location_name"],
            "since": page["since_location"],
            "names": page["location_names"],
            "today": [row["location"] for row in page["today_rows"]],
            "weeks": [
                row["location"]
                for week in page["weeks"]
                for day in week["days"]
                for row in day["rows"]
            ],
            "card": employee._hpe_attendance_status_card()["subtitle"],
        }

    def _expected(self, cairo, alex):
        return {
            "answer": cairo,
            "since": cairo,
            "names": [cairo, alex],
            "today": [cairo],
            "weeks": [cairo],
            "card": cairo,
        }

    def test_page_values(self):
        shown = self._shown()
        expected = self._expected(CAIRO_AR, ALEX_AR)
        for key in ("since", "names", "today", "weeks"):
            with self.subTest(key=key):
                self.assertEqual(shown[key], expected[key])

    def test_card_subtitle(self):
        self.assertEqual(self._shown()["card"], CAIRO_AR)

    def test_messages(self):
        employee = self._as_a()
        outside = self._hpe_check(employee, lat=self._hpe_offset_lat(CAIRO[0], 400))
        self.assertEqual(outside["code"], "outside")
        self.assertEqual(outside["location_name"], CAIRO_AR)
        self.assertIn(CAIRO_AR, outside["message"])
        self.assertNotIn("Cairo HQ Test", outside["message"])

        low = self._hpe_check(employee, accuracy=80)
        self.assertEqual(low["code"], "low_accuracy")
        self.assertEqual(low["location_name"], CAIRO_AR)

        checked_in = self._hpe_check(employee)
        self.assertEqual(checked_in["code"], "checked_in")
        self.assertEqual(checked_in["location_name"], CAIRO_AR)
        self.assertIn(CAIRO_AR, checked_in["message"])
        self.assertNotIn("Cairo HQ Test", checked_in["message"])

        checked_out = self._hpe_check(employee, "check_out")
        self.assertEqual(checked_out["code"], "checked_out")
        self.assertEqual(checked_out["location_name"], CAIRO_AR)

    def test_stored_location_keeps_normal_name(self):
        employee = self._as_a()
        self.assertTrue(self._hpe_check(employee)["ok"])
        self.assertTrue(self._hpe_check(employee, "check_out")["ok"])
        attendance = self.employee_a.last_attendance_id
        self.assertEqual(attendance.in_location, "Cairo HQ Test")
        self.assertEqual(attendance.out_location, "Cairo HQ Test")

    def test_empty_arabic_name_shows_normal_name(self):
        (self.loc_cairo | self.loc_alex).write({"hpe_name_ar": "  "})
        self.assertEqual(
            self._shown(), self._expected("Cairo HQ Test", "Alexandria Test")
        )

    def test_english_page_shows_normal_name(self):
        self.assertEqual(
            self._shown("en_US"), self._expected("Cairo HQ Test", "Alexandria Test")
        )


@tagged("post_install", "-at_install")
class TestArabicLocationPage(
    HpeArabicMixin, HpeAttendancePageMixin, HpeAttendanceHttpCommon
):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_arabic_setup(["hr_portal_eg", "hr_portal_eg_attendance"], cls.user_a)
        cls.loc_cairo.hpe_name_ar = CAIRO_AR

    def test_check_from_an_arabic_page(self):
        self._hpe_login("hpe_emp_a")

        answer = self._hpe_post(CHECK, self._position()).json()

        self.assertTrue(answer["ok"], answer)
        arabic = self._hpe_arabic("hr_portal_eg_attendance")
        text = arabic["You are checked in at %(location)s."]
        self.assertEqual(answer["message"], text % {"location": CAIRO_AR})
        page = self.url_open("/ar/my/ess/attendance", allow_redirects=False).text
        self.assertIn(CAIRO_AR, page)
        self.assertNotIn("Cairo HQ Test", page)


@tagged("post_install", "-at_install", "hpe_security")
class TestArabicLocationSecurity(
    HpeArabicMixin, HpeAttendancePageMixin, HpeAttendanceHttpCommon
):
    HOSTILE = '<script>place()</script>"><img src=x onerror=place()>'

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_arabic_setup(["hr_portal_eg", "hr_portal_eg_attendance"], cls.user_a)
        cls.loc_cairo.hpe_name_ar = cls.HOSTILE

    def test_hostile_location_escaped(self):
        self._hpe_login("hpe_emp_a")

        response = self._hpe_post(CHECK, self._position())

        # The message is JSON: the script of the page writes it with textContent.
        self.assertEqual(
            response.headers["Content-Type"], "application/json; charset=utf-8"
        )
        self.assertIn(self.HOSTILE, response.json()["message"])
        for path in ("/ar/my/ess/attendance", "/ar/my/ess"):
            with self.subTest(path=path):
                text = self.url_open(path, allow_redirects=False).text
                self.assertIn("&lt;script&gt;place()", text)
                self.assertNotIn("<script>place()", text)
                self.assertFalse(html.fromstring(text).xpath("//img[@onerror]"))
