"""Durations and balances are built from the numbers, in the language of the page."""

from lxml import html

from odoo.tests import tagged

from odoo.addons.hr_portal_eg.tests.translation_helpers import (
    HPE_ARABIC_LANG,
    HpeArabicMixin,
)
from odoo.addons.hr_portal_eg_leave.tools.duration import amount_form

from .common import HpeLeaveHttpCommon

ADDON = "hr_portal_eg_leave"


@tagged("post_install", "-at_install")
class TestDurations(HpeArabicMixin, HpeLeaveHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_arabic_setup(["hr_portal_eg", ADDON], cls.user_b)

    def _employee(self, lang="en_US"):
        return self.employee_a.with_user(self.user_a).with_context(lang=lang)

    def assertTexts(self, lang, unit, expected):
        employee = self._employee(lang)
        for amount, text in expected.items():
            with self.subTest(amount=amount, unit=unit):
                self.assertEqual(employee._hpe_amount_text(amount, unit), text)

    def test_amount_form(self):
        forms = {
            "half": (0.5,),
            "one": (1,),
            "two": (2,),
            "few": (3, 10, 103, 110),
            "many": (11, 21, 99, 111, 199),
            "other": (0, -0.0, 100, 101, 102, 200, 1.5, 2.5, 10.25, -1, -0.5, -4),
        }
        for form, amounts in forms.items():
            for amount in amounts:
                with self.subTest(amount=amount):
                    self.assertEqual(amount_form(amount), form)

    def test_english_texts(self):
        self.assertTexts(
            "en_US",
            "day",
            {
                0.5: "Half a day",
                1: "1 day",
                2: "2 days",
                3: "3 days",
                11: "11 days",
                0: "0 days",
                -0.0: "0 days",
                1.5: "1.5 days",
                10.25: "10.25 days",
                -1: "-1 days",
            },
        )
        self.assertTexts(
            "en_US",
            "hour",
            {
                0.5: "Half an hour",
                1: "1 hour",
                2: "2 hours",
                3: "3 hours",
                40: "40 hours",
                1.5: "1:30 hours",
                0.25: "0:15 hours",
                1.999: "2 hours",
                -1.5: "-1:30 hours",
            },
        )

    def test_arabic_texts(self):
        self.assertTexts(
            HPE_ARABIC_LANG,
            "day",
            {
                0.5: "نصف يوم",
                1: "يوم واحد",
                2: "يومان",
                3: "3 أيام",
                10: "10 أيام",
                11: "11 يومًا",
                21: "21 يومًا",
                100: "100 يوم",
                0: "0 يوم",
                1.5: "1.5 يوم",
            },
        )
        self.assertTexts(
            HPE_ARABIC_LANG,
            "hour",
            {
                0.5: "نصف ساعة",
                1: "ساعة واحدة",
                2: "ساعتان",
                3: "3 ساعات",
                11: "11 ساعة",
                1.5: "1:30 ساعة",
            },
        )

    def _leaves(self):
        """Half a day, two days and an hour and a half, stored in English."""
        half = {
            "request_date_from_period": "am",
            "request_date_to_period": "am",
        }
        hours = {"request_hour_from": 9.0, "request_hour_to": 10.5}
        return [
            self._hpe_make_leave(
                self.employee_a,
                leave_type,
                self._hpe_day(start),
                self._hpe_day(end),
                **vals,
            )
            for leave_type, start, end, vals in (
                (self.type_half, 0, 0, half),
                (self.type_free, 1, 2, {}),
                (self.type_hours, 3, 3, hours),
            )
        ]

    def test_language_of_the_page_not_of_the_request(self):
        leaves = self._leaves()
        # What Odoo stored when the request was made.
        self.assertEqual(leaves[1].duration_display, "2 days")
        arabic = {}
        for lang, texts in (
            ("en_US", ["Half a day", "2 days", "1:30 hours"]),
            (HPE_ARABIC_LANG, ["نصف يوم", "يومان", "1:30 ساعة"]),
        ):
            employee = self._employee(lang)
            rows = {
                row["id"]: row["duration"]
                for row in employee._hpe_time_off_page_values()["rows"]
            }
            arabic[lang] = [rows[leave.id] for leave in leaves]
            with self.subTest(lang=lang):
                self.assertEqual(arabic[lang], texts)
                self.assertEqual(
                    [
                        employee._hpe_leave_detail_values(leave.id)["duration"]
                        for leave in leaves
                    ],
                    texts,
                )

    def test_list_detail_and_preview_agree(self):
        day = self._hpe_day(0)
        self.user_a.lang = HPE_ARABIC_LANG
        self._hpe_login("hpe_emp_a")
        preview = self._hpe_post(
            "/my/ess/time-off/preview",
            data={
                "holiday_status_id": str(self.type_half.id),
                "leave_length": "half",
                "half_day_date": day.isoformat(),
                "half_day_period": "am",
            },
        )
        self.assertEqual(preview.json()["display"], "نصف يوم")
        [half, *_others] = self._leaves()

        for path in ("", f"/{half.id}"):
            with self.subTest(path=path):
                page = html.fromstring(self.url_open(f"/ar/my/ess/time-off{path}").text)
                text = " ".join(page.text_content().split())
                self.assertIn("نصف يوم", text)
                self.assertNotIn("0.5", text)

    def test_number_in_a_sentence(self):
        self.company_a.hpe_authorization_max_hours = 2.5
        values = self._employee()._hpe_authorization_form_values()
        self.assertEqual(values["length_text"], "From 1 hour to 2:30 hours.")
