"""Dark mode (spec 019): one set of colours, readable in both modes."""

import re
from pathlib import Path

from lxml import etree

from odoo.tests import TransactionCase, tagged

from .theme_helpers import (
    DARK_AUTO,
    DARK_CHOSEN,
    Stylesheet,
    parse_css,
)

THEME_FILE = "hr_portal_eg/static/src/scss/hpe_theme.scss"
COMMENT = re.compile(r"/\*.*?\*/|(?<![:\"'])//[^\n]*|<!--.*?-->", re.S)
LITERAL = re.compile(
    r"(?<!&)#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])"
    r"|(?<![\w-])(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch)\(\s*[\d.]",
    re.I,
)
NAMED_COLOUR = re.compile(
    r":[^;{}]*?(?<![\w$.-])"
    r"(white|black|red|green|blue|gray|grey|orange|yellow|purple|silver)(?![\w(-])"
)
TONES = ("primary", "success", "info", "warning", "danger")
PAGES = ("--body-bg", "--tertiary-bg")


def _theme_stylesheet(env):
    bundle = env["ir.qweb"]._get_asset_bundle("web.assets_frontend", js=False, css=True)
    return Stylesheet(
        parse_css("".join(attachment.raw.decode() for attachment in bundle.css()))
    )


@tagged("post_install", "-at_install")
class TestThemeColours(TransactionCase):
    def _sources(self):
        """Yield (name, text) of every style, script and template of the suite."""
        root = Path(__file__).parents[2]
        for addon in sorted(root.glob("hr_portal_eg*")):
            for pattern in ("static/src/**/*.scss", "static/src/**/*.js"):
                for path in sorted(addon.glob(pattern)):
                    yield str(path.relative_to(root)), path.read_text()
            for path in sorted(addon.glob("views/*.xml")):
                tree = etree.parse(path)
                # The PDF of the contract has its own, always light, style (FR-010).
                for node in tree.xpath("//template[@id='report_hpe_contract']"):
                    node.getparent().remove(node)
                yield str(path.relative_to(root)), etree.tostring(tree).decode()

    def test_no_colour_outside_theme_file(self):
        found, seen = [], set()
        for name, text in self._sources():
            seen.add(name)
            if name == THEME_FILE:
                continue
            text = COMMENT.sub("", text)
            found += [f"{name}: {match.group()}" for match in LITERAL.finditer(text)]
            if name.endswith(".scss"):
                found += [f"{name}: {word}" for word in NAMED_COLOUR.findall(text)]
        self.assertEqual(found, [])
        self.assertIn(THEME_FILE, seen)
        self.assertIn(
            "hr_portal_eg_attendance/static/src/scss/hpe_attendance.scss", seen
        )

    def test_theme_file_names_colours_in_variables_only(self):
        source = dict(self._sources())[THEME_FILE]
        wrong = [
            line.strip()
            for line in COMMENT.sub("", source).splitlines()
            if LITERAL.search(line) and not line.strip().startswith("--")
        ]
        self.assertEqual(wrong, [])

    def test_dark_blocks_are_the_same(self):
        """Following the device and pressing the button give the same page."""
        sheet = _theme_stylesheet(self.env)
        chosen = sheet.dark_block(DARK_CHOSEN)
        self.assertGreater(len(chosen.get("", {})), 20)
        self.assertEqual(sheet.dark_block(DARK_AUTO), chosen)

    def test_dark_only_on_screens(self):
        """Paper stays light; the device is followed by a media query."""
        sheet = _theme_stylesheet(self.env)
        media = {DARK_AUTO: set(), DARK_CHOSEN: set()}
        for query, selector, _declarations in sheet.rules:
            for prefix, queries in media.items():
                if selector.startswith(prefix):
                    queries.add(query)
        self.assertEqual(media[DARK_CHOSEN], {"@media screen"})
        self.assertEqual(
            media[DARK_AUTO],
            {"@media screen and (prefers-color-scheme: dark)"},
        )

    def test_themed_pages_only(self):
        """No rule of the theme file reaches a page without the marker."""
        root = Path(__file__).parents[2]
        source = COMMENT.sub("", (root / THEME_FILE).read_text())

        def selectors(rules_source):
            for _media, selector, _declarations in parse_css(rules_source):
                if not selector.startswith("@"):
                    yield selector

        # A mixin draws nothing by itself: parse_css drops every "@" block but
        # @media and @supports.
        found = list(selectors(source))
        self.assertTrue(found)
        self.assertEqual(
            [s for s in found if not s.startswith("html:has(.o_hpe_theme)")], []
        )


@tagged("post_install", "-at_install")
class TestThemeContrast(TransactionCase):
    """research.md R4: text 4.5:1, edges of fields and focus rings 3:1."""

    def setUp(self):
        super().setUp()
        self.sheet = _theme_stylesheet(self.env)

    def _check(self, pairs, minimum):
        wrong = []
        for mode in ("light", "dark"):
            for foreground, background in pairs:
                ratio = self.sheet.contrast(mode, foreground, background)
                if ratio < minimum:
                    wrong.append(f"{mode}: {foreground} on {background} {ratio:.2f}")
        self.assertEqual(wrong, [])

    def _pairs(self, foregrounds, backgrounds):
        return [
            (f"var({foreground})", f"var({background})")
            for foreground in foregrounds
            for background in backgrounds
        ]

    def test_dark_is_dark_and_light_is_light(self):
        for name in PAGES:
            with self.subTest(name=name):
                value = f"var({name})"
                self.assertGreater(self.sheet.colour("light", value)[0], 200)
                self.assertLess(self.sheet.colour("dark", value)[0], 60)

    def test_text(self):
        self._check(
            self._pairs(["--body-color"], [*PAGES, "--secondary-bg"])
            + self._pairs(
                ["--secondary-color", "--link-color", "--link-hover-color"], PAGES
            )
            + self._pairs(["--danger-text-emphasis", "--primary"], ["--body-bg"])
            + [
                (f"var(--{tone}-text-emphasis)", f"var(--{tone}-bg-subtle)")
                for tone in TONES
            ],
            4.5,
        )

    def test_welcome_band(self):
        self._check([("white", "rgb(var(--primary-rgb))")], 4.5)

    def test_icons_edges_and_focus(self):
        self._check(
            self._pairs(["--o-hpe-icon"], ["--o-hpe-icon-bg", "--o-hpe-surface"])
            + self._pairs(["--o-hpe-control-border", "--o-hpe-focus"], PAGES),
            3,
        )

    def test_buttons(self):
        for mode in ("light", "dark"):
            get = lambda selector, prop: self.sheet.component(mode, selector, prop)  # noqa: E731, B023
            for selector in (".btn-primary", ".btn-danger"):
                for text, back, minimum in (
                    ("--btn-color", "--btn-bg", 4.5),
                    ("--btn-hover-color", "--btn-hover-bg", 4.5),
                    ("--btn-bg", None, 3),
                ):
                    with self.subTest(mode=mode, selector=selector, pair=text):
                        behind = get(selector, back) if back else "var(--body-bg)"
                        ratio = self.sheet.contrast(mode, get(selector, text), behind)
                        self.assertGreaterEqual(ratio, minimum)
            for selector in (".btn-outline-primary", ".btn-outline-danger"):
                for name in PAGES:
                    with self.subTest(mode=mode, selector=selector, behind=name):
                        ratio = self.sheet.contrast(
                            mode, get(selector, "--btn-color"), f"var({name})"
                        )
                        self.assertGreaterEqual(ratio, 4.5)
