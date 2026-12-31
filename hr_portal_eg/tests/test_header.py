import base64
import logging
import re
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from lxml import html
from PIL import Image

from odoo import Command
from odoo.exceptions import AccessError
from odoo.service.model import get_public_method
from odoo.tests import tagged

from .common import PORTAL_EMPLOYEE_GROUPS
from .common_access import HpeAccessCommon, HpeAccessHttpCommon
from .translation_helpers import HPE_ARABIC_LANG

_logger = logging.getLogger(__name__)

# What the header may add to a warm page of Odoo (SC-004).
HPE_HEADER_MAX_QUERIES = 3
HOSTILE = '<script>alert(1)</script>"><img src=x onerror=alert(1)>'
EMPTY_HEADER = {
    "has_brand": False,
    "has_menu": False,
    "name": "",
    "initials": "",
    "job_title": "",
}


class HpeHeaderMixin:
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_access_setup()
        cls.company_a.name = "Nile Heights Developments"
        cls.company_b.name = "Red Sea Trading"
        cls.user_no_access = cls._hpe_new_user("hpe_no_access", "base.group_portal")
        cls.employee_no_access = cls._hpe_new_employee(
            "HPE No Access", cls.user_no_access
        )
        cls.employee_no_access.hpe_portal_enabled = False


@tagged("post_install", "-at_install", "hpe_security")
class TestHeaderValues(HpeHeaderMixin, HpeAccessCommon):
    def _values(self, user, **context):
        # An empty cache, like a real request: nothing is readable by accident.
        self.env.invalidate_all()
        employees = self.env(user=user, context=context)["hr.employee"]
        return employees._hpe_account_header_values()

    def test_keys_and_plain_values(self):
        for user in (self.user_a, self.user_no_access, self.user_customer):
            with self.subTest(user=user.login):
                values = self._values(user)

                self.assertEqual(
                    {key: type(value) for key, value in values.items()},
                    {
                        "has_brand": bool,
                        "has_menu": bool,
                        "name": str,
                        "initials": str,
                        "job_title": str,
                    },
                )

    def test_employee_with_access(self):
        self.assertEqual(
            self._values(self.user_a),
            {
                "has_brand": True,
                "has_menu": True,
                "name": "HPE Employee A",
                "initials": "NH",
                "job_title": "",
            },
        )

    def test_employee_without_access(self):
        self.assertEqual(
            self._values(self.user_no_access),
            {
                "has_brand": True,
                "has_menu": False,
                "name": "HPE No Access",
                "initials": "NH",
                "job_title": "",
            },
        )

    def test_job_title_of_the_menu(self):
        job = self.env["hr.job"].create({"name": "HPE Tester"})
        self.employee_a.job_id = job
        self.employee_no_access.job_id = job

        self.assertEqual(self._values(self.user_a)["job_title"], "HPE Tester")
        # Only the menu of an employee with access shows it.
        self.assertEqual(self._values(self.user_no_access)["job_title"], "")

    def test_name_without_access_in_arabic(self):
        self.env["res.lang"]._activate_lang("ar_001")
        self.employee_no_access.hpe_name_ar = "عمر نبيل"

        self.assertEqual(
            self._values(self.user_no_access, lang="ar_001")["name"], "عمر نبيل"
        )
        self.assertEqual(
            self._values(self.user_no_access, lang="en_US")["name"], "HPE No Access"
        )

    def test_name_of_the_session_company_only(self):
        user = self.user_no_access
        user.company_ids = [Command.link(self.company_b.id)]

        own = self._values(user, allowed_company_ids=self.company_a.ids)
        other = self._values(user, allowed_company_ids=self.company_b.ids)

        self.assertEqual((own["name"], own["initials"]), ("HPE No Access", "NH"))
        self.assertEqual((other["name"], other["initials"]), ("", "RS"))

    def test_internal_employee(self):
        with_flag = self._hpe_new_user(
            "hpe_int_flag", "base.group_user,hr_portal_eg.group_hpe_employee"
        )
        self._hpe_new_employee("HPE Internal Flag", with_flag)
        employee = self._hpe_new_employee("HPE Internal", self.user_internal_plain)
        employee.hpe_portal_enabled = False

        for user, name in (
            (with_flag, "HPE Internal Flag"),
            (self.user_internal_plain, "HPE Internal"),
        ):
            with self.subTest(user=user.login):
                self.assertEqual(
                    self._values(user),
                    {
                        "has_brand": True,
                        "has_menu": False,
                        "name": name,
                        "initials": "NH",
                        "job_title": "",
                    },
                )

    def test_customer_and_public_user(self):
        self.employee_b.active = False
        group_only = self._hpe_new_user("hpe_group_only", PORTAL_EMPLOYEE_GROUPS)

        self.assertEqual(self._values(self.env.ref("base.public_user")), EMPTY_HEADER)
        # A customer, an archived employee, and the group without an employee.
        for user in (self.user_customer, self.user_b, group_only):
            with self.subTest(user=user.login):
                self.assertEqual(
                    self._values(user),
                    {
                        "has_brand": True,
                        "has_menu": False,
                        "name": "",
                        "initials": "NH",
                        "job_title": "",
                    },
                )

    def test_name_is_own_name_only(self):
        self.assertEqual(self._values(self.user_a)["name"], "HPE Employee A")
        self.assertEqual(self._values(self.user_b)["name"], "HPE Employee B")
        # The recordset the method is called on does not change the answer.
        foreign = self.employee_b.with_user(self.user_a)
        self.assertEqual(foreign._hpe_account_header_values()["name"], "HPE Employee A")

    def test_company_of_the_session(self):
        self.user_a.company_ids = [Command.link(self.company_b.id)]

        own = self._values(self.user_a, allowed_company_ids=self.company_a.ids)
        other = self._values(self.user_a, allowed_company_ids=self.company_b.ids)

        self.assertEqual((own["initials"], own["has_menu"]), ("NH", True))
        self.assertEqual(
            other,
            {
                "has_brand": True,
                "has_menu": False,
                "name": "",
                "initials": "RS",
                "job_title": "",
            },
        )

    def test_not_callable_by_rpc(self):
        for name in ("_hpe_account_header_values", "_hpe_user_is_employee"):
            with self.subTest(method=name), self.assertRaises(AccessError):
                get_public_method(self.env["hr.employee"], name)

    def test_query_count(self):
        cases = (
            # One more: the job title of the menu (spec 019).
            (self.user_a, 3),
            (self.user_no_access, 2),
            (self.user_customer, 2),
            (self.env.ref("base.public_user"), 0),
        )
        for user, limit in cases:
            with self.subTest(user=user.login):
                self._values(user)
                env = self.env(user=user)
                env.invalidate_all()
                # What every page has read before the header.
                self.assertTrue(env.user.name and env.company.name)
                with self.assertQueryCount(limit):
                    env["hr.employee"]._hpe_account_header_values()


class HpeHeaderPageMixin(HpeHeaderMixin):
    """Open a page and look at its header."""

    # The last page does not exist: its header must be the same.
    PAGES = ("/my", "/my/security", "/my/ess", "/my/ess/profile", "/my/ess/nothing")

    def _header(self, url):
        response = self.url_open(url, allow_redirects=False)
        self.assertEqual(response.status_code, 404 if "nothing" in url else 200, url)
        [header] = html.fromstring(response.text).xpath("//header[@id='top']")
        return header

    def _by_class(self, node, name):
        return node.xpath(
            ".//*[contains(concat(' ', normalize-space(@class), ' '), $name)]",
            name=f" {name} ",
        )

    def _set_logo(self, company):
        stream = BytesIO()
        Image.new("RGB", (64, 32), (113, 75, 103)).save(stream, "PNG")
        company.logo = base64.b64encode(stream.getvalue())
        self.assertFalse(company.uses_default_logo)


@tagged("post_install", "-at_install")
class TestHeaderBrand(HpeHeaderPageMixin, HpeAccessHttpCommon):
    def assertBrandWithInitials(self, header, initials, name):
        [brand] = self._by_class(header, "navbar-brand")
        self.assertFalse(brand.xpath(".//img"))
        [mark] = self._by_class(brand, "o_hpe_brand_mark")
        self.assertEqual(mark.text_content().strip(), initials)
        self.assertEqual(mark.get("aria-hidden"), "true")
        [shown] = self._by_class(brand, "o_hpe_brand_name")
        self.assertEqual((shown.tag, shown.text_content().strip()), ("bdi", name))

    def assertNativeBrand(self, header, company):
        [brand] = self._by_class(header, "navbar-brand")
        self.assertEqual(
            [image.get("src") for image in brand.xpath(".//img")],
            [f"/logo.png?company={company.id}"],
        )
        self.assertEqual(brand.xpath(".//img")[0].get("alt"), f"Logo of {company.name}")
        self.assertNotIn("o_hpe_brand", html.tostring(header).decode())
        self.assertEqual(brand.text_content().strip(), "")

    def test_company_with_logo(self):
        self._set_logo(self.company_a)
        self._hpe_login("hpe_emp_a")

        [brand] = self._by_class(self._header("/my/ess"), "navbar-brand")

        [image] = brand.xpath(".//img")
        self.assertEqual(image.get("src"), f"/logo.png?company={self.company_a.id}")
        self.assertIn("o_hpe_brand_logo", image.get("class"))
        # The name stands beside it: a screen reader must not read it twice.
        self.assertEqual(image.get("alt"), "")
        [name] = self._by_class(brand, "o_hpe_brand_name")
        self.assertEqual(name.text_content().strip(), "Nile Heights Developments")
        self.assertFalse(self._by_class(brand, "o_hpe_brand_mark"))

    def test_company_without_logo(self):
        self.assertTrue(self.company_a.uses_default_logo)
        self._hpe_login("hpe_emp_a")

        header = self._header("/my/ess")

        self.assertBrandWithInitials(header, "NH", "Nile Heights Developments")
        page = self.url_open("/my/ess").text
        self.assertNotIn("Your logo", page)
        self.assertNotIn("/logo.png", page)

    def test_brand_on_every_page(self):
        self._hpe_login("hpe_emp_a")

        for url in self.PAGES:
            with self.subTest(url=url):
                self.assertBrandWithInitials(
                    self._header(url), "NH", "Nile Heights Developments"
                )

    def test_photo_or_icon_on_every_page(self):
        # On phones the user name is hidden: this is what a finger finds. The photo
        # costs 5 queries, so it is on our own pages only.
        cases = {
            "hpe_emp_a": {
                "/my/ess": (1, 0),
                "/my/ess/profile": (1, 0),
                "/my": (0, 1),
                "/my/security": (0, 1),
                "/my/ess/nothing": (0, 1),
            },
            "hpe_no_access": {"/my": (0, 1)},
            "hpe_customer": {"/my": (0, 1)},
        }
        for login, pages in cases.items():
            self._hpe_login(login)
            for url, expected in pages.items():
                with self.subTest(login=login, url=url):
                    header = self._header(url)
                    photos = self._by_class(header, "rounded-circle")
                    icons = self._by_class(header, "o_hpe_user_icon")
                    self.assertEqual((len(photos), len(icons)), expected)

    def test_brand_for_employee_without_access(self):
        self._hpe_login("hpe_no_access")

        for url in ("/my", "/my/security"):
            with self.subTest(url=url):
                self.assertBrandWithInitials(
                    self._header(url), "NH", "Nile Heights Developments"
                )

    def test_brand_for_internal_employee(self):
        employee = self._hpe_new_employee("HPE Internal", self.user_internal_plain)
        employee.hpe_portal_enabled = False
        self._hpe_login("hpe_plain")

        self.assertBrandWithInitials(
            self._header("/my"), "NH", "Nile Heights Developments"
        )

    def test_brand_for_customer(self):
        # A customer, and an internal user who is not an employee.
        for login in ("hpe_customer", "hpe_officer"):
            self._hpe_login(login)
            for url in ("/my", "/my/security"):
                with self.subTest(login=login, url=url):
                    self.assertBrandWithInitials(
                        self._header(url), "NH", "Nile Heights Developments"
                    )
                    self.assertNotIn("Your logo", self.url_open(url).text)

    def test_customer_of_two_companies(self):
        self.user_customer.company_ids = [Command.link(self.company_b.id)]
        self._hpe_login("hpe_customer")

        self.assertBrandWithInitials(
            self._header("/my"), "NH", "Nile Heights Developments"
        )

        self.user_customer.company_id = self.company_b
        self._hpe_login("hpe_customer")
        self.assertBrandWithInitials(self._header("/my"), "RS", "Red Sea Trading")

    def test_visitor_keeps_the_native_header(self):
        self.authenticate(None, None)

        self.assertNativeBrand(self._header("/my/ess/nothing"), self.env.company)

    def test_company_name_escaped(self):
        self.company_a.name = HOSTILE
        self._hpe_login("hpe_emp_a")

        header = self._header("/my/ess")

        [name] = self._by_class(header, "o_hpe_brand_name")
        self.assertEqual(name.text_content().strip(), HOSTILE)
        self.assertFalse(name.xpath("./*"))
        self.assertNotIn(HOSTILE, self.url_open("/my/ess").text)


@tagged("post_install", "-at_install")
class TestHeaderMenu(HpeHeaderPageMixin, HpeAccessHttpCommon):
    MENU = [
        ("My Profile", "/my/ess/profile"),
        ("Password", "/my/security"),
        ("Log out", "/web/session/logout?redirect=/"),
    ]
    PORTAL_MENU = [
        ("My Account", "/my/home"),
        ("Addresses", "/my/addresses"),
        ("Connection & Security", "/my/security"),
        ("Logout", "/web/session/logout?redirect=/"),
    ]

    def _items(self, header):
        """Return (text, address) of every item of the one menu under the user name."""
        [menu] = header.xpath(".//div[@role='menu']")
        return [
            (" ".join(item.text_content().split()), item.get("href"))
            for item in menu.xpath(".//a[@role='menuitem']")
        ]

    def assertNativeMenu(self, header, name, backend=False):
        items = self._items(header)
        self.assertIn(("Logout", "/web/session/logout?redirect=/"), items)
        self.assertEqual(("Apps", "/odoo") in items, backend)
        # Internal users keep both cards of /my instead.
        self.assertEqual(("Addresses", "/my/addresses") in items, not backend)
        security = ("Connection & Security", "/my/security")
        self.assertEqual(security in items, not backend)
        self.assertNotIn("/my/ess/profile", [address for _text, address in items])
        [toggle] = header.xpath(".//a[@data-bs-toggle='dropdown']")
        # Odoo cuts a long user name. Portal users have no name on the button.
        shown = f"{name[:23]}..." if len(name) > 25 else name
        self.assertEqual(toggle.text_content().strip(), shown if backend else "")

    def test_three_items_in_order(self):
        self._hpe_login("hpe_emp_a")

        for url in self.PAGES:
            with self.subTest(url=url):
                header = self._header(url)

                self.assertEqual(self._items(header), self.MENU)
                [identity] = self._by_class(header, "o_hpe_menu_identity")
                self.assertEqual(identity.text_content().strip(), "HPE Employee A")

    def test_every_link_opens(self):
        self._hpe_login("hpe_emp_a")

        for _text, url in self._items(self._header("/my/ess"))[:2]:
            with self.subTest(url=url):
                self.assertEqual(self._items(self._header(url)), self.MENU)

        self.url_open(self.MENU[2][1])
        response = self.url_open("/my/ess", allow_redirects=False)
        self.assertTrue(response.is_redirect)
        self.assertIn("/web/login", response.headers["Location"])

    def test_native_menu_without_access(self):
        self._hpe_login("hpe_no_access")

        self.assertNativeMenu(self._header("/my"), "HPE No Access")

    def test_native_menu_for_customer(self):
        self._hpe_login("hpe_customer")

        self.assertNativeMenu(self._header("/my"), self.user_customer.name)

    def assertAccountLinks(self, header):
        """Odoo's menu of a portal user: its own entries, and our two before the end."""
        self.assertEqual(self._items(header), self.PORTAL_MENU)

    def test_account_links_without_access(self):
        self._hpe_login("hpe_no_access")

        for url in ("/my", "/my/security", "/my/ess/nothing"):
            with self.subTest(url=url):
                self.assertAccountLinks(self._header(url))
        for text, url in self.PORTAL_MENU[:3]:
            with self.subTest(text=text):
                self.assertAccountLinks(self._header(url))

    def test_account_links_for_customer(self):
        self._hpe_login("hpe_customer")

        self.assertAccountLinks(self._header("/my"))

    def test_entry_of_another_addon_stays(self):
        self.env["ir.ui.view"].create(
            {
                "name": "hpe_test_other_entry",
                "type": "qweb",
                "mode": "extension",
                "inherit_id": self.env.ref("portal.user_dropdown").id,
                "arch": """<xpath expr="//*[@id='o_logout_divider']" position="before">
                    <a href="/my/hpe-other" role="menuitem">Other Entry</a>
                </xpath>""",
            }
        )
        for login, shown in (
            ("hpe_customer", True),
            ("hpe_no_access", True),
            ("hpe_emp_a", False),
        ):
            with self.subTest(login=login):
                self._hpe_login(login)
                items = self._items(self._header("/my"))
                self.assertEqual(("Other Entry", "/my/hpe-other") in items, shown)

    def test_native_menu_for_internal_user(self):
        user = self._hpe_new_user(
            "hpe_int_flag", "base.group_user,hr_portal_eg.group_hpe_employee"
        )
        self._hpe_new_employee("HPE Internal Flag", user)

        # The officer is not an employee: the name of the login.
        names = {
            "hpe_int_flag": "HPE Internal Flag",
            "hpe_officer": self.user_officer.name,
        }
        for login, name in names.items():
            with self.subTest(login=login):
                self._hpe_login(login)

                self.assertNativeMenu(self._header("/my"), name, backend=True)

    def test_menu_gone_after_revoke(self):
        self._hpe_login("hpe_emp_a")
        self.assertEqual(self._items(self._header("/my")), self.MENU)

        self.employee_a.with_user(self.user_officer)._hpe_revoke_portal_access()

        self.assertNativeMenu(self._header("/my"), "HPE Employee A")

    def test_name_escaped(self):
        self.employee_a.name = HOSTILE
        self._hpe_login("hpe_emp_a")

        [identity] = self._by_class(self._header("/my"), "o_hpe_menu_identity")

        self.assertEqual(identity.text_content().strip(), HOSTILE)
        self.assertFalse(identity.xpath(".//script | .//bdi/*"))
        self.assertNotIn(HOSTILE, self.url_open("/my").text)


@tagged("post_install", "-at_install")
class TestAccountBlock(HpeHeaderPageMixin, HpeAccessHttpCommon):
    """The block of the user on /my: a side column, and a menu on the phone."""

    EDIT = "Edit information"
    ARABIC_NAME = "عمر نبيل"

    def _blocks(self, url="/my"):
        """Return the page and the two copies of the block."""
        page = html.fromstring(self.url_open(url).text)
        blocks = [
            node.getparent()
            for node in page.xpath("//div[contains(@class, 'o_portal_my_details')]")
        ]
        self.assertEqual(len(blocks), 2)
        return page, blocks

    def _names(self, url="/my"):
        return [
            block.xpath(".//h5")[0].text_content().strip()
            for block in self._blocks(url)[1]
        ]

    def test_no_edit_link_for_portal_users(self):
        for login in ("hpe_emp_a", "hpe_no_access", "hpe_customer"):
            with self.subTest(login=login):
                self._hpe_login(login)

                page, blocks = self._blocks()

                self.assertFalse(page.xpath("//a[contains(@href, '/my/account')]"))
                for block in blocks:
                    self.assertNotIn(self.EDIT, block.text_content())

    def test_edit_link_for_internal_user(self):
        self._hpe_new_user("hpe_block_internal", "base.group_user")
        self._hpe_login("hpe_block_internal")

        for block in self._blocks()[1]:
            [link] = block.xpath(".//a[@href='/my/account']")
            self.assertEqual(link.text_content().strip(), self.EDIT)

    def test_block_shows_the_arabic_name(self):
        self.env["res.lang"]._activate_lang(HPE_ARABIC_LANG)
        self.employee_no_access.hpe_name_ar = self.ARABIC_NAME
        self._hpe_login("hpe_no_access")

        self.assertEqual(self._names(), ["HPE No Access"] * 2)
        # The same name as in the header; the login name of a customer stays.
        self.assertEqual(self._names("/ar/my"), [self.ARABIC_NAME] * 2)
        self._hpe_login("hpe_customer")
        self.assertEqual(self._names("/ar/my"), [self.user_customer.name] * 2)

    def test_hostile_name_in_the_block(self):
        self.employee_no_access.name = HOSTILE
        self._hpe_login("hpe_no_access")

        _page, blocks = self._blocks()

        for block in blocks:
            [name] = block.xpath(".//h5")
            self.assertEqual(name.text_content().strip(), HOSTILE)
            self.assertFalse(name.xpath("./*"))
        self.assertNotIn(HOSTILE, self.url_open("/my").text)

    def test_customer_still_edits_an_address(self):
        self._hpe_login("hpe_customer")
        self.assertIn(
            "/my/addresses",
            [item.get("href") for item in self._header("/my").xpath(".//a")],
        )
        self._header("/my/addresses")

        response = self._hpe_post(
            "/my/address/submit",
            data={
                "partner_id": str(self.user_customer.partner_id.id),
                "name": self.user_customer.name,
                "email": "hpe.customer@example.test",
                "phone": "+20 100 000 9998",
                "street": "HPE New Street",
                "city": "HPE City",
                "zip": "11511",
                "country_id": str(self.env.ref("base.eg").id),
                "address_type": "billing",
            },
        )

        self.assertIn("redirectUrl", response.json())
        self.assertEqual(self.user_customer.partner_id.street, "HPE New Street")


@tagged("post_install", "-at_install")
class TestHeaderDesign(HpeAccessCommon):
    # Every page with our brand, and every page of ours.
    SCOPE = "body:has(.o_hpe_page, .o_hpe_brand_name)"
    BRAND = f"{SCOPE} header .navbar .navbar-brand"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        path = Path(__file__).parents[1] / "static/src/scss/hpe_portal.scss"
        source = re.sub(r"//[^\n]*", "", path.read_text())
        cls.phone = re.search(
            r"@media \(max-width: 767\.98px\) \{(.*?)\n\}", source, re.S
        ).group(1)
        cls.rules = re.findall(r"([^{}]+)\{([^{}]*)\}", source)

    def _declarations(self, selector, rules=None):
        """All declarations of the rules that name this selector as a whole."""
        return "".join(
            body
            for selectors, body in rules or self.rules
            if selector
            in [
                " ".join(part.split()) for part in re.split(r",(?![^()]*\))", selectors)
            ]
        )

    def assertDeclares(self, selector, *declarations, rules=None):
        body = self._declarations(selector, rules)
        for declaration in declarations:
            with self.subTest(selector=selector, declaration=declaration):
                self.assertIn(f"{declaration};", body)

    def test_brand_styles_exist(self):
        self.assertDeclares(
            ".o_hpe_brand_mark", "inline-size: 2rem", "block-size: 2rem", "flex: none"
        )
        self.assertDeclares(".o_hpe_brand_logo", "flex: none", "object-fit: contain")
        self.assertDeclares(
            ".o_hpe_user_icon", "inline-size: 2rem", "block-size: 2rem", "flex: none"
        )
        self.assertDeclares(
            f"{self.SCOPE} header .navbar",
            "border-block-end: 1px solid var(--border-color-translucent)",
        )
        self.assertDeclares(
            f"{self.SCOPE} header .navbar .nav-link", "min-block-size: 2.75rem"
        )
        # Our menu and Odoo's.
        self.assertDeclares(
            f"{self.SCOPE} header .js_usermenu .dropdown-item",
            "min-block-size: 2.75rem",
        )

    def test_grey_page_and_width_stay_ours(self):
        for selector in ("body:has(.o_hpe_page)", "body:has(.o_hpe_page) #wrapwrap"):
            self.assertDeclares(selector, "background-color: var(--tertiary-bg)")
        self.assertDeclares(
            "body:has(.o_hpe_page) header .navbar > .container",
            "max-inline-size: 57.5rem",
        )
        for selector, body in self.rules:
            if "brand_name" in selector and "header" not in selector:
                self.assertNotIn("background-color", body)

    def test_long_name_is_cut(self):
        cut = ("overflow: hidden", "text-overflow: ellipsis", "white-space: nowrap")
        self.assertDeclares(".o_hpe_brand_name", "min-inline-size: 0", *cut)
        # Odoo gives the brand "flex: 0 0 auto": it would push the menu off the page.
        self.assertDeclares(self.BRAND, "flex: 0 1 auto", "min-inline-size: 0")
        self.assertDeclares(f"{self.SCOPE} header .navbar .nav-link span", *cut)
        # Phones: hidden for the eye, still there for a screen reader.
        phone = re.findall(r"([^{}]+)\{([^{}]*)\}", self.phone)
        self.assertDeclares(
            f"{self.SCOPE} header .navbar .nav-link span",
            "clip-path: inset(50%)",
            "position: absolute",
            rules=phone,
        )
        self.assertNotIn(
            "display: none",
            self._declarations(f"{self.SCOPE} header .navbar .nav-link span"),
        )

    def test_variables_defined_for_the_header(self):
        defined = set(re.findall(r"(--o-hpe-[\w-]+):", self._declarations(self.SCOPE)))
        used = {
            name
            for selector, body in self.rules
            if "brand" in selector or "header" in selector or "user_" in selector
            for name in re.findall(r"var\((--o-hpe-[\w-]+)\)", body)
        }
        self.assertTrue(used)
        self.assertLessEqual(used, defined)


@tagged("post_install", "-at_install", "hpe_security")
class TestHeaderSecurity(HpeHeaderPageMixin, HpeAccessHttpCommon):
    OLD = "hpe_emp_a"
    NEW = "HPE-New-Password-018"

    def _logs_in(self, password, login="hpe_emp_a"):
        """Tell whether the real login form accepts the password."""
        self.authenticate(None, None)
        form = html.fromstring(self.url_open("/web/login").text)
        response = self.url_open(
            "/web/login",
            data={
                "csrf_token": form.xpath("//input[@name='csrf_token']/@value")[0],
                "login": login,
                "password": password,
            },
            allow_redirects=False,
        )
        return response.is_redirect

    def _change_password(self, old, new):
        return self._hpe_post(
            "/my/security", data={"old": old, "new1": new, "new2": new}
        )

    def test_password_page_works(self):
        self._hpe_login("hpe_emp_a")
        page = html.fromstring(self.url_open("/my/security").text)
        for name in ("old", "new1", "new2"):
            self.assertEqual(len(page.xpath(f"//input[@name='{name}']")), 1)

        refused = self._change_password("not-the-password", self.NEW)
        self.assertEqual(refused.status_code, 200)
        self.assertIn("The old password you provided is incorrect", refused.text)
        self.assertFalse(self._logs_in(self.NEW))
        self.assertTrue(self._logs_in(self.OLD))

        self._hpe_login("hpe_emp_a")
        changed = self._change_password(self.OLD, self.NEW)
        self.assertEqual(changed.status_code, 200)
        # The header of the answer is still ours, and the session stays open.
        self.assertIn("o_hpe_user_menu", changed.text)
        self.assertEqual(self.url_open("/my/ess").status_code, 200)
        self.assertFalse(self._logs_in(self.OLD))
        self.assertTrue(self._logs_in(self.NEW))

    def test_account_page_still_guarded(self):
        cases = {
            "hpe_emp_a": "/my/ess/profile?hpe_notice=contact_managed",
            "hpe_no_access": "/my?hpe_notice=contact_managed",
        }
        for login, target in cases.items():
            with self.subTest(login=login):
                self._hpe_login(login)
                response = self.url_open("/my/account", allow_redirects=False)

                self.assertEqual(response.status_code, 303)
                self.assertEqual(response.headers["Location"], target)

    def test_own_address_still_refused(self):
        partner = self.employee_a.work_contact_id
        before = partner.read(["name", "email", "phone", "street", "city"])
        self._hpe_login("hpe_emp_a")

        response = self._hpe_post(
            "/my/address/submit",
            data={
                "partner_id": str(partner.id),
                "name": "HPE Changed Name",
                "email": "hpe.changed@example.test",
                "phone": "+20 100 000 9999",
                "street": "HPE Changed Street",
                "city": "HPE Changed City",
                "zip": "11511",
                "country_id": str(self.env.ref("base.eg").id),
                "address_type": "billing",
            },
        )

        self.assertEqual(response.status_code, 200)
        [message] = response.json()["messages"]
        self.assertIn("managed by HR", message)
        partner.invalidate_recordset()
        self.assertEqual(
            partner.read(["name", "email", "phone", "street", "city"]), before
        )

    def test_addresses_page_still_opens(self):
        self._hpe_login("hpe_emp_a")

        # Only the card is gone: the page itself has no new rule (FR-011).
        self._header("/my/addresses")

    def test_no_foreign_name_in_header(self):
        people = {
            "hpe_emp_a": ("HPE Employee A", "Nile Heights Developments"),
            "hpe_emp_b": ("HPE Employee B", "Nile Heights Developments"),
            "hpe_emp_c": ("HPE Employee C", "Red Sea Trading"),
        }
        texts = {text for pair in people.values() for text in pair}
        for login, own in people.items():
            self._hpe_login(login)
            for url in (*self.PAGES, f"/my?employee_id={self.employee_b.id}"):
                with self.subTest(login=login, url=url):
                    header = self._header(url).text_content()

                    self.assertEqual({text for text in texts if text in header}, {*own})

    def _post_address(self, partner=None, **values):
        """Send the native address form; a new address without a partner."""
        data = {
            "name": "HPE Changed Name",
            "email": "hpe.changed@example.test",
            "phone": "+20 100 000 9999",
            "street": "HPE Changed Street",
            "city": "HPE Changed City",
            "zip": "11511",
            "country_id": str(self.env.ref("base.eg").id),
            "address_type": "delivery",
            **values,
        }
        if partner:
            data["partner_id"] = str(partner.id)
        return self._hpe_post("/my/address/submit", data=data)

    def test_edit_information_without_access(self):
        self._hpe_login("hpe_no_access")

        page = html.fromstring(self.url_open("/my/account").text)

        [notice] = self._by_class(page, "o_hpe_notice")
        self.assertIn("managed by HR", notice.text_content())
        self.assertFalse(page.xpath("//form[contains(@class, 'address')]"))

    def test_addresses_without_access(self):
        own = self.employee_no_access.work_contact_id
        self.assertEqual(own, self.user_no_access.partner_id)
        colleague = self.employee_b.work_contact_id
        fields = ["name", "email", "phone", "street", "city"]
        before = (own | colleague).read(fields)
        self._hpe_login("hpe_no_access")
        self._header("/my/addresses")

        for partner in (own, colleague):
            with self.subTest(partner=partner.name):
                [message] = self._post_address(partner).json()["messages"]
                self.assertIn("managed by HR", message)

        # An extra address of the own contact is not contact data of HR (G-L1-023).
        self.assertIn("redirectUrl", self._post_address(name="HPE Extra").json())
        extra = self.env["res.partner"].search([("name", "=", "HPE Extra")])
        self.assertEqual((extra.parent_id, extra.type), (own, "delivery"))
        (own | colleague).invalidate_recordset()
        self.assertEqual((own | colleague).read(fields), before)

    def test_password_page_without_access(self):
        for login in ("hpe_no_access", "hpe_customer"):
            with self.subTest(login=login):
                self._hpe_login(login)
                [link] = [
                    url
                    for text, url in self._menu("/my")
                    if text == "Connection & Security"
                ]
                refused = self._hpe_post(
                    link, data={"old": "wrong", "new1": self.NEW, "new2": self.NEW}
                )
                self.assertIn(
                    "The old password you provided is incorrect", refused.text
                )
                changed = self._hpe_post(
                    link, data={"old": login, "new1": self.NEW, "new2": self.NEW}
                )
                self.assertEqual(changed.status_code, 200)
                self.assertFalse(self._logs_in(login, login))
                self.assertTrue(self._logs_in(self.NEW, login))

    def _menu(self, url):
        return [
            (" ".join(item.text_content().split()), item.get("href"))
            for item in self._header(url).xpath(".//a[@role='menuitem']")
        ]

    def test_no_access_message_only_for_employees(self):
        for login, shown in (("hpe_no_access", True), ("hpe_customer", False)):
            with self.subTest(login=login):
                self.authenticate(None, None)
                self.assertTrue(self._logs_in(login, login))
                page = self.url_open("/odoo")
                self.assertTrue(page.url.split("?")[0].endswith("/my"))
                self.assertEqual("does not have access to" in page.text, shown)

    def test_header_adds_few_queries(self):
        for login in ("hpe_emp_a", "hpe_no_access", "hpe_customer"):
            with self.subTest(login=login):
                self._check_header_queries(login)

    def _check_header_queries(self, login):
        model = type(self.env["hr.employee"])
        self._hpe_login(login)

        def queries():
            # The first request fills the caches of the worker.
            self._header("/my/security")
            before = self.cr.sql_log_count
            self._header("/my/security")
            return self.cr.sql_log_count - before

        with_header = queries()
        with patch.object(
            model, "_hpe_account_header_values", return_value=dict(EMPTY_HEADER)
        ):
            native = queries()

        _logger.info(
            "queries of /my/security for %s: %s, native %s", login, with_header, native
        )
        self.assertGreater(with_header, native)
        self.assertLessEqual(with_header - native, HPE_HEADER_MAX_QUERIES)
