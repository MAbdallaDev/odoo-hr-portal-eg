"""The Arabic catalog of the attendance addon, and its messages in the browser."""

from lxml import html

from odoo.tests import TransactionCase, tagged

from odoo.addons.hr_portal_eg.tests.translation_helpers import (
    HpeArabicMixin,
    HpeTranslationMixin,
)

from .common import HpeAttendanceHttpCommon
from .test_attendance_controller import CHECK, HpeAttendancePageMixin

ADDON = "hr_portal_eg_attendance"


@tagged("post_install", "-at_install")
class TestTranslations(HpeTranslationMixin, TransactionCase):
    ADDON = ADDON


@tagged("post_install", "-at_install")
class TestBrowserMessages(
    HpeArabicMixin, HpeAttendancePageMixin, HpeAttendanceHttpCommon
):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_arabic_setup(["hr_portal_eg", ADDON], cls.user_a)
        cls.arabic = cls._hpe_arabic(ADDON)

    def setUp(self):
        super().setUp()
        self._hpe_login("hpe_emp_a")

    def test_messages_in_arabic(self):
        [messages] = [
            text for text in self.arabic.values() if text.count("o_hpe_msg") == 7
        ]
        expected = {
            node.get("data-key"): node.text
            for node in html.fragments_fromstring(messages)
        }

        response = self.url_open("/ar/my/ess/attendance", allow_redirects=False)

        self.assertEqual(response.status_code, 200)
        page = html.fromstring(response.text)
        self.assertEqual(page.get("dir"), "rtl")
        self.assertEqual(
            {
                node.get("data-key"): node.text_content()
                for node in page.find_class("o_hpe_msg")
            },
            expected,
        )
        self.assertIn(
            self.arabic["Check in"], page.find_class("o_hpe_punch")[0].text_content()
        )

    def test_script_holds_no_text(self):
        self.assertEqual(self._hpe_script_texts(ADDON), [])

    def test_check_answer_in_arabic(self):
        """The script posts to a URL without a language: the user's language counts."""
        response = self._hpe_post(CHECK, self._position("check_out"))

        self.assertEqual(response.status_code, 200)
        answer = response.json()
        self.assertFalse(answer["ok"])
        self.assertEqual(answer["message"], self.arabic["You are not checked in."])
