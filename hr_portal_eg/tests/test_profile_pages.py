import unittest

from lxml import html

from odoo.tests import tagged

from .common_profile import HpeProfileHttpCommon


@tagged("post_install", "-at_install")
class TestProfilePages(HpeProfileHttpCommon):
    def test_profile_200(self):
        response = self._hpe_get_page("/my/ess/profile")
        self.assertEqual(response.status_code, 200)

    def test_shows_own_values(self):
        response = self._hpe_get_page("/my/ess/profile")
        for text in (
            self.employee_a.name,
            "HPE Sales Rep",
            "emp.a@example.test",
            "+20 100 000 0001",
        ):
            self.assertIn(text, response.text)

    def test_no_cache_header(self):
        response = self._hpe_get_page("/my/ess/profile")
        self.assertIn("no-store", response.headers.get("Cache-Control", ""))

    def test_breadcrumb_and_title(self):
        response = self._hpe_get_page("/my/ess/profile")
        self.assertIn("My Profile", response.text)
        self.assertIn("Employee Self-Service", response.text)

    def test_managed_by_hr_note(self):
        response = self._hpe_get_page("/my/ess/profile")
        self.assertIn(
            "These details are managed by HR. To change them, please contact HR.",
            response.text,
        )

    def test_no_form_controls(self):
        response = self._hpe_get_page("/my/ess/profile")
        document = html.fromstring(response.text)
        section = document.get_element_by_id("hpe_profile")
        markup = html.tostring(section, encoding="unicode")
        for tag in ("<form", "<input", "<textarea", "<select", "<button"):
            self.assertNotIn(tag, markup)

    def test_empty_value_shows_not_set(self):
        self.employee_a.sudo().write({"mobile_phone": False})
        response = self._hpe_get_page("/my/ess/profile")
        self.assertIn("Not set", response.text)

    def test_html_is_escaped(self):
        self.employee_a.sudo().write({"name": "<b>x</b>"})
        response = self._hpe_get_page("/my/ess/profile")
        self.assertIn("&lt;b&gt;x&lt;/b&gt;", response.text)
        self.assertNotIn("<b>x</b>", response.text)

    def test_post_not_200(self):
        self._hpe_login("hpe_emp_a")
        response = self._hpe_post("/my/ess/profile", data={"name": "X"})
        self.assertIn(response.status_code, (400, 404, 405))
        self.assertNotEqual(self.employee_a.name, "X")

    def test_navigation_highlights_profile(self):
        response = self._hpe_get_page("/my/ess/profile")
        document = html.fromstring(response.text)
        navs = document.xpath(
            "//nav[contains(concat(' ', normalize-space(@class), ' '), ' o_hpe_nav ')]"
        )
        if not navs:
            raise unittest.SkipTest("spec 002 navigation is not installed yet")
        link = navs[0].xpath("a[@href='/my/ess/profile']")
        self.assertTrue(link)
        classes = (link[0].get("class") or "").split()
        self.assertIn("active", classes)
        self.assertEqual(link[0].get("aria-current"), "page")
