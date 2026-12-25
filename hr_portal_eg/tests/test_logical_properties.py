"""Right-to-left needs no rule of its own when nothing names left or right."""

import re
from pathlib import Path

from lxml import etree

from odoo.tests import TransactionCase, tagged

PHYSICAL_CLASS = re.compile(
    r"(?<![\w-])(?:"
    r"[mp][lr]-(?:(?:sm|md|lg|xl|xxl)-)?(?:n?\d+|auto)"
    r"|(?:text|float|border|rounded)-(?:(?:sm|md|lg|xl|xxl)-)?(?:left|right)"
    r"|pull-(?:left|right)"
    r")(?![\w-])"
)
PHYSICAL_WORD = re.compile(r"(?<![\w])(?:left|right)(?![\w])")
SCSS_COMMENT = re.compile(r"/\*.*?\*/|//[^\n]*", re.S)
XML_COMMENT = re.compile(r"<!--.*?-->", re.S)

# Values that are names or other data: (template, expression).
BIDI_VALUES = {
    "portal_hpe_dashboard": (
        "header['name']",
        "header['job_title']",
        "header['department']",
        "header['company']",
        "card.get('value') or ''",
        "card.get('subtitle')",
    ),
    "portal_hpe_header_brand": ("res_company.name",),
    "portal_hpe_user_menu": ("hpe_header['name']",),
}


@tagged("post_install", "-at_install")
class TestLogicalProperties(TransactionCase):
    def _hits(self, patterns, regex, comment=None):
        """Return "file: text" for every match in the addons beside the core addon."""
        root = Path(__file__).parents[2]
        files = [
            path
            for addon in sorted(root.glob("hr_portal_eg*"))
            for pattern in patterns
            for path in sorted(addon.glob(pattern))
        ]
        self.assertTrue(files)
        return [
            f"{path.relative_to(root)}: {match}"
            for path in files
            for match in regex.findall(
                comment.sub("", path.read_text()) if comment else path.read_text()
            )
        ]

    def test_no_physical_classes_in_templates(self):
        self.assertEqual(
            self._hits(["views/*.xml"], PHYSICAL_CLASS, XML_COMMENT)
            + self._hits(["static/src/**/*.js"], PHYSICAL_CLASS),
            [],
        )

    def test_no_physical_properties_in_scss(self):
        self.assertEqual(
            self._hits(["static/src/**/*.scss"], PHYSICAL_WORD, SCSS_COMMENT), []
        )

    def test_dates_and_names_in_bdi(self):
        """The dashboard; the pages of specs 003 to 005 have their own tests."""
        views = Path(__file__).parents[1] / "views/portal_templates.xml"
        tree = etree.parse(views)
        for template, expressions in BIDI_VALUES.items():
            [node] = tree.xpath("//template[@id=$name]", name=template)
            for expression in expressions:
                with self.subTest(template=template, expression=expression):
                    shown = node.xpath(".//*[@t-out=$out]", out=expression)
                    self.assertTrue(shown)
                    self.assertEqual({element.tag for element in shown}, {"bdi"})
