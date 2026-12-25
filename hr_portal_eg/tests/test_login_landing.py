from urllib.parse import urlsplit

from lxml import html

from odoo.tests import tagged

from .common_access import HpeAccessHttpCommon

NO_ACCESS = (
    "Your account does not have access to Employee Self-Service. Please contact HR."
)
NO_ACCESS_URL = "/my?hpe_notice=no_access"
# The three addresses a person starts from: the login page, the bare site, the backend.
START_PATHS = ("/web/login", "/", "/odoo")
MAX_REDIRECTS = 5


class HpeLandingMixin:
    """Log in as a person does: open a page, post the form, follow each redirect."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_access_setup()
        cls.user_no_access = cls._hpe_new_user("hpe_no_access", "base.group_portal")
        cls.employee_no_access = cls._hpe_new_employee(
            "HPE No Access", cls.user_no_access
        )
        cls.employee_no_access.hpe_portal_enabled = False

    def _path(self, url):
        """Return the path and query of an address of this site, else the address."""
        parts = urlsplit(url)
        own = urlsplit(self.base_url())
        if parts.netloc and parts.netloc != own.netloc:
            return url
        return parts.path + (f"?{parts.query}" if parts.query else "")

    def _follow(self, response):
        """Follow the redirects one by one; return the last answer and every address."""
        paths = [self._path(response.url)]
        while response.is_redirect:
            location = response.headers["Location"]
            paths.append(self._path(location))
            self.assertLessEqual(len(paths) - 1, MAX_REDIRECTS, paths)
            response = self.url_open(location, allow_redirects=False)
        return response, paths

    def _login_form(self, start, **params):
        """Open `start` while logged out; return the hidden fields of the login form."""
        self.authenticate(None, None)
        response, paths = self._follow(
            self.url_open(start, params=params or None, allow_redirects=False)
        )
        self.assertEqual(response.status_code, 200, paths)
        forms = html.fromstring(response.text).xpath("//form[.//input[@name='login']]")
        self.assertEqual(len(forms), 1, paths)
        return {
            field.get("name"): field.get("value") or ""
            for field in forms[0].xpath(".//input[@type='hidden']")
        }

    def _password(self, login):
        return login + "x" * (8 - len(login))

    def _submit(self, login, fields, password=None, **extra):
        """Post the login form; return the answer before any redirect."""
        return self.url_open(
            "/web/login",
            data={
                **fields,
                "login": login,
                "password": password or self._password(login),
                **extra,
            },
            allow_redirects=False,
        )

    def _log_in_from(self, login, start):
        """Return the first page after the login and the redirects that led to it."""
        return self._follow(self._submit(login, self._login_form(start)))


@tagged("post_install", "-at_install")
class TestLoginLanding(HpeLandingMixin, HpeAccessHttpCommon):
    def test_employee_lands_on_dashboard(self):
        for start in START_PATHS:
            with self.subTest(start=start):
                response, paths = self._log_in_from("hpe_emp_a", start)

                self.assertEqual(response.status_code, 200)
                self.assertEqual(paths[-1], "/my/ess", paths)
                self.assertNotIn("/my", paths)
                self.assertIn('id="hpe_dashboard"', response.text)

    def test_target_is_kept(self):
        for target in ("/my/ess/profile", "/my"):
            with self.subTest(target=target):
                response, paths = self._log_in_from("hpe_emp_a", target)

                self.assertEqual(response.status_code, 200)
                self.assertEqual(self._path(response.url).rstrip("?"), target, paths)

    def test_employee_without_access_sees_message(self):
        for start in START_PATHS:
            with self.subTest(start=start):
                response, paths = self._log_in_from("hpe_no_access", start)

                self.assertEqual(response.status_code, 200)
                self.assertEqual(paths[-1], NO_ACCESS_URL, paths)
                # Sent there at once, not by the refusal of the dashboard.
                self.assertNotIn("/my/ess", paths)
                self.assertIn(NO_ACCESS, response.text)

    def test_customer_lands_on_my_without_message(self):
        for start in START_PATHS:
            with self.subTest(start=start):
                response, paths = self._log_in_from("hpe_customer", start)

                self.assertEqual(response.status_code, 200)
                self.assertEqual(urlsplit(response.url).path, "/my", paths)
                self.assertNotIn("hpe_notice", paths[-1])
                self.assertNotIn(NO_ACCESS, response.text)

    def test_internal_user_lands_in_backend(self):
        self._hpe_new_employee("HPE Plain", self.user_internal_plain)
        for start in START_PATHS:
            for login in ("hpe_plain", "hpe_officer"):
                with self.subTest(start=start, login=login):
                    response, paths = self._log_in_from(login, start)

                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(urlsplit(response.url).path, "/odoo", paths)

    def test_open_session_on_root_and_odoo(self):
        cases = {
            "hpe_emp_a": "/my/ess",
            "hpe_no_access": NO_ACCESS_URL,
            "hpe_customer": "/my",
            "hpe_officer": "/odoo",
        }
        for login, landing in cases.items():
            for start in ("/", "/odoo", "/web"):
                with self.subTest(login=login, start=start):
                    self._hpe_login(login)
                    response, paths = self._follow(
                        self.url_open(start, allow_redirects=False)
                    )

                    self.assertEqual(response.status_code, 200)
                    if (login, start) == ("hpe_officer", "/web"):
                        landing = "/web"
                    self.assertEqual(paths[-1].rstrip("?"), landing, paths)

    def test_path_below_odoo_has_no_effect(self):
        for path in (
            f"/odoo/{self.employee_b.id}",
            f"/odoo/employees/{self.employee_b.id}",
            f"/scoped_app/{self.employee_b.id}",
        ):
            with self.subTest(path=path, session="new"):
                response, paths = self._log_in_from("hpe_emp_a", path)

                self.assertEqual(response.status_code, 200)
                self.assertEqual(paths[-1], "/my/ess", paths)
                self.assertNotIn(self.employee_b.name, response.text)
            with self.subTest(path=path, session="open"):
                self._hpe_login("hpe_emp_a")
                response = self.url_open(path, allow_redirects=False)

                self.assertTrue(response.is_redirect)
                self.assertEqual(self._path(response.headers["Location"]), "/my/ess")

    def test_my_never_redirects(self):
        for login in ("hpe_emp_a", "hpe_no_access", "hpe_customer", "hpe_officer"):
            for path in ("/my", "/my/home"):
                with self.subTest(login=login, path=path):
                    self._hpe_login(login)
                    response = self.url_open(path, allow_redirects=False)

                    self.assertEqual(response.status_code, 200)
