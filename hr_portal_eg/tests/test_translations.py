"""The Arabic catalog of the core addon, and the language of a real page."""

import re
from pathlib import Path
from unittest.mock import patch

from lxml import html

from odoo.tests import TransactionCase, tagged
from odoo.tools import file_path

from ..controllers.portal import HrPortal
from ..tools.validation import HpeUserError, parse_date, parse_float
from .common import HpeHttpCommon
from .translation_helpers import HpeArabicMixin, HpeTranslationMixin

ARABIC = re.compile("[\u0600-\u06ff]")


@tagged("post_install", "-at_install")
class TestTranslations(HpeTranslationMixin, TransactionCase):
    ADDON = "hr_portal_eg"

    def test_no_view_chooses_a_text_by_language(self):
        """Arabic comes from the catalog alone, so HR can correct it (spec 019)."""
        views = sorted(Path(file_path(f"{self.ADDON}/views")).glob("*.xml"))
        self.assertTrue(views)
        self.assertEqual(
            [view.name for view in views if ARABIC.search(view.read_text())], []
        )


@tagged("post_install", "-at_install")
class TestArabicPages(HpeArabicMixin, HpeHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_arabic_setup(["hr_portal_eg"], cls.user_a)
        cls.arabic = cls._hpe_arabic("hr_portal_eg")

    def test_validation_message_in_arabic(self):
        """The lazy texts of tools/validation.py follow the language of the request."""

        def dashboard_items(controller, employee):
            texts = []
            for parse, value, limits in (
                (parse_date, "x", {}),
                (parse_float, "9", {"minimum": 1, "maximum": 3}),
            ):
                try:
                    parse(value, **limits)
                except HpeUserError as error:
                    texts.append(controller._hpe_error_message(error))
            return [], [
                {"title": text, "url": "/my/ess", "icon": "fa-user"} for text in texts
            ]

        self._hpe_login("hpe_emp_a")
        with patch.object(HrPortal, "_hpe_dashboard_items", dashboard_items):
            response = self.url_open("/ar/my/ess", allow_redirects=False)

        self.assertEqual(response.status_code, 200)
        page = html.fromstring(response.text)
        self.assertEqual(page.get("dir"), "rtl")
        self.assertEqual(
            [
                " ".join(tile.text_content().split())
                for tile in page.find_class("o_hpe_tile")
            ],
            [
                self.arabic["Please enter a valid date."],
                self.arabic["Please enter a number between %(min)s and %(max)s."]
                % {"min": 1, "max": 3},
            ],
        )
