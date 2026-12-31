import re

from odoo.tests import TransactionCase, tagged
from odoo.tools import file_open

SCSS = "hr_portal_eg/static/src/scss/hpe_portal.scss"
FOLDER = "hr_portal_eg/static/fonts/cairo/"


@tagged("post_install", "-at_install")
class TestArabicFont(TransactionCase):
    """Arabic pages bring their font (spec 019, decision 25)."""

    def test_files_are_in_the_addon(self):
        with file_open(SCSS) as source:
            code = source.read()
        urls = re.findall(r'url\("([^"]+)"\)', code)
        self.assertEqual(len(urls), 2)
        for url in urls:
            with self.subTest(url=url):
                # No request to another server: it would see who opens the portal
                self.assertTrue(url.startswith("/" + FOLDER))
                with file_open(url[1:], "rb") as font:
                    self.assertEqual(font.read(4), b"wOF2")
        with file_open(FOLDER + "OFL.txt") as licence:
            self.assertIn("SIL Open Font License", licence.read())

    def test_only_in_right_to_left_pages(self):
        css = self.env["ir.qweb"]._get_asset_bundle("web.assets_frontend").css()
        css = b"".join(css.mapped("raw")).decode()
        rules = re.findall(r'([^{}]+)\{[^{}]*font-family: "Cairo", ', css)
        self.assertEqual(len(rules), 1)
        self.assertIn('html[dir="rtl"]', rules[0])
