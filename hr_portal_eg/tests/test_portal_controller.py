from types import SimpleNamespace
from unittest.mock import patch

from lxml import html

from odoo.exceptions import AccessError, LockError, UserError, ValidationError
from odoo.tests import new_test_user, tagged

from odoo.addons.hr_portal_eg.tests.common import HpeHttpCommon
from odoo.addons.hr_portal_eg.tools import validation

NO_ACCESS = (
    "Your account does not have access to Employee Self-Service. Please contact HR."
)
CONTROLLER = "odoo.addons.hr_portal_eg.controllers.portal"


@tagged("post_install", "-at_install", "hpe_security")
class TestPortalController(HpeHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()

    def _controller(self):
        # Imported here so that a missing controller fails these tests only.
        from ..controllers.portal import HrPortal

        return HrPortal()

    def _fake_request(self):
        """A stand-in for the request: the methods only use env and redirect."""
        fake = SimpleNamespace(env=self.env, redirect=lambda url, code=303: (url, code))
        return patch(f"{CONTROLLER}.request", fake)

    def _get(self, url):
        return self.url_open(url, allow_redirects=False)

    def test_dashboard_ok_for_employee(self):
        self._hpe_login("hpe_emp_a")

        # Spec 003 adds its tiles to the hook; patch them away to check the
        # empty dashboard of a user without any service.
        model = type(self.env["hr.employee"])
        with patch.object(model, "_hpe_service_tiles", return_value=[]):
            response = self._get("/my/ess")

        self.assertEqual(response.status_code, 200)
        self.assertIn("HPE Employee A", response.text)
        self.assertIn("Nothing to show yet", response.text)

    def test_dashboard_redirects_customer_with_notice(self):
        self._hpe_login("hpe_customer")

        response = self._get("/my/ess")

        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["Location"], "/my?hpe_notice=no_access")
        self.assertIn(NO_ACCESS, self._get("/my?hpe_notice=no_access").text)

    def test_dashboard_redirects_user_without_flag(self):
        self.employee_b.hpe_portal_enabled = False
        self._hpe_login("hpe_emp_b")

        response = self._get("/my/ess")

        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["Location"], "/my?hpe_notice=no_access")

    def test_dashboard_redirects_employee_without_group(self):
        user = new_test_user(self.env, "hpe_nogroup", "base.group_portal")
        self.env["hr.employee"].create(
            {
                "name": "HPE No Group",
                "user_id": user.id,
                "company_id": user.company_id.id,
                "hpe_portal_enabled": True,
            }
        )
        self._hpe_login("hpe_nogroup")

        response = self._get("/my/ess")

        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["Location"], "/my?hpe_notice=no_access")

    def test_anonymous_goes_to_login(self):
        self.assertRedirectsToLogin("/my/ess")

    def test_call_kw_denied_for_employee_user(self):
        for model in ("hr.employee", "hr.employee.public"):
            with self.subTest(model=model):
                self.assertCallKwDenied("hpe_emp_a", model, "search_read", [[]])

    def test_home_shows_known_notice(self):
        self._hpe_login("hpe_customer")

        response = self._get("/my?hpe_notice=no_access")

        self.assertEqual(response.status_code, 200)
        self.assertIn(NO_ACCESS, response.text)
        self.assertNotIn(NO_ACCESS, self._get("/my").text)

    def test_notice_tone(self):
        with self._fake_request():
            controller = self._controller()
            self.assertEqual(controller._hpe_notice_tone("no_access"), "warning")
            self.assertEqual(controller._hpe_notice_tone("unknown"), "warning")

        path = f"{CONTROLLER}.HrPortal._hpe_notice_tones"
        for tones, css_class in (
            ({}, "alert-warning"),
            ({"no_access": "success"}, "alert-success"),
        ):
            # /my hides the "no access" notice from a user who has access
            for url, login in (("/my", "hpe_customer"), ("/my/ess", "hpe_emp_a")):
                with (
                    self.subTest(url=url, tones=tones),
                    # Not a mock: Odoo's router takes a mock of a hook for a route
                    patch(path, new=lambda _controller, tones=tones: tones),
                ):
                    self._hpe_login(login)
                    page = html.fromstring(
                        self._get(f"{url}?hpe_notice=no_access").text
                    )
                    [alert] = page.xpath("//div[contains(@class, 'o_hpe_notice')]")
                    self.assertIn(css_class, alert.get("class").split())

    def test_layout_does_not_repeat_the_employee(self):
        """The name is on the dashboard only, not in the layout of every page."""
        arch = self.env.ref("hr_portal_eg.portal_hpe_layout").arch_db
        self.assertNotIn("hpe_employee", arch)

    def test_home_ignores_unknown_notice(self):
        self._hpe_login("hpe_customer")

        for code in ("<script>alert(1)</script>", "unknown", ""):
            with self.subTest(code=code):
                response = self.url_open(
                    "/my", params={"hpe_notice": code}, allow_redirects=False
                )
                self.assertEqual(response.status_code, 200)
                self.assertNotIn("alert(1)", response.text)
                self.assertNotIn("unknown", response.text)
                self.assertNotIn(NO_ACCESS, response.text)

    def test_no_store_header(self):
        self._hpe_login("hpe_emp_a")

        response = self._get("/my/ess")

        self.assertIn("no-store", response.headers.get("Cache-Control", ""))

    def test_breadcrumb_items(self):
        with self._fake_request():
            controller = self._controller()
            self.assertEqual(
                controller._hpe_breadcrumbs("Leave"),
                [
                    {"name": "Home", "url": "/my"},
                    {"name": "Employee Self-Service", "url": "/my/ess"},
                    {"name": "Leave", "url": None},
                ],
            )
            self.assertEqual(
                [item["name"] for item in controller._hpe_breadcrumbs(None)],
                ["Home", "Employee Self-Service"],
            )

        self._hpe_login("hpe_emp_a")
        page = html.fromstring(self._get("/my/ess").text)
        items = page.xpath("//ol[contains(@class, 'breadcrumb')]/li")
        self.assertEqual(
            [" ".join(item.text_content().split()) for item in items][-2:],
            ["Home", "Employee Self-Service"],
        )
        self.assertEqual(items[-2].xpath("./a/@href"), ["/my"])
        # The page you are on is not a link.
        self.assertFalse(items[-1].xpath("./a"))

    def test_redirect_rejects_external_path(self):
        with self._fake_request():
            controller = self._controller()
            for path in (
                "//evil.com",
                "/\\evil.com",
                "http://evil.com",
                "https://evil.com/my",
                "evil.com",
                "",
                "/my\r\nSet-Cookie: x=1",
            ):
                with self.subTest(path=path), self.assertRaises(ValueError):
                    controller._hpe_redirect(path)

    def test_redirect_builds_url(self):
        with self._fake_request():
            controller = self._controller()

            self.assertEqual(controller._hpe_redirect("/my"), ("/my", 303))
            self.assertEqual(
                controller._hpe_redirect("/my", notice="no_access"),
                ("/my?hpe_notice=no_access", 303),
            )
            self.assertEqual(
                controller._hpe_redirect("/my?page=2", notice="no_access"),
                ("/my?page=2&hpe_notice=no_access", 303),
            )

    def test_sort_items_stable(self):
        items = [
            {"key": "b", "sequence": 10},
            {"key": "a", "sequence": 10},
            {"key": "z"},
            {"key": "y", "sequence": 5},
            {"sequence": 10, "marker": "no key, first of its sequence"},
            {"key": "a", "sequence": 10, "marker": "same key, keeps its place"},
        ]

        result = self._controller()._hpe_sort_items(items)

        self.assertEqual(
            [(item.get("sequence", 100), item.get("key", "")) for item in result],
            [(5, "y"), (10, ""), (10, "a"), (10, "a"), (10, "b"), (100, "z")],
        )
        self.assertEqual(result[2].get("marker"), None)
        self.assertEqual(result[3]["marker"], "same key, keeps its place")
        self.assertEqual(len(items), 6, "the input list is not changed")

    def test_error_message_generic_for_access_error(self):
        with self._fake_request():
            controller = self._controller()
            generic = "Something went wrong. Please try again or contact HR."

            self.assertEqual(controller._hpe_generic_error(), generic)
            self.assertEqual(
                controller._hpe_error_message(AccessError("hr.employee secret")),
                generic,
            )
            self.assertEqual(
                controller._hpe_error_message(
                    ValueError('relation "x" does not exist')
                ),
                generic,
            )

    def test_error_message_shows_only_our_own_text(self):
        with self._fake_request():
            controller = self._controller()
            generic = controller._hpe_generic_error()

            # Odoo's own messages may name employees or records.
            for error in (
                UserError("native text"),
                ValidationError("native text about HPE Employee B"),
                LockError("Cannot grab a lock on records"),
            ):
                with self.subTest(error=type(error).__name__):
                    self.assertEqual(controller._hpe_error_message(error), generic)

            self.assertEqual(
                controller._hpe_error_message(validation.HpeUserError("Fixed text")),
                "Fixed text",
            )
            with self.assertRaises(UserError) as caught:
                validation.parse_date("2026-02-30")
            # A lazy message takes its language from the controller's env, which is
            # the env of the real request.
            with patch.object(type(controller), "env", self.env):
                message = controller._hpe_error_message(caught.exception)
            self.assertEqual(message, "Please enter a valid date.")
