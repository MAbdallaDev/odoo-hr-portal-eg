"""The Arabic catalog of the leave addon, and its messages in the browser."""

from lxml import html

from odoo.tests import TransactionCase, tagged

from odoo.addons.hr_portal_eg.tests.translation_helpers import (
    HpeArabicMixin,
    HpeTranslationMixin,
)

from .common import HpeLeaveHttpCommon

ADDON = "hr_portal_eg_leave"
PAGE = "/my/ess/time-off"


@tagged("post_install", "-at_install")
class TestTranslations(HpeTranslationMixin, TransactionCase):
    ADDON = ADDON


@tagged("post_install", "-at_install")
class TestBrowserMessages(HpeArabicMixin, HpeLeaveHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_arabic_setup(["hr_portal_eg", ADDON], cls.user_a)
        cls.arabic = cls._hpe_arabic(ADDON)

    def setUp(self):
        super().setUp()
        self._hpe_login("hpe_emp_a")

    def _page(self, path):
        response = self.url_open(f"/ar{PAGE}{path}", allow_redirects=False)
        self.assertEqual(response.status_code, 200)
        page = html.fromstring(response.text)
        self.assertEqual(page.get("dir"), "rtl")
        return page

    def _arabic_text(self, start):
        """The Arabic text of the one entry that is an element starting like this."""
        [text] = [ar for en, ar in self.arabic.items() if en.startswith(start)]
        return html.fragment_fromstring(text).text

    def test_messages_in_arabic(self):
        page = self._page("/new")

        [expired] = page.xpath("//span[@data-key='expired']")
        self.assertEqual(
            expired.text_content(), self._arabic_text('<span class="o_hpe_msg d-none"')
        )
        [types] = page.xpath("//select[@name='holiday_status_id']")
        self.assertEqual(
            types[0].text_content(),
            html.fromstring(
                self.arabic['<option value="">Choose a type</option>']
            ).text_content(),
        )
        # A type without a balance: the script shows this text as the balance.
        [free] = types.xpath(f"./option[@value='{self.type_free.id}']")
        self.assertIn(self.arabic["Not needed"], free.attrib.values())
        [paid] = types.xpath(f"./option[@value='{self.type_paid.id}']")
        self.assertIn(
            self.arabic["%(amount)s days"] % {"amount": "10"}, paid.attrib.values()
        )

    def test_script_holds_no_text(self):
        self.assertEqual(self._hpe_script_texts(ADDON), [])

    def test_preview_answer_in_arabic(self):
        """The script posts to a URL without a language: the user's language counts."""
        two_days = self._hpe_values(self.type_free, self._hpe_day(0), self._hpe_day(1))

        answer = self._hpe_post(f"{PAGE}/preview", two_days).json()

        self.assertTrue(answer["ok"], answer)
        # Odoo formats the duration of a request, with its own Arabic plural.
        self.assertIn("2 أيام", answer.values())
        wrong = self._hpe_values(self.type_free, self._hpe_day(1), self._hpe_day(0))
        answer = self._hpe_post(f"{PAGE}/preview", wrong).json()
        self.assertFalse(answer["ok"])
        self.assertEqual(
            answer["message"],
            self.arabic["The end date must be on or after the start date."],
        )
