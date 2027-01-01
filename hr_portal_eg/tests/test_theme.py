"""Dark mode (spec 019): one set of colours, readable in both modes."""

import re
from pathlib import Path
from unittest.mock import patch

from lxml import etree, html

from odoo.tests import TransactionCase, tagged

from ..controllers.portal import HrPortal
from .common_profile import HpeProfileHttpCommon
from .test_contract_sheet import HpeContractSheetMixin
from .theme_helpers import (
    DARK_AUTO,
    DARK_CHOSEN,
    THEME_ROOT,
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
TONES = ("primary", "secondary", "success", "info", "warning", "danger")
PAGES = ("--body-bg", "--tertiary-bg")


def _theme_stylesheet(env):
    bundle = env["ir.qweb"]._get_asset_bundle("web.assets_frontend", js=False, css=True)
    css = "".join(attachment.raw.decode() for attachment in bundle.css())
    # A SCSS error does not raise: Odoo serves the old stylesheet with a message.
    _old, failed, message = css.partition("css_error_message {")
    if failed:
        raise AssertionError(f"The stylesheet does not compile:{message[:500]}")
    return Stylesheet(parse_css(css))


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

    def test_dark_dims_behind_a_question(self):
        """The browser dims by a tenth: that does not show on a dark page."""
        sheet = _theme_stylesheet(self.env)
        for prefix in (DARK_AUTO, DARK_CHOSEN):
            with self.subTest(prefix=prefix):
                rule = sheet.dark_block(prefix).get(" .o_hpe_confirm::backdrop", {})
                self.assertEqual(rule.get("background-color"), "var(--o-hpe-backdrop)")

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
        self.assertEqual([s for s in found if not s.startswith(THEME_ROOT)], [])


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

    def test_card_body_and_footer(self):
        """Odoo paints every card body white, and the language button light orange."""
        dark = self.sheet.dark_block(DARK_CHOSEN)
        body = dark.get(" .card .card-body", {})
        self.assertEqual(body.get("background-color"), "transparent")
        self.assertEqual(body.get("color"), "var(--o-hpe-text)")
        muted = dark.get(" .card .card-body .text-muted", {})
        self.assertEqual(muted.get("color"), "var(--secondary-color) !important")
        language = [
            declarations["--btn-color"]
            for _media, selector, declarations in self.sheet.rules
            if selector.startswith(THEME_ROOT + " .o_footer_copyright")
            and "--btn-color" in declarations
        ]
        self.assertTrue(language)
        self._check(
            [(colour, f"var({name})") for colour in language for name in PAGES]
            + [("var(--body-color)", "var(--body-bg)")],
            4.5,
        )

    def test_light_surfaces_are_dark(self):
        """/my and the password page: readable is not enough, they were still white."""
        dark = self.sheet.dark_block(DARK_CHOSEN)
        card = dark.get(" .bg-100", {})
        button = dark.get(" .btn-light", {})
        self.assertEqual(card.get("background-color"), "var(--secondary-bg) !important")
        self.assertEqual(button.get("--btn-bg"), "var(--secondary-bg)")
        for background in ("--secondary-bg-subtle", "--secondary-bg"):
            colour = self.sheet.colour("dark", f"var({background})")
            self.assertLess(colour[0], 90, background)
        for text, back in (
            (card.get("color"), card.get("background-color")),
            (button.get("--btn-color"), button.get("--btn-bg")),
            (button.get("--btn-hover-color"), button.get("--btn-hover-bg")),
        ):
            ratio = self.sheet.contrast("dark", text, back)
            self.assertGreaterEqual(ratio, 4.5, (text, back))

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


class HpeThemeMixin(HpeContractSheetMixin):
    def _theme_page(self, path, login="hpe_emp_a", status=200):
        if login:
            self._hpe_login(login)
        else:
            self.authenticate(None, None)
        response = self.url_open(path)
        self.assertEqual(response.status_code, status, path)
        return html.fromstring(response.text)

    def _markers(self, page):
        return page.xpath(
            "//*[contains(concat(' ', normalize-space(@class), ' '), ' o_hpe_theme ')]"
        )


@tagged("post_install", "-at_install")
class TestThemeScope(HpeThemeMixin, HpeProfileHttpCommon):
    """spec.md, "Scope": which pages take part, and for whom."""

    EMPLOYEE_PAGES = (
        "/my/ess",
        "/my/ess/profile",
        "/my/ess/contract",
        "/my/ess/department",
        "/my",
        "/my/home",
        "/my/security",
    )

    def test_pages_of_the_employee_are_marked(self):
        for path in self.EMPLOYEE_PAGES:
            with self.subTest(path=path):
                page = self._theme_page(path)

                [marker] = self._markers(page)
                self.assertEqual(
                    [node.get("id") for node in marker.iterancestors("div")][-1],
                    "wrapwrap",
                )

    def test_other_persons_have_no_marker(self):
        no_access = self._hpe_new_user("hpe_no_access", "base.group_portal")
        self._hpe_new_employee("HPE No Access", no_access).hpe_portal_enabled = False
        for login in ("hpe_customer", "hpe_no_access", "hpe_plain"):
            for path in ("/my", "/my/security"):
                with self.subTest(login=login, path=path):
                    self.assertEqual(self._markers(self._theme_page(path, login)), [])

    def test_marker_gone_after_revoke(self):
        self.assertEqual(len(self._markers(self._theme_page("/my"))), 1)
        self.employee_a.hpe_portal_enabled = False

        self.assertEqual(self._markers(self._theme_page("/my")), [])

    def test_other_pages_have_no_marker(self):
        for path, login, status in (
            ("/web/login", None, 200),
            ("/my/addresses", "hpe_emp_a", 200),
            ("/my/ess/no-such-page", "hpe_emp_a", 404),
        ):
            with self.subTest(path=path):
                page = self._theme_page(path, login, status)

                self.assertEqual(self._markers(page), [])

    def test_page_of_website_has_no_marker(self):
        """The theme of a website owns the colours of the pages it draws."""
        native = HrPortal._prepare_portal_layout_values

        def of_website(controller):
            return {**native(controller), "website": True}

        with patch.object(HrPortal, "_prepare_portal_layout_values", of_website):
            for path in ("/my/ess", "/my"):
                with self.subTest(path=path):
                    self.assertEqual(self._markers(self._theme_page(path)), [])

    def test_pdf_has_no_theme(self):
        document = self._pdf_html()

        self.assertNotIn("o_hpe_theme", document)
        self.assertNotIn("data-hpe-theme", document)

    def test_theme_adds_no_query(self):
        self._hpe_login("hpe_emp_a")

        def queries():
            # The first request fills the caches of the worker.
            self.url_open("/my/security")
            before = self.cr.sql_log_count
            self.assertEqual(self.url_open("/my/security").status_code, 200)
            return self.cr.sql_log_count - before

        with_theme = queries()
        self.env.ref("hr_portal_eg.portal_hpe_theme").active = False
        without_theme = queries()

        self.assertLessEqual(with_theme, without_theme)


@tagged("post_install", "-at_install")
class TestThemeChoice(HpeThemeMixin, HpeProfileHttpCommon):
    def _appearance(self, path="/my/ess", login="hpe_emp_a"):
        [block] = self._theme_page(path, login).xpath(
            "//header//div[@role='menu']"
            "/div[contains(concat(' ', @class, ' '), ' o_hpe_appearance ')]"
        )
        return block

    def _choices(self, block):
        [group] = block.xpath(".//div[@role='group']")
        return group.get("aria-label"), [
            (
                button.get("data-hpe-choice"),
                " ".join(button.text_content().split()),
                button.get("aria-checked"),
            )
            for button in group.xpath("./button[@type='button'][@role='menuitemradio']")
        ]

    def test_three_choices_auto_by_default(self):
        for path in ("/my/ess", "/my", "/my/security"):
            with self.subTest(path=path):
                block = self._appearance(path)

                self.assertEqual(
                    self._choices(block),
                    (
                        "Appearance",
                        [
                            ("light", "Light", "false"),
                            ("dark", "Dark", "false"),
                            ("auto", "Auto", "true"),
                        ],
                    ),
                )
                icons = block.xpath(".//button/i")
                self.assertEqual(
                    [icon.get("aria-hidden") for icon in icons], ["true"] * 3
                )

    def test_names_in_arabic(self):
        self._hpe_arabic_setup(["hr_portal_eg"], self.user_a)
        for path in ("/ar/my/ess", "/ar/my", "/ar/my/security"):
            with self.subTest(path=path):
                label, choices = self._choices(self._appearance(path))

                self.assertEqual(label, "المظهر")
                self.assertEqual(
                    [text for _value, text, _checked in choices],
                    ["فاتح", "داكن", "تلقائي"],
                )

    def test_hidden_without_javascript(self):
        self.assertIn("d-none", self._appearance().get("class").split())

    def test_no_choice_for_others(self):
        for login in ("hpe_customer", "hpe_officer"):
            with self.subTest(login=login):
                page = self._theme_page("/my", login)

                self.assertEqual(page.find_class("o_hpe_appearance"), [])
                self.assertEqual(page.xpath("//script[@id='hpe_theme_boot']"), [])

    def test_script_comes_before_the_content(self):
        page = self._theme_page("/my/ess")
        wrapper = page.get_element_by_id("wrapwrap")
        tags = [child.get("id") or child.tag for child in wrapper]

        self.assertLess(tags.index("hpe_theme_boot"), tags.index("top"))
        self.assertLess(tags.index("hpe_theme_boot"), tags.index("main"))
