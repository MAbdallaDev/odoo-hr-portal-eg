import ast
import json
import logging
import re
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from lxml import html

from odoo import Command
from odoo.http import Request
from odoo.tests import tagged
from odoo.tests.common import JsonRpcException
from odoo.tools import mute_logger
from odoo.tools.misc import format_date

from .common_profile import HpeProfileHttpCommon

ALL_PAGES = (
    "/my/ess",
    "/my/ess/profile",
    "/my/ess/contract",
    "/my/ess/department",
)


@tagged("post_install", "-at_install", "hpe_security")
class TestProfileAccess(HpeProfileHttpCommon):
    PAGES = ("/my/ess/profile", "/my/ess/contract", "/my/ess/department")
    OWN_VALUES = {
        "/my/ess/profile": (
            "HPE Employee A",
            "HPE Sales Rep",
            "emp.a@example.test",
        ),
        "/my/ess/contract": (
            "HPE Sales Rep",
            "HPE Sales",
            "HPE Manager Mia",
            "HPE Cairo HQ",
        ),
        "/my/ess/department": (
            "HPE Sales",
            "HPE Manager Mia",
            "HPE Employee A",
            "HPE Colleague Col",
        ),
    }

    def test_anonymous_redirected_to_login(self):
        for page in self.PAGES:
            with self.subTest(page=page):
                self.assertRedirectsToLogin(page)

    def test_customer_redirected(self):
        self._hpe_login("hpe_customer")
        for page in self.PAGES:
            with self.subTest(page=page):
                response = self.url_open(page, allow_redirects=False)
                self.assertEqual(response.status_code, 303)
                self.assertTrue(
                    response.headers.get("Location", "").endswith(
                        "/my?hpe_notice=no_access"
                    )
                )

    def test_flag_off_redirected(self):
        self.employee_a.sudo().write({"hpe_portal_enabled": False})
        self._hpe_login("hpe_emp_a")
        for page in self.PAGES:
            with self.subTest(page=page):
                response = self.url_open(page, allow_redirects=False)
                self.assertEqual(response.status_code, 303)
                self.assertTrue(
                    response.headers.get("Location", "").endswith(
                        "/my?hpe_notice=no_access"
                    )
                )

    def test_internal_user_without_flag_redirected(self):
        self._hpe_login("hpe_plain")
        for page in self.PAGES:
            with self.subTest(page=page):
                response = self.url_open(page, allow_redirects=False)
                self.assertEqual(response.status_code, 303)
                self.assertTrue(
                    response.headers.get("Location", "").endswith(
                        "/my?hpe_notice=no_access"
                    )
                )

    def test_user_without_group_redirected(self):
        group = self.env.ref("hr_portal_eg.group_hpe_employee")
        self.user_a.sudo().write({"group_ids": [Command.unlink(group.id)]})
        self._hpe_login("hpe_emp_a")
        for page in self.PAGES:
            with self.subTest(page=page):
                response = self.url_open(page, allow_redirects=False)
                self.assertEqual(response.status_code, 303)
                self.assertTrue(
                    response.headers.get("Location", "").endswith(
                        "/my?hpe_notice=no_access"
                    )
                )

    def test_revoked_mid_session(self):
        self._hpe_login("hpe_emp_a")
        for page in self.PAGES:
            with self.subTest(page=page):
                before = self.url_open(page, allow_redirects=False)
                self.assertEqual(before.status_code, 200)
                self.employee_a.with_user(
                    self.user_officer
                ).action_hpe_revoke_portal_access()
                after = self.url_open(page, allow_redirects=False)
                self.assertEqual(after.status_code, 303)
                self.assertTrue(
                    after.headers.get("Location", "").endswith(
                        "/my?hpe_notice=no_access"
                    )
                )
                self._hpe_grant(
                    self.user_officer, self.employee_a, send_invitation=False
                )
                again = self.url_open(page, allow_redirects=False)
                self.assertEqual(again.status_code, 200)

    def test_archived_employee_redirected(self):
        env = self.env(
            user=self.user_a,
            context={"allowed_company_ids": self.company_a.ids},
        )
        before_archive = env["hr.employee"]._hpe_get_portal_employee()
        self.assertEqual(before_archive.id, self.employee_a.id)
        self.employee_a.sudo().write({"active": False})
        self.assertFalse(env["hr.employee"]._hpe_get_portal_employee())
        # Archiving also revokes the access. Give the flag and the group back, so
        # that only the active filter can refuse the archived employee.
        group = self.env.ref("hr_portal_eg.group_hpe_employee")
        self.employee_a.sudo().write({"hpe_portal_enabled": True})
        self.user_a.sudo().write({"group_ids": [Command.link(group.id)]})
        self.assertFalse(env["hr.employee"]._hpe_get_portal_employee())
        self._hpe_login("hpe_emp_a")
        for page in self.PAGES:
            with self.subTest(page=page):
                response = self.url_open(page, allow_redirects=False)
                self.assertEqual(response.status_code, 303)
                self.assertTrue(
                    response.headers.get("Location", "").endswith(
                        "/my?hpe_notice=no_access"
                    )
                )

    def test_id_paths_are_404(self):
        self._hpe_login("hpe_emp_a")
        for page in self.PAGES:
            with self.subTest(page=page):
                self.assertHpeNotFound(f"{page}/{self.employee_b.id}")

    def test_query_selectors_ignored(self):
        old_title = self.HPE_MARKERS["old_job_title"]
        old_department = self.HPE_MARKERS["old_department"]
        old_location = self.HPE_MARKERS["old_work_location"]
        selectors = (
            f"employee_id={self.employee_b.id}",
            f"id={self.employee_b.id}",
            f"version_id={self.old_version.id}",
            f"department_id={self.dept_other.id}",
        )
        for page in self.PAGES:
            for selector in selectors:
                with self.subTest(page=page, selector=selector):
                    response = self._hpe_get_page(f"{page}?{selector}")
                    self.assertEqual(response.status_code, 200)
                    for value in self.OWN_VALUES[page]:
                        self.assertIn(value, response.text, value)
                    for marker in (
                        self.HPE_MARKERS["employee_b_name"],
                        self.HPE_MARKERS["employee_b_email"],
                        self.HPE_MARKERS["employee_d_name"],
                        old_title,
                        old_department,
                        old_location,
                    ):
                        self.assertNotIn(marker, response.text, marker)

    def test_post_not_served(self):
        self._hpe_login("hpe_emp_a")
        for page in self.PAGES:
            with self.subTest(page=page):
                response = self._hpe_post(
                    page,
                    data={
                        "name": "HPE Hacked",
                        "job_title": "HPE Hacked",
                        "department_id": self.dept_other.id,
                        "wage": 1,
                    },
                )
                self.assertIn(response.status_code, (400, 404, 405))
                self.employee_a.invalidate_recordset()
                self.assertEqual(self.employee_a.name, "HPE Employee A")
                self.assertEqual(self.employee_a.job_title, "HPE Sales Rep")
                self.assertEqual(self.employee_a.department_id, self.dept_sales)

    def test_wrong_method_put_delete(self):
        self._hpe_login("hpe_emp_a")
        for page in self.PAGES:
            for method in ("PUT", "DELETE"):
                with self.subTest(page=page, method=method):
                    response = self.url_open(page, method=method, allow_redirects=False)
                    self.assertIn(response.status_code, (400, 404, 405))
                    self.employee_a.invalidate_recordset()
                    self.assertEqual(self.employee_a.name, "HPE Employee A")
                    self.assertEqual(self.employee_a.job_title, "HPE Sales Rep")
                    self.assertEqual(self.employee_a.department_id, self.dept_sales)

    def test_other_company_user_sees_only_own(self):
        self._hpe_login("hpe_emp_c")
        texts = []
        for page in self.PAGES:
            with self.subTest(page=page):
                response = self.url_open(page, allow_redirects=False)
                self.assertEqual(response.status_code, 200)
                texts.append(response.text)
                self.assertNotIn("HPE Employee A", response.text)
                self.assertNotIn("emp.a@example.test", response.text)
        self.assertIn("HPE Marker Cyd", " ".join(texts))

    def test_two_employees_one_user_uses_current_company(self):
        self.user_a.sudo().write({"company_ids": [Command.link(self.company_b.id)]})
        twin = self.env["hr.employee"].create(
            {
                "name": "HPE Company B Twin",
                "user_id": self.user_a.id,
                "company_id": self.company_b.id,
                "hpe_portal_enabled": True,
            }
        )
        self.assertTrue(twin)
        self._hpe_login("hpe_emp_a")
        for page in self.PAGES:
            with self.subTest(page=page):
                response = self.url_open(page, allow_redirects=False)
                self.assertEqual(response.status_code, 200)
                for value in self.OWN_VALUES[page]:
                    self.assertIn(value, response.text, value)
                self.assertNotIn("HPE Company B Twin", response.text)

    def _rpc_denied_calls(self, login):
        records = {
            "hr.employee": self.employee_a.id,
            "hr.version": self.current_version.id,
            "hr.department": self.dept_sales.id,
            "hr.job": self.job_sales.id,
            "hr.work.location": self.location.id,
            "hr.contract.type": self.contract_type.id,
            "resource.calendar": self.calendar.id,
        }
        for model, record_id in records.items():
            for method, args in (
                ("read", [[record_id], ["name"]]),
                ("search_read", [[]]),
                ("write", [[record_id], {"name": "HPE RPC Hacked"}]),
            ):
                with self.subTest(login=login, model=model, method=method):
                    self.assertCallKwDenied(login, model, method, args)

    def test_rpc_denied_for_employee(self):
        self._rpc_denied_calls("hpe_emp_a")

    def test_rpc_denied_for_customer(self):
        self._rpc_denied_calls("hpe_customer")

    def test_private_methods_not_callable(self):
        for method in (
            "_hpe_profile_values",
            "_hpe_contract_values",
            "_hpe_department_values",
        ):
            with self.subTest(method=method):
                self.assertCallKwDenied(
                    "hpe_emp_a",
                    "hr.employee",
                    method,
                    [[self.employee_a.id]],
                )

    def test_no_access_rows_added(self):
        access_data = self.env["ir.model.data"].search(
            [
                ("module", "=", "hr_portal_eg"),
                ("model", "=", "ir.model.access"),
            ]
        )
        self.assertEqual(
            {row.name for row in access_data},
            {
                "access_hr_portal_access_wizard_officer",
                "access_hr_schedule_change_wizard_manager",
            },
        )
        rule_data = self.env["ir.model.data"].search(
            [("module", "=", "hr_portal_eg"), ("model", "=", "ir.rule")]
        )
        self.assertEqual(
            {row.name for row in rule_data},
            {
                "rule_hr_portal_access_wizard_company",
                "rule_hr_portal_access_wizard_own",
                "rule_hr_schedule_change_wizard",
            },
        )


@tagged("post_install", "-at_install", "hpe_security")
class TestNeverExposed(HpeProfileHttpCommon):
    PAGES = ALL_PAGES

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # `new_test_user` names the user after the login; the portal header shows
        # that name, so give the employee a human name to check the login itself.
        cls.user_a.sudo().write({"name": "HPE Employee A"})

    LABELS = (
        "Passport",
        "Identification",
        "Bank",
        "Emergency",
        "Birthday",
        "Marital",
        "Nationality",
        "Badge",
        "PIN",
        "Spouse",
        "Visa",
        "Permit",
        "Private",
    )

    def _page_texts(self):
        for page in self.PAGES:
            response = self._hpe_get_page(page)
            self.assertEqual(response.status_code, 200)
            yield page, response.text

    def test_string_markers_absent(self):
        for show in (True, False):
            self._hpe_set_show_wage(self.company_a, show)
            for page in self.PAGES:
                response = self._hpe_get_page(page)
                self.assertEqual(response.status_code, 200)
                text = self._hpe_text(response)
                for key, marker in self.HPE_MARKERS.items():
                    with self.subTest(page=page, show=show, key=key):
                        self.assertNotIn(marker, text, marker)

    def test_date_markers_absent(self):
        for page, text in self._page_texts():
            for key, value in self.HPE_DATE_MARKERS.items():
                forms = (
                    format_date(self.env, value),
                    value.isoformat(),
                    value.strftime("%d/%m/%Y"),
                )
                for form in forms:
                    with self.subTest(page=page, key=key, form=form):
                        self.assertNotIn(form, text, form)

    def test_label_markers_absent(self):
        for page, text in self._page_texts():
            for label in self.LABELS:
                with self.subTest(page=page, label=label):
                    self.assertNotIn(label, text, label)

    def test_other_people_absent(self):
        for page, text in self._page_texts():
            for key in (
                "employee_b_name",
                "employee_b_email",
                "employee_c_name",
                "employee_d_name",
            ):
                with self.subTest(page=page, key=key):
                    self.assertNotIn(self.HPE_MARKERS[key], text, key)

    def test_manager_only_name_shown(self):
        response = self._hpe_get_page("/my/ess/contract")
        self.assertEqual(response.status_code, 200)
        self.assertIn("HPE Manager Mia", response.text)
        for key in (
            "manager_email",
            "manager_work_phone",
            "manager_mobile_phone",
            "manager_private_phone",
        ):
            with self.subTest(key=key):
                self.assertNotIn(self.HPE_MARKERS[key], response.text, key)

    def test_no_database_ids_in_html(self):
        patterns = (
            r"employee_id=",
            r"version_id=",
            r"/web/image/hr\.employee",
            r"/hr\.version/",
            r"data-employee-id",
            r"data-res-id",
        )
        for page, text in self._page_texts():
            for pattern in patterns:
                with self.subTest(page=page, pattern=pattern):
                    self.assertIsNone(re.search(pattern, text), pattern)
            with self.subTest(page=page, pattern="login"):
                self.assertNotIn("hpe_emp_a", text)

    def test_dashboard_shows_nothing_sensitive(self):
        response = self._hpe_get_page("/my/ess")
        self.assertEqual(response.status_code, 200)
        text = self._hpe_text(response)
        for key, marker in self.HPE_MARKERS.items():
            with self.subTest(key=key):
                self.assertNotIn(marker, text, marker)
        for amount in ("5,233", "5233", "7,311", "9,477"):
            with self.subTest(amount=amount):
                self.assertNotIn(amount, text, amount)
        for key, value in self.HPE_DATE_MARKERS.items():
            for form in (
                format_date(self.env, value),
                value.isoformat(),
                value.strftime("%d/%m/%Y"),
            ):
                with self.subTest(key=key, form=form):
                    self.assertNotIn(form, response.text, form)


@tagged("post_install", "-at_install", "hpe_security")
class TestWageExposure(HpeProfileHttpCommon):
    PAGES = ALL_PAGES

    @contextmanager
    def _capture_logs(self):
        records = []

        class Handler(logging.Handler):
            def emit(self, record):
                records.append(record.getMessage())

        handler = Handler()
        loggers = (
            logging.getLogger(),
            logging.getLogger("odoo"),
            logging.getLogger("werkzeug"),
        )
        for logger in loggers:
            logger.addHandler(handler)
        try:
            yield records
        finally:
            for logger in loggers:
                logger.removeHandler(handler)

    def test_wage_absent_everywhere_by_default(self):
        self._hpe_set_show_wage(self.company_a, False)
        for accept in ("text/html", "application/json"):
            for page in self.PAGES:
                with self.subTest(page=page, accept=accept):
                    response = self._hpe_get_page(page, headers={"Accept": accept})
                    self.assertEqual(response.status_code, 200)
                    self.assertIn("text/html", response.headers.get("Content-Type", ""))
                    self.assertNotIn("wage", response.text.lower())
                    text = self._hpe_text(response)
                    for amount in ("5,233", "5233", "7,311", "9,477"):
                        self.assertNotIn(amount, text, amount)

    def test_wage_only_on_contract_page_when_on(self):
        self._hpe_set_show_wage(self.company_a, True)
        page = "/my/ess/contract"
        response = self._hpe_get_page(page)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.text.count("5,233.00"), 1)
        self.assertNotIn("7,311", response.text)
        self.assertNotIn("9,477", response.text)
        for other in ("/my/ess", "/my/ess/profile", "/my/ess/department"):
            with self.subTest(page=other):
                response = self._hpe_get_page(other)
                self.assertEqual(response.status_code, 200)
                self.assertNotIn("5,233", response.text)
                self.assertNotIn("wage", response.text.lower())

    def test_company_b_unaffected(self):
        self.employee_c.sudo().write({"wage": 5233.0})
        self._hpe_set_show_wage(self.company_a, True)
        response = self._hpe_get_page("/my/ess/contract", login="hpe_emp_c")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("5,233", response.text)
        self.assertNotIn("wage", response.text.lower())
        self._hpe_set_show_wage(self.company_a, False)
        self._hpe_set_show_wage(self.company_b, True)
        response = self._hpe_get_page("/my/ess/contract")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("5,233", response.text)
        self.assertNotIn("wage", response.text.lower())
        response = self._hpe_get_page("/my/ess/contract", login="hpe_emp_c")
        self.assertEqual(response.status_code, 200)
        self.assertIn("5,233", response.text)

    def test_wage_not_in_my_home_or_counters(self):
        self._hpe_set_show_wage(self.company_a, True)
        self._hpe_login("hpe_emp_a")
        response = self.url_open("/my", allow_redirects=False)
        self.assertEqual(response.status_code, 200)
        text = self._hpe_text(response)
        for amount in ("5,233", "5233", "7,311", "9,477"):
            self.assertNotIn(amount, text, amount)
        payload = {
            "jsonrpc": "2.0",
            "method": "call",
            "params": {"counters": []},
            "id": 1,
        }
        response = self.url_open("/my/counters", json=payload, allow_redirects=False)
        self.assertEqual(response.status_code, 200)
        for amount in ("5,233", "5233", "7,311", "9,477"):
            self.assertNotIn(amount, response.text, amount)
        self.assertNotIn("wage", response.text.lower())
        self.assertIn('"result"', response.text)

    def test_csrf_token_is_not_taken_for_a_wage(self):
        """A token with "5233" in it once failed the CI. A wage is still found."""
        token = f"{'5233' * 10}o1829677399"
        with patch.object(Request, "csrf_token", lambda *args, **kwargs: token):
            response = self._hpe_get_page("/my/ess")
        self.assertIn(token, response.text)
        self.assertNotIn("5233", self._hpe_text(response))
        page = SimpleNamespace(text=f'csrf_token: "{token}" <span>5233.00</span>')
        self.assertIn("5233.00", self._hpe_text(page))

    def test_rpc_wage_read_denied(self):
        self._hpe_set_show_wage(self.company_a, True)
        self.assertCallKwDenied(
            "hpe_emp_a",
            "hr.version",
            "read",
            [[self.current_version.id], ["wage"]],
        )
        self.assertCallKwDenied(
            "hpe_emp_a",
            "hr.employee",
            "read",
            [[self.employee_a.id], ["contract_wage"]],
        )
        self.assertCallKwDenied(
            "hpe_emp_a",
            "hr.version",
            "search_read",
            [[["wage", ">", 0]], ["wage"]],
        )

    def test_wage_not_in_logs(self):
        self._hpe_set_show_wage(self.company_a, True)
        self._hpe_login("hpe_emp_a")
        with self._capture_logs() as records:
            for page in self.PAGES:
                response = self.url_open(page, allow_redirects=False)
                self.assertEqual(response.status_code, 200)
                if page.endswith("/contract"):
                    self.assertIn("5,233.00", response.text)
        for message in records:
            self.assertNotIn("5,233", message)
            self.assertNotIn("5233", message)

    def test_setting_change_takes_effect_without_login(self):
        self._hpe_login("hpe_emp_a")
        self._hpe_set_show_wage(self.company_a, True)
        response = self.url_open("/my/ess/contract", allow_redirects=False)
        self.assertEqual(response.status_code, 200)
        self.assertIn("5,233.00", response.text)
        self._hpe_set_show_wage(self.company_a, False)
        response = self.url_open("/my/ess/contract", allow_redirects=False)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("5,233", response.text)
        self.assertNotIn("wage", response.text.lower())


@tagged("post_install", "-at_install", "hpe_security")
class TestRpcSelfRead(HpeProfileHttpCommon):
    FIELDS = (
        "pin",
        "barcode",
        "additional_note",
        "private_street",
        "private_street2",
        "private_city",
        "private_zip",
        "private_state_id",
        "private_country_id",
        "private_phone",
        "private_email",
        "emergency_contact",
        "emergency_phone",
        "km_home_work",
        "visa_expire",
        "bank_account_ids",
        "employee_bank_account_ids",
        "category_ids",
        "work_email",
        "job_title",
        "work_location_id",
    )

    def _call_own_user(self, method, args, login="hpe_emp_a"):
        self._hpe_login(login)
        with mute_logger("odoo.http"):
            return self.make_jsonrpc_request(
                f"/web/dataset/call_kw/res.users/{method}",
                {
                    "model": "res.users",
                    "method": method,
                    "args": args,
                    "kwargs": {},
                },
            )

    def _read_own_user(self, fields):
        return self._call_own_user("read", [[self.user_a.id], list(fields)])

    def _assert_own_user_access_error(self, method, args, login="hpe_emp_a"):
        self._hpe_login(login)
        with mute_logger("odoo.http"), self.assertRaises(JsonRpcException) as caught:
            self.make_jsonrpc_request(
                f"/web/dataset/call_kw/res.users/{method}",
                {
                    "model": "res.users",
                    "method": method,
                    "args": args,
                    "kwargs": {},
                },
            )
        self.assertEqual(str(caught.exception), "odoo.exceptions.AccessError")

    def test_sensitive_fields_not_returned(self):
        markers = {
            "pin": self.HPE_MARKERS["pin"],
            "barcode": self.HPE_MARKERS["barcode"],
            "additional_note": self.HPE_MARKERS["additional_note"],
            "private_street": self.HPE_MARKERS["private_street"],
            "private_street2": self.HPE_MARKERS["private_street2"],
            "private_city": self.HPE_MARKERS["private_city"],
            "private_zip": self.HPE_MARKERS["private_zip"],
            "private_phone": self.HPE_MARKERS["private_phone"],
            "private_email": self.HPE_MARKERS["private_email"],
            "emergency_contact": self.HPE_MARKERS["emergency_contact"],
            "emergency_phone": self.HPE_MARKERS["emergency_phone"],
            "km_home_work": "8731",
            "visa_expire": self.HPE_DATE_MARKERS["visa_expire"].isoformat(),
        }
        users = self.env["res.users"]
        self._hpe_login("hpe_emp_a")
        for field in self.FIELDS:
            with self.subTest(field=field):
                with mute_logger("odoo.http"):
                    try:
                        result = self.make_jsonrpc_request(
                            "/web/dataset/call_kw/res.users/read",
                            {
                                "model": "res.users",
                                "method": "read",
                                "args": [[self.user_a.id], [field]],
                                "kwargs": {},
                            },
                        )
                    except JsonRpcException as exc:
                        self.assertEqual(str(exc), "odoo.exceptions.AccessError")
                        continue
                model_field = users._fields.get(field)
                self.assertFalse(
                    model_field and model_field.groups,
                    f"{field} is limited to a group and must be refused",
                )
                self.assertIsInstance(result, list)
                text = json.dumps(result)
                marker = markers.get(field)
                if marker is not None:
                    self.assertNotIn(marker, text, marker)

    def test_grouped_self_readable_fields_refused(self):
        users = self.env["res.users"]
        grouped = sorted(
            {
                name
                for name in users.SELF_READABLE_FIELDS
                if name in users._fields and users._fields[name].groups
            }
        )
        self.assertTrue(grouped)
        self._hpe_login("hpe_emp_a")
        for field in grouped:
            with self.subTest(field=field):
                self._assert_own_user_access_error("read", [[self.user_a.id], [field]])

    def test_pin_refused_by_rpc_reads_and_search(self):
        marker = self.HPE_MARKERS["pin"]
        calls = (
            ("read", "read", [[self.user_a.id], ["pin"]]),
            (
                "search_read",
                "search_read",
                [[["id", "=", self.user_a.id]], ["pin"]],
            ),
            (
                "web_read",
                "web_read",
                [[self.user_a.id], {"pin": {}}],
            ),
            (
                "search_domain",
                "search",
                [[["pin", "=", marker]]],
            ),
            (
                "search_read_domain",
                "search_read",
                [[["pin", "=", marker]], ["id"]],
            ),
        )
        self._hpe_login("hpe_emp_a")
        for label, method, args in calls:
            with self.subTest(call=label):
                self._assert_own_user_access_error(method, args)

    def test_internal_user_reads_own_private_fields(self):
        self.env["hr.employee"].create(
            {
                "name": "HPE Internal Person",
                "user_id": self.user_internal_plain.id,
                "company_id": self.company_a.id,
                "private_street": self.HPE_MARKERS["private_street"],
                "private_city": self.HPE_MARKERS["private_city"],
                "private_email": self.HPE_MARKERS["private_email"],
            }
        )
        fields = ["private_street", "private_city", "private_email"]
        result = self._call_own_user(
            "read",
            [[self.user_internal_plain.id], fields],
            login="hpe_plain",
        )
        text = json.dumps(result)
        for field in fields:
            with self.subTest(field=field):
                self.assertIn(self.HPE_MARKERS[field], text)

    def test_no_other_user_read(self):
        self._hpe_login("hpe_emp_a")
        with mute_logger("odoo.http"):
            try:
                result = self.make_jsonrpc_request(
                    "/web/dataset/call_kw/res.users/read",
                    {
                        "model": "res.users",
                        "method": "read",
                        "args": [[self.user_b.id], ["name"]],
                        "kwargs": {},
                    },
                )
            except JsonRpcException as exc:
                self.assertEqual(str(exc), "odoo.exceptions.AccessError")
                return
        self.assertFalse(result)

    def test_employee_ids_not_followed(self):
        self._hpe_login("hpe_emp_a")
        with mute_logger("odoo.http"):
            try:
                result = self.make_jsonrpc_request(
                    "/web/dataset/call_kw/res.users/read",
                    {
                        "model": "res.users",
                        "method": "read",
                        "args": [
                            [self.user_a.id],
                            [
                                "employee_id",
                                "employee_ids",
                                "employee_resource_calendar_id",
                                "work_contact_id",
                            ],
                        ],
                        "kwargs": {},
                    },
                )
            except JsonRpcException as exc:
                self.assertEqual(str(exc), "odoo.exceptions.AccessError")
                return
        text = json.dumps(result)
        for key, marker in self.HPE_MARKERS.items():
            with self.subTest(key=key):
                self.assertNotIn(marker, text, marker)


@tagged("post_install", "-at_install", "hpe_security")
class TestSudoInventory(HpeProfileHttpCommon):
    SOURCE_FILES = (
        "models/hr_employee.py",
        "models/hr_employee_profile.py",
        "models/hr_work_location.py",
        "models/resource_calendar.py",
        "controllers/portal.py",
        "controllers/profile.py",
        "controllers/account_guard.py",
        "controllers/web.py",
        "tools/profile.py",
    )
    EXPECTED = {
        ("models/hr_employee.py", "_hpe_get_portal_employee"),
        ("models/hr_employee.py", "_hpe_today"),
        ("models/hr_employee.py", "_hpe_portal_header_values"),
        ("models/hr_employee.py", "_hpe_user_is_employee"),
        ("models/hr_employee.py", "_hpe_account_header_values"),
        ("models/hr_employee_profile.py", "_hpe_profile_values"),
        ("models/hr_employee_profile.py", "_hpe_contract_values"),
        ("models/hr_employee_profile.py", "_hpe_contract_sheet_values"),
        ("models/hr_employee_profile.py", "_hpe_contract_logo"),
        ("models/hr_employee_profile.py", "_hpe_contract_pdf"),
        ("models/hr_employee_profile.py", "_hpe_department_values"),
        ("controllers/account_guard.py", "_hpe_partner_is_employee_contact"),
    }

    @classmethod
    def _addon_root(cls):
        return Path(__file__).resolve().parents[1]

    def _sudo_calls(self, relative_path):
        tree = ast.parse((self._addon_root() / relative_path).read_text())

        class Visitor(ast.NodeVisitor):
            def __init__(self):
                self.functions = []
                self.calls = []

            def visit_FunctionDef(self, node):
                self.functions.append(node.name)
                self.generic_visit(node)
                self.functions.pop()

            def visit_Call(self, node):
                if isinstance(node.func, ast.Attribute) and node.func.attr == "sudo":
                    enclosing = self.functions[-1] if self.functions else None
                    self.calls.append((relative_path, enclosing, node.lineno))
                self.generic_visit(node)

        visitor = Visitor()
        visitor.visit(tree)
        return visitor.calls

    def _sudo_lines(self, relative_path):
        path = self._addon_root() / relative_path
        return path.read_text().splitlines()

    def test_every_sudo_has_comment(self):
        for relative_path in self.SOURCE_FILES:
            lines = self._sudo_lines(relative_path)
            for lineno, line in enumerate(lines, start=1):
                if "sudo(" not in line:
                    continue
                with self.subTest(file=relative_path, line=lineno):
                    same = line.split("# sudo:", 1)
                    has_same = len(same) == 2 and same[1].strip()
                    above = lines[lineno - 2] if lineno >= 2 else ""
                    has_above = (
                        "# sudo:" in above and above.split("# sudo:", 1)[1].strip()
                    )
                    self.assertTrue(
                        has_same or has_above,
                        f"{relative_path}:{lineno} lacks a # sudo: comment",
                    )

    def test_sudo_only_in_inventory_functions(self):
        actual = set()
        for relative_path in self.SOURCE_FILES:
            for path, function, _lineno in self._sudo_calls(relative_path):
                actual.add((path, function))
        self.assertEqual(actual, self.EXPECTED)

    def test_no_sudo_in_templates(self):
        template = (
            self._addon_root() / "views/portal_profile_templates.xml"
        ).read_text()
        self.assertNotIn("sudo", template.lower())


@tagged("post_install", "-at_install", "hpe_security")
class TestHostileValues(HpeProfileHttpCommon):
    HOSTILE = '<script>alert(1)</script>"><img src=x onerror=alert(1)>'

    def _assert_escaped(self, field, response):
        with self.subTest(field=field):
            self.assertEqual(response.status_code, 200)
            self.assertNotIn("<script>alert(1)", response.text)
            self.assertNotIn("<img src=x onerror", response.text)
            self.assertNotIn(self.HOSTILE, response.text)
            document = html.fromstring(response.text)
            self.assertFalse(document.xpath("//script[contains(text(), 'alert(1)')]"))
            self.assertFalse(document.xpath("//img[@onerror]"))
            self.assertIn("&lt;script&gt;alert(1)", response.text)

    def _check_hostile(self, field, path, record, values):
        original = {name: record[name] for name in values}
        record.sudo().write(values)
        try:
            response = self._hpe_get_page(path)
            self._assert_escaped(field, response)
        finally:
            record.sudo().write(original)

    def test_displayed_values_are_escaped(self):
        self._hpe_login("hpe_emp_a")
        version = self.employee_a.current_version_id
        cases = (
            (
                "employee_name",
                "/my/ess/profile",
                self.employee_a,
                {"name": self.HOSTILE},
            ),
            (
                "job_title",
                "/my/ess/profile",
                version,
                {"job_title": self.HOSTILE},
            ),
            (
                "company_name",
                "/my/ess/profile",
                self.company_a,
                {"name": self.HOSTILE},
            ),
            (
                "work_email",
                "/my/ess/profile",
                self.employee_a,
                {"work_email": self.HOSTILE},
            ),
            (
                "work_phone",
                "/my/ess/profile",
                self.employee_a,
                {"work_phone": self.HOSTILE},
            ),
            (
                "mobile_phone",
                "/my/ess/profile",
                self.employee_a,
                {"mobile_phone": self.HOSTILE},
            ),
            (
                "department_name",
                "/my/ess/profile",
                self.dept_sales,
                {"name": self.HOSTILE},
            ),
            (
                "department_manager",
                "/my/ess/department",
                self.manager,
                {"name": self.HOSTILE},
            ),
            (
                "colleague_name",
                "/my/ess/department",
                self.colleague,
                {"name": self.HOSTILE},
            ),
            (
                "colleague_job_title",
                "/my/ess/department",
                self.colleague.current_version_id,
                {"job_title": self.HOSTILE},
            ),
            (
                "line_manager",
                "/my/ess/contract",
                self.manager,
                {"name": self.HOSTILE},
            ),
            (
                "work_location_name",
                "/my/ess/contract",
                self.location,
                {"name": self.HOSTILE},
            ),
            (
                "schedule_name",
                "/my/ess/contract",
                self.calendar,
                {"name": self.HOSTILE, "schedule_type": "flexible"},
            ),
            (
                "contract_type_name",
                "/my/ess/contract",
                self.contract_type,
                {"name": self.HOSTILE},
            ),
        )
        for field, path, record, values in cases:
            with self.subTest(field=field):
                self._check_hostile(field, path, record, values)

    def test_unknown_notice_not_echoed(self):
        self._hpe_login("hpe_emp_a")
        response = self.url_open(
            "/my/ess/profile?hpe_notice=%3Cscript%3Ex%3C%2Fscript%3E",
            allow_redirects=False,
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("<script>x</script>", response.text)
        self.assertNotIn("&lt;script&gt;x", response.text)
        self.assertNotIn("script&gt;x", response.text)
        document = html.fromstring(response.text)
        self.assertFalse(
            document.xpath(
                "//*[contains(concat(' ', normalize-space(@class), ' '), "
                "' o_hpe_notice ')]"
            )
        )

    def test_known_notice_is_fixed_text(self):
        self._hpe_login("hpe_emp_a")
        response = self.url_open(
            "/my/ess/profile?hpe_notice=contact_managed",
            allow_redirects=False,
        )
        self.assertEqual(response.status_code, 200)
        document = html.fromstring(response.text)
        notices = document.xpath(
            "//*[contains(concat(' ', normalize-space(@class), ' '), ' o_hpe_notice ')]"
        )
        self.assertEqual(len(notices), 1)
        self.assertEqual(
            notices[0].text_content().strip(),
            "Your contact details are managed by HR. Please contact HR to change them.",
        )
