import base64
import time
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import urlsplit

from lxml import html

from odoo.http import root
from odoo.tests import tagged

from .common import PORTAL_EMPLOYEE_GROUPS
from .common_access import HpeAccessHttpCommon

NO_ACCESS = (
    "Your account does not have access to Employee Self-Service. Please contact HR."
)
NO_ACCESS_URL = "/my?hpe_notice=no_access"
# The three addresses a person starts from: the login page, the bare site, the backend.
START_PATHS = ("/web/login", "/", "/odoo")
MAX_REDIRECTS = 5


def _native_login_redirect(controller, uid, redirect=None):
    """What Odoo answers without our class."""
    from ..controllers.web import HpeHome

    return super(HpeHome, controller)._login_redirect(uid, redirect=redirect)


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


@tagged("post_install", "-at_install", "hpe_security")
class TestLoginLandingSecurity(HpeLandingMixin, HpeAccessHttpCommon):
    def _assert_message(self, login):
        for start in START_PATHS:
            with self.subTest(login=login, start=start):
                response, paths = self._log_in_from(login, start)

                self.assertEqual(response.status_code, 200)
                self.assertEqual(paths[-1], NO_ACCESS_URL, paths)
                self.assertNotIn("/my/ess", paths)
                self.assertIn(NO_ACCESS, response.text)

    def test_revoked_employee_sees_message(self):
        self.employee_a.with_user(self.user_officer)._hpe_revoke_portal_access()

        self._assert_message("hpe_emp_a")

    def test_employee_of_other_company_sees_message(self):
        self.employee_a.company_id = self.company_b

        self._assert_message("hpe_emp_a")

    def test_archived_employee_like_customer(self):
        self.employee_a.active = False

        for start in START_PATHS:
            with self.subTest(start=start):
                response, paths = self._log_in_from("hpe_emp_a", start)

                self.assertEqual(response.status_code, 200)
                self.assertEqual(urlsplit(response.url).path, "/my", paths)
                self.assertNotIn(NO_ACCESS, response.text)

    def test_request_values_do_not_choose(self):
        cases = {
            "hpe_emp_a": ("/my/ess", self.employee_no_access, self.user_no_access),
            "hpe_no_access": (NO_ACCESS_URL, self.employee_b, self.user_b),
            "hpe_customer": ("/my", self.employee_b, self.user_b),
        }
        for login, (landing, employee, user) in cases.items():
            values = {
                "employee_id": employee.id,
                "uid": user.id,
                "company_id": self.company_b.id,
                "login_success": "1",
                "hpe_notice": "no_access" if login != "hpe_no_access" else "",
            }
            with self.subTest(login=login):
                fields = self._login_form("/web/login", **values)
                response = self.url_open(
                    "/web/login",
                    params=values,
                    data={
                        **fields,
                        **values,
                        "login": login,
                        "password": self._password(login),
                    },
                    allow_redirects=False,
                )

                self.assertTrue(response.is_redirect)
                self.assertEqual(self._path(response.headers["Location"]), landing)
            if login == "hpe_customer":
                continue
            for start in ("/", "/odoo"):
                with self.subTest(login=login, start=start):
                    self._hpe_login(login)
                    response = self.url_open(
                        start, params=values, allow_redirects=False
                    )

                    self.assertEqual(self._path(response.headers["Location"]), landing)

    def test_target_outside_the_site(self):
        from ..controllers.web import HpeHome

        for target in ("https://example.com/x", "//example.com/x"):
            with self.subTest(target=target):
                fields = self._login_form("/web/login", redirect=target)
                self.assertEqual(fields["redirect"], target)
                ours = self._submit("hpe_emp_a", fields).headers["Location"]
                fields = self._login_form("/web/login", redirect=target)
                with patch.object(HpeHome, "_login_redirect", _native_login_redirect):
                    odoo = self._submit("hpe_emp_a", fields).headers["Location"]

                self.assertEqual(ours, odoo)
                self.assertNotIn("example.com", urlsplit(ours).netloc)

    def _enable_second_factor(self, user):
        """Turn the second factor on; return a function that gives a valid code."""
        if "totp_secret" not in self.env["res.users"]._fields:
            self.skipTest("the second factor (auth_totp) is not installed")
        from odoo.addons.auth_totp.models.totp import TIMESTEP, hotp

        key = b"hpe-landing-test-key"
        user.sudo().totp_secret = base64.b32encode(key).decode()
        self.env.flush_all()
        return lambda: hotp(key, int(time.time() / TIMESTEP))

    def test_second_factor(self):
        cases = {
            "hpe_emp_a": (self.user_a, "/my/ess"),
            "hpe_no_access": (self.user_no_access, NO_ACCESS_URL),
        }
        for login, (user, landing) in cases.items():
            with self.subTest(login=login):
                code = self._enable_second_factor(user)
                answer = self._submit(login, self._login_form("/web/login"))
                step = answer.headers["Location"]
                self.assertEqual(urlsplit(step).path, "/web/login/totp")
                self.assertNotIn(str(user.login), step)

                # Without a code no page opens.
                page = self.url_open(landing, allow_redirects=False)
                self.assertTrue(page.is_redirect)
                self.assertIn("/web/login", page.headers["Location"])

                form = html.fromstring(self.url_open(step).text).xpath(
                    "//form[.//input[@name='totp_token']]"
                )[0]
                fields = {
                    field.get("name"): field.get("value") or ""
                    for field in form.xpath(".//input[@type='hidden']")
                }
                wrong = self.url_open(
                    "/web/login/totp",
                    data={**fields, "totp_token": (code() + 1) % 1000000},
                    allow_redirects=False,
                )
                self.assertFalse(wrong.is_redirect)

                response, paths = self._follow(
                    self.url_open(
                        "/web/login/totp",
                        data={**fields, "totp_token": code()},
                        allow_redirects=False,
                    )
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(paths[-1], landing, paths)

    def test_invitation(self):
        partner = self.user_a.partner_id
        partner.signup_prepare(signup_type="reset")
        token = partner._generate_signup_token()
        self.env.flush_all()
        self.authenticate(None, None)
        page = self.url_open("/web/signup", params={"token": token})
        form = html.fromstring(page.text).xpath(
            "//form[.//input[@name='confirm_password']]"
        )[0]
        fields = {
            field.get("name"): field.get("value") or ""
            for field in form.xpath(".//input[@name]")
        }
        fields.update(password="hpe-new-secret", confirm_password="hpe-new-secret")

        response, paths = self._follow(
            self.url_open("/web/signup", data=fields, allow_redirects=False)
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(paths[-1], "/my/ess", paths)

    def test_wrong_password_no_landing(self):
        fields = self._login_form("/web/login")
        response = self._submit("hpe_emp_a", fields, password="hpe-wrong-password")

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("Location", response.headers)
        self.assertNotIn("/my/ess", response.text)
        self.assertNotIn(self.employee_a.name, response.text)
        page = self.url_open("/my/ess", allow_redirects=False)
        self.assertIn("/web/login", page.headers["Location"])

    def test_expired_session_goes_to_login(self):
        for login in ("hpe_emp_a", "hpe_no_access"):
            for start in ("/", "/odoo", "/odoo/x", "/my/ess"):
                with self.subTest(login=login, start=start):
                    self._hpe_login(login)
                    # What a changed password does to every other session.
                    self.session.session_token = "0" * 64
                    root.session_store.save(self.session)
                    response, paths = self._follow(
                        self.url_open(start, allow_redirects=False)
                    )

                    self.assertEqual(urlsplit(response.url).path, "/web/login", paths)
                    # Our landing is not decided for a session that is not valid.
                    self.assertNotIn(NO_ACCESS_URL, paths)
                    if start != "/my/ess":
                        self.assertNotIn("/my/ess", paths)
                    self.assertNotIn(NO_ACCESS, response.text)

    def test_landing_needs_a_valid_session(self):
        # Odoo logs an invalid session out before any route runs, so a page cannot
        # show this second check: ask the method itself.
        from ..controllers import web

        env = self.env(user=self.user_a)
        fake = SimpleNamespace(session=SimpleNamespace(uid=self.user_a.id), env=env)
        controller = web.HpeHome()
        with (
            patch.object(web, "request", fake),
            patch.object(web, "is_user_internal", return_value=False),
        ):
            for valid, landing in ((True, "/my/ess"), (False, None)):
                with patch.object(web.security, "check_session", return_value=valid):
                    self.assertEqual(controller._hpe_session_landing(), landing)
            fake.session.uid = None
            self.assertIsNone(controller._hpe_session_landing())

    def test_company_of_the_request(self):
        # `website` puts its own company in the context before the user is known.
        from ..controllers import web

        both = self._hpe_new_user("hpe_two_companies", PORTAL_EMPLOYEE_GROUPS)
        both.company_ids |= self.company_b
        employee = self._hpe_new_employee("HPE Two Companies", both)
        employee.hpe_portal_enabled = True
        cases = (
            # The company is not one of the user: their own company counts.
            (self.user_a, self.company_b, "/my/ess"),
            (self.user_no_access, self.company_b, NO_ACCESS_URL),
            (self.user_customer, self.company_b, None),
            # The company is one of the user: it counts, as on every page.
            (both, self.company_a, "/my/ess"),
            (both, self.company_b, NO_ACCESS_URL),
        )
        for user, company, landing in cases:
            with self.subTest(user=user.login, company=company.name):
                context = {"allowed_company_ids": company.ids}
                fake = SimpleNamespace(env=self.env(context=context))
                with (
                    patch.object(web, "request", fake),
                    patch.object(web, "is_user_internal", return_value=False),
                ):
                    self.assertEqual(web.HpeHome()._hpe_landing(user.id), landing)

    def test_native_routes_keep_their_rules(self):
        from ..controllers.web import HpeHome

        # Address, auth and methods are Odoo's; Odoo itself adds the type.
        for method in (HpeHome.index, HpeHome.web_client):
            with self.subTest(method=method.__name__):
                self.assertLessEqual(set(method.original_routing), {"type"})

    def test_no_redirect_loop(self):
        flag_only = self._hpe_new_user("hpe_flag_only", "base.group_portal")
        self._hpe_new_employee("HPE Flag Only", flag_only)
        self._hpe_new_user("hpe_group_only", PORTAL_EMPLOYEE_GROUPS)
        # _follow() fails after MAX_REDIRECTS.
        for login in (
            "hpe_emp_a",
            "hpe_no_access",
            "hpe_flag_only",
            "hpe_group_only",
            "hpe_customer",
            "hpe_officer",
        ):
            for start in (*START_PATHS, "/my/ess"):
                with self.subTest(login=login, start=start):
                    response, _paths = self._log_in_from(login, start)

                    self.assertEqual(response.status_code, 200)
