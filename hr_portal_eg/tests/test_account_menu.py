"""The one button of the account, its menu and the footer (spec 019, design A)."""

import re
from pathlib import Path
from unittest.mock import patch

from lxml import html

from odoo.tests import tagged

from ..controllers.portal import HrPortal
from .common_access import HpeAccessHttpCommon
from .test_header import HOSTILE, HpeHeaderPageMixin
from .translation_helpers import HpeArabicMixin

PORTAL_LOGINS = ("hpe_emp_a", "hpe_no_access", "hpe_customer")
LOGOUT = "/web/session/logout?redirect=/"


def _classes(node):
    return (node.get("class") or "").split()


def _text(node):
    return " ".join(node.text_content().split())


class HpeAccountMixin(HpeHeaderPageMixin, HpeArabicMixin):
    def _page(self, path, login="hpe_emp_a", status=200):
        if login:
            self._hpe_login(login)
        else:
            self.authenticate(None, None)
        response = self.url_open(path)
        self.assertEqual(response.status_code, status, path)
        return html.fromstring(response.text)

    def _toggle(self, page):
        [toggle] = page.xpath("//header[@id='top']//a[@data-bs-toggle='dropdown']")
        return toggle

    def _menu(self, page):
        [menu] = page.xpath("//header[@id='top']//div[@role='menu']")
        return menu

    def _as_website(self):
        native = HrPortal._prepare_portal_layout_values

        def of_website(controller):
            return {**native(controller), "website": True}

        return patch.object(HrPortal, "_prepare_portal_layout_values", of_website)


@tagged("post_install", "-at_install")
class TestAccountButton(HpeAccountMixin, HpeAccessHttpCommon):
    def assertAccountButton(self, page, name="My account"):
        toggle = self._toggle(page)
        self.assertIn("o_hpe_account", _classes(toggle))
        self.assertNotIn("dropdown-toggle", _classes(toggle))
        self.assertEqual(toggle.get("aria-label"), name)
        self.assertEqual(toggle.get("title"), name)
        self.assertEqual(toggle.get("aria-expanded"), "false")
        self.assertEqual(toggle.get("data-bs-auto-close"), "outside")
        self.assertEqual(_text(toggle), "")
        # The button is all that is left beside the company.
        self.assertEqual(len(page.xpath("//header//ul[@id='top_menu']/li")), 1)

    def test_one_button_for_every_portal_user(self):
        for login in PORTAL_LOGINS:
            for path in ("/my", "/my/security"):
                with self.subTest(login=login, path=path):
                    self.assertAccountButton(self._page(path, login))
        self.assertAccountButton(self._page("/my/ess"))

    def test_name_in_arabic(self):
        self._hpe_arabic_setup(["hr_portal_eg"], self.user_a)

        self.assertAccountButton(self._page("/ar/my/ess"), "حسابي")

    def test_internal_user_keeps_the_native_button(self):
        toggle = self._toggle(self._page("/my", "hpe_officer"))

        self.assertNotIn("o_hpe_account", _classes(toggle))
        self.assertIn("dropdown-toggle", _classes(toggle))
        self.assertIsNone(toggle.get("aria-label"))
        # Odoo cuts a long user name.
        self.assertEqual(_text(toggle), f"{self.user_officer.name[:23]}...")

    def test_page_of_website_is_not_changed(self):
        with self._as_website():
            toggle = self._toggle(self._page("/my"))

        self.assertNotIn("o_hpe_account", _classes(toggle))
        self.assertEqual(_text(toggle), "HPE Employee A")

    def test_size(self):
        path = Path(__file__).parents[1] / "static/src/scss/hpe_portal.scss"
        source = path.read_text()
        [button] = re.findall(r"\.nav-link\.o_hpe_account \{([^}]*)\}", source)
        self.assertIn("inline-size: 2.75rem;", button)
        self.assertIn("block-size: 2.75rem;", button)
        [row] = re.findall(r"\n\.o_hpe_menu \.dropdown-item \{([^}]*)\}", source)
        self.assertIn("min-block-size: 2.75rem;", row)
        # The list of the header never wraps under the name of the company.
        [row] = re.findall(r"header \.navbar #top_menu \{([^}]*)\}", source)
        self.assertIn("flex-wrap: nowrap;", row)


@tagged("post_install", "-at_install")
class TestAccountMenu(HpeAccountMixin, HpeAccessHttpCommon):
    def _kinds(self, menu):
        """What the menu holds, from top to bottom."""
        kinds = []
        for child in menu:
            if child.tag == "a":
                kinds.append(_text(child))
                continue
            for name, kind in (
                ("dropdown-divider", "---"),
                ("o_hpe_menu_identity", "identity"),
                ("o_hpe_language", "language"),
                ("o_hpe_appearance", "appearance"),
            ):
                if name in _classes(child):
                    kinds.append(kind)
        return kinds

    def test_menu_of_the_employee(self):
        self.env["res.lang"]._activate_lang("ar_001")

        menu = self._menu(self._page("/my/ess"))

        self.assertEqual(
            self._kinds(menu),
            [
                "identity",
                "My Profile",
                "Password",
                "---",
                "language",
                "appearance",
                "---",
                "Log out",
            ],
        )

    def test_one_language_and_a_light_page(self):
        cases = {
            "/my/ess": ["---", "appearance", "---"],
            "/my/ess/nothing": ["---"],
        }
        for path, middle in cases.items():
            with self.subTest(path=path):
                status = 404 if "nothing" in path else 200
                menu = self._menu(self._page(path, status=status))

                self.assertEqual(
                    self._kinds(menu),
                    ["identity", "My Profile", "Password", *middle, "Log out"],
                )

    def test_rows_are_plain(self):
        rows = self._menu(self._page("/my/ess")).xpath("./a[@role='menuitem']")

        self.assertEqual(
            [row.get("href") for row in rows],
            ["/my/ess/profile", "/my/security", LOGOUT],
        )
        for row in rows:
            with self.subTest(row=_text(row)):
                self.assertEqual(_classes(row), ["dropdown-item"])
                [icon] = row.xpath("./i")
                self.assertEqual(icon.get("aria-hidden"), "true")

    def test_name_and_job_title(self):
        job = self.env["hr.job"].create({"name": "HPE Tester"})
        self.employee_a.job_id = job

        [identity] = self._menu(self._page("/my")).find_class("o_hpe_menu_identity")

        self.assertEqual(
            [_text(part) for part in identity.xpath("./bdi")],
            ["HPE Employee A", "HPE Tester"],
        )
        self.assertEqual(identity.xpath(".//a | .//button"), [])

    def test_no_job_title_no_second_line(self):
        [identity] = self._menu(self._page("/my")).find_class("o_hpe_menu_identity")

        self.assertEqual(
            [_text(part) for part in identity.xpath("./bdi")], ["HPE Employee A"]
        )

    def test_name_and_job_title_escaped(self):
        self.employee_a.name = HOSTILE
        self.employee_a.job_id = self.env["hr.job"].create({"name": HOSTILE + "2"})

        [identity] = self._menu(self._page("/my")).find_class("o_hpe_menu_identity")

        self.assertEqual(
            [_text(part) for part in identity.xpath("./bdi")], [HOSTILE, HOSTILE + "2"]
        )
        self.assertEqual(identity.xpath(".//script | .//bdi/*"), [])

    def test_menu_of_others(self):
        for login in ("hpe_no_access", "hpe_customer"):
            with self.subTest(login=login):
                menu = self._menu(self._page("/my", login))

                self.assertEqual(menu.find_class("o_hpe_menu_identity"), [])
                self.assertEqual(menu.find_class("o_hpe_appearance"), [])
                self.assertEqual(
                    self._kinds(menu),
                    [
                        "My Account",
                        "Addresses",
                        "Connection & Security",
                        "---",
                        "Logout",
                    ],
                )

    def test_page_of_website_keeps_the_menu(self):
        with self._as_website():
            menu = self._menu(self._page("/my"))

        self.assertEqual(self._kinds(menu), ["My Profile", "Password", "Log out"])


@tagged("post_install", "-at_install")
class TestAccountLanguage(HpeAccountMixin, HpeAccessHttpCommon):
    def setUp(self):
        super().setUp()
        self.env["res.lang"]._activate_lang("ar_001")

    def _languages(self, page):
        [block] = self._menu(page).find_class("o_hpe_language")
        [group] = block.xpath(".//div[@role='group']")
        return group, group.xpath("./a[@role='menuitemradio']")

    def _names(self):
        languages = self.env["res.lang"]._get_frontend().values()
        return [language.name.split("/").pop().strip() for language in languages]

    def test_the_languages_of_odoo(self):
        for login, path in (("hpe_emp_a", "/my/ess"), ("hpe_customer", "/my")):
            with self.subTest(login=login):
                group, items = self._languages(self._page(path, login))

                self.assertEqual(group.get("aria-label"), "Language")
                self.assertIn("o_hpe_segments", _classes(group))
                self.assertEqual([_text(item) for item in items], self._names())
                self.assertEqual(
                    sorted(item.get("aria-checked") for item in items),
                    ["false", "true"],
                )
                for item in items:
                    self.assertIn("js_change_lang", _classes(item))
                    [icon] = item.xpath("./i")
                    self.assertEqual(icon.get("aria-hidden"), "true")

    def test_same_page_in_the_other_language(self):
        self._hpe_arabic_setup(["hr_portal_eg"], self.user_a)
        self.user_a.lang = "en_US"
        _group, items = self._languages(self._page("/my/security?hpe=1"))
        [arabic] = [item for item in items if item.get("aria-checked") == "false"]
        self.assertTrue(arabic.get("href").endswith("/ar/my/security?hpe=1"))

        response = self.url_open(arabic.get("href"))
        page = html.fromstring(response.text)

        self.assertTrue(response.url.endswith("/ar/my/security?hpe=1"))
        self.assertEqual(page.get("dir"), "rtl")
        group, items = self._languages(page)
        self.assertEqual(group.get("aria-label"), "اللغة")
        [english] = [item for item in items if item.get("aria-checked") == "false"]
        response = self.url_open(english.get("href"))
        self.assertTrue(response.url.endswith("/my/security?hpe=1"))
        self.assertEqual(html.fromstring(response.text).get("dir"), "ltr")

    def test_more_than_three_languages_are_a_list(self):
        for code in ("fr_FR", "de_DE"):
            self.env["res.lang"]._activate_lang(code)

        group, items = self._languages(self._page("/my"))

        self.assertEqual(len(items), 4)
        self.assertIn("o_hpe_option_list", _classes(group))
        self.assertNotIn("o_hpe_segments", _classes(group))

    def test_one_language_is_hidden(self):
        self.env["res.lang"].search([("code", "=", "ar_001")]).active = False

        for login in ("hpe_emp_a", "hpe_customer"):
            with self.subTest(login=login):
                menu = self._menu(self._page("/my", login))

                self.assertEqual(menu.find_class("o_hpe_language"), [])


@tagged("post_install", "-at_install")
class TestAccountFooter(HpeAccountMixin, HpeAccessHttpCommon):
    def setUp(self):
        super().setUp()
        self.env["res.lang"]._activate_lang("ar_001")

    def _footer(self, page):
        [footer] = page.xpath("//footer[@id='bottom']")
        return footer

    def assertOneLine(self, footer, company="Nile Heights Developments"):
        [copyright_block] = footer.find_class("o_footer_copyright")
        self.assertIn("o_hpe_footer", _classes(copyright_block))
        self.assertEqual(_text(copyright_block), f"© {company} · Powered by")
        [link] = copyright_block.xpath(".//a")
        self.assertIn("odoo.com", link.get("href"))
        self.assertEqual(link.xpath("./img/@alt"), ["Odoo"])
        self.assertEqual(footer.find_class("js_language_selector"), [])

    def assertNativeFooter(self, footer):
        self.assertEqual(footer.find_class("o_hpe_footer"), [])
        self.assertEqual(len(footer.find_class("o_footer_copyright_name")), 1)
        self.assertEqual(len(footer.find_class("js_language_selector")), 1)

    def test_one_line_for_every_portal_user(self):
        for login in PORTAL_LOGINS:
            for path in ("/my", "/my/security"):
                with self.subTest(login=login, path=path):
                    self.assertOneLine(self._footer(self._page(path, login)))
        self.assertOneLine(self._footer(self._page("/my/ess")))

    def test_visitor_keeps_the_language(self):
        page = self._page("/hpe-no-such-page", login=None, status=404)

        self.assertNativeFooter(self._footer(page))
        login_page = self._page("/web/login", login=None)
        self.assertEqual(login_page.find_class("o_hpe_footer"), [])

    def test_internal_user_keeps_the_footer(self):
        self.assertNativeFooter(self._footer(self._page("/my", "hpe_officer")))

    def test_page_of_website_keeps_the_footer(self):
        with self._as_website():
            self.assertNativeFooter(self._footer(self._page("/my")))
