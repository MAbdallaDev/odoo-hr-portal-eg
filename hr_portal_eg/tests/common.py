"""Fixtures and helpers shared by the tests of every addon of the suite.

Subclasses call ``cls._hpe_setup_base()`` in their own ``setUpClass``.
"""

import re

from odoo import Command
from odoo.http import Request
from odoo.tests import HttpCase, TransactionCase, new_test_user
from odoo.tests.common import JsonRpcException
from odoo.tools import mute_logger

PORTAL_EMPLOYEE_GROUPS = "base.group_portal,hr_portal_eg.group_hpe_employee"
# The CSRF token and the version of an asset: random digits that may hold any number.
RANDOM_DIGITS = re.compile(r"\b[0-9a-f]{40}o\d+\b|(?<=/web/assets/)[0-9a-f]+(?=/)")


class HpeTestCommon(TransactionCase):
    @classmethod
    def _hpe_setup_base(cls):
        # Look at this class only: a parent's flag says nothing about its fixtures.
        if cls.__dict__.get("_hpe_ready"):
            return
        cls.company_a = cls.env["res.company"].create({"name": "HPE Company A"})
        cls.company_b = cls.env["res.company"].create({"name": "HPE Company B"})

        cls.user_a = cls._hpe_new_user("hpe_emp_a", PORTAL_EMPLOYEE_GROUPS)
        cls.user_b = cls._hpe_new_user("hpe_emp_b", PORTAL_EMPLOYEE_GROUPS)
        cls.user_c = cls._hpe_new_user(
            "hpe_emp_c", PORTAL_EMPLOYEE_GROUPS, cls.company_b
        )
        cls.user_customer = cls._hpe_new_user("hpe_customer", "base.group_portal")
        cls.user_officer = cls._hpe_new_user(
            "hpe_officer", "hr_portal_eg.group_hpe_officer"
        )
        cls.user_manager = cls._hpe_new_user(
            "hpe_manager", "hr_portal_eg.group_hpe_manager"
        )
        cls.user_internal_plain = cls._hpe_new_user("hpe_plain", "base.group_user")

        cls.employee_a = cls._hpe_new_employee("HPE Employee A", cls.user_a)
        cls.employee_b = cls._hpe_new_employee("HPE Employee B", cls.user_b)
        cls.employee_c = cls._hpe_new_employee("HPE Employee C", cls.user_c)
        cls._hpe_ready = True

    @classmethod
    def _hpe_new_user(cls, login, groups, company=None):
        company = company or cls.company_a
        # The password is the login, padded with "x" up to 8 characters.
        return new_test_user(
            cls.env,
            login=login,
            groups=groups,
            company_id=company.id,
            company_ids=[Command.set(company.ids)],
        )

    @classmethod
    def _hpe_new_employee(cls, name, user):
        return cls.env["hr.employee"].create(
            {
                "name": name,
                "user_id": user.id,
                "company_id": user.company_id.id,
                "hpe_portal_enabled": True,
            }
        )

    def _hpe_env_as(self, user):
        return self.env(user=user)


class HpeHttpCommon(HpeTestCommon, HttpCase):
    def _hpe_login(self, login):
        self.authenticate(login, login + "x" * (8 - len(login)))

    def _hpe_csrf(self):
        # Odoo's own method only needs `env` and `session`, which the test has.
        return Request.csrf_token(self)

    def _hpe_post(self, path, data=None, files=None):
        return self.url_open(
            path,
            data={**(data or {}), "csrf_token": self._hpe_csrf()},
            files=files,
            allow_redirects=False,
        )

    def _hpe_text(self, response):
        """Return the page without its random digits, to look for a number in it."""
        return RANDOM_DIGITS.sub("", response.text)

    def assertHpeNotFound(self, url, method="GET", data=None):
        """The logged-in user gets a 404: missing and foreign look the same."""
        if method == "POST":
            response = self._hpe_post(url, data)
        else:
            response = self.url_open(url, allow_redirects=False)
        self.assertEqual(response.status_code, 404, url)

    def assertRedirectsToLogin(self, url):
        """An anonymous request is sent to the login page."""
        self.authenticate(None, None)
        response = self.url_open(url, allow_redirects=False)
        self.assertIn(response.status_code, (302, 303), url)
        self.assertIn("/web/login", response.headers.get("Location", ""))

    def assertCallKwDenied(self, login, model, method, args):
        """The user gets an access error from the public RPC endpoint."""
        self._hpe_login(login)
        # Odoo logs a warning for the refusal we expect, which would fail the log check.
        with mute_logger("odoo.http"), self.assertRaises(JsonRpcException) as caught:
            self.make_jsonrpc_request(
                f"/web/dataset/call_kw/{model}/{method}",
                {"model": model, "method": method, "args": args, "kwargs": {}},
            )
        self.assertEqual(str(caught.exception), "odoo.exceptions.AccessError")
