"""Security suite of the time off pages (S-04 to S-06, S-13)."""

import ast
import os
import re
from unittest.mock import patch

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged
from odoo.tools import file_open, file_path, mute_logger

from .common import HpeLeaveHttpCommon
from .test_time_off_controller import PAGE, HpeTimeOffPageMixin

NO_ACCESS = (
    "Your account does not have access to Employee Self-Service. Please contact HR."
)
PREVIEW = f"{PAGE}/preview"
# Every route of the addon; {id} is a request of employee A, {file} its document.
GET_ROUTES = (
    PAGE,
    f"{PAGE}/page/2",
    f"{PAGE}/new",
    f"{PAGE}/authorization",
    f"{PAGE}/{{id}}",
    f"{PAGE}/{{id}}/document/{{file}}",
)
POST_ROUTES = (
    f"{PAGE}/new",
    f"{PAGE}/authorization",
    PREVIEW,
    f"{PAGE}/{{id}}/withdraw",
    f"{PAGE}/{{id}}/cancel",
)


@tagged("post_install", "-at_install", "hpe_security")
class TestTimeOffSecurity(HpeTimeOffPageMixin, HpeLeaveHttpCommon):
    def setUp(self):
        super().setUp()
        # One request that could be withdrawn and one that could be cancelled.
        self.pending = self._own_leave(start=0)
        self.approved = self._own_leave(start=1, state="validate")
        self.all_leaves = self.env["hr.leave"].sudo().search([])
        self.file = self._document(self.pending, self.user_a)

    def _document(self, leave, user, **values):
        """A file that this user put on the request."""
        return (
            self.env["ir.attachment"]
            .with_user(user)
            .sudo()
            .create(
                {
                    "name": "proof.pdf",
                    "raw": b"%PDF-1.4 HPE document",
                    "res_model": "hr.leave",
                    "res_id": leave.id,
                    **values,
                }
            )
        )

    def _url(self, route):
        return route.format(id=self.pending.id, file=self.file.id)

    def _posts(self):
        """Yield (url, data): a POST for every route that would do its work."""
        values = {
            **self._hpe_values(self.type_free, self._hpe_day(3), self._hpe_day(3)),
            "request_hour_from": "9.0",
            "request_hour_to": "11.0",
        }
        for route in POST_ROUTES:
            leave = self.approved if route.endswith("cancel") else self.pending
            yield route.format(id=leave.id), values

    def _assert_nothing_changed(self):
        self.env.invalidate_all()
        self.assertEqual(self.env["hr.leave"].sudo().search([]), self.all_leaves)
        self.assertEqual(
            (self.pending.state, self.approved.state), ("confirm", "validate")
        )

    def _assert_no_access(self):
        """The logged-in user gets no page and changes nothing on any route."""
        for route in GET_ROUTES:
            with self.subTest(route=route):
                self._assert_sent_away(
                    self.url_open(self._url(route), allow_redirects=False)
                )
        for url, data in self._posts():
            with self.subTest(url=url):
                response = self._hpe_post(url, data)
                if url == PREVIEW:
                    self.assertEqual(response.status_code, 403)
                    self.assertEqual(
                        response.json(), {"ok": False, "message": NO_ACCESS}
                    )
                else:
                    self._assert_sent_away(response)
        self._assert_nothing_changed()

    def _assert_sent_away(self, response):
        self.assertEqual(response.status_code, 303)
        self.assertTrue(
            response.headers["Location"].endswith("/my?hpe_notice=no_access")
        )
        self.assertNotIn("HPE", response.text)

    def test_route_lists_are_complete(self):
        """A new route must be added to the lists above, so that it is tested."""
        found = {"GET": set(), "POST": set()}
        for rule in self.env["ir.http"].routing_map().iter_rules():
            if rule.rule.startswith(PAGE):
                self.assertEqual(rule.endpoint.routing["auth"], "user", rule.rule)
                [method] = rule.methods - {"HEAD", "OPTIONS"}
                path = rule.rule.replace("<int:leave_id>", "{id}")
                path = path.replace("<int:page>", "2")
                found[method].add(path.replace("<int:attachment_id>", "{file}"))
        self.assertEqual(found, {"GET": set(GET_ROUTES), "POST": set(POST_ROUTES)})

    def test_anonymous_redirected_to_login(self):
        for route in GET_ROUTES:
            with self.subTest(route=route):
                self.assertRedirectsToLogin(self._url(route))
        self.authenticate(None, None)
        for url, data in self._posts():
            with self.subTest(url=url):
                response = self.url_open(url, data=data, allow_redirects=False)
                self.assertIn(response.status_code, (302, 303))
                self.assertIn("/web/login", response.headers["Location"])
        self._assert_nothing_changed()

    def test_customer_gets_nothing(self):
        self._hpe_login("hpe_customer")
        self._assert_no_access()

    def test_revoked_employee_redirected(self):
        self.employee_a.hpe_portal_enabled = False
        self._hpe_login("hpe_emp_a")
        self._assert_no_access()

    def test_archived_employee_redirected(self):
        self.employee_a.active = False
        self._hpe_login("hpe_emp_a")
        self._assert_no_access()

    # Another employee

    def _assert_all_not_found(self, login, *leaves):
        """The user gets a 404 for these requests on every route."""
        states = [leave.state for leave in leaves]
        self._hpe_login(login)
        for leave in leaves:
            url = f"{PAGE}/{leave.id}"
            with self.subTest(login=login, state=leave.state):
                self.assertHpeNotFound(url)
                self.assertHpeNotFound(f"{url}/document/{self.file.id}")
                for action in ("withdraw", "cancel"):
                    self.assertHpeNotFound(f"{url}/{action}", "POST")
        self.env.invalidate_all()
        self.assertEqual([leave.exists().state for leave in leaves], states)

    def test_employee_a_cannot_open_b_leave(self):
        foreign = [
            self._hpe_make_leave(self.employee_b, self.type_free, day, day, state=state)
            for day, state in (
                (self._hpe_day(0), "confirm"),
                (self._hpe_day(1), "validate"),
            )
        ]
        self._assert_all_not_found("hpe_emp_a", *foreign)

    def test_company_b_employee_cannot_open_company_a_leave(self):
        self._assert_all_not_found("hpe_emp_c", self.pending, self.approved)

    def test_not_found_and_not_owned_are_indistinguishable(self):
        self._hpe_login("hpe_emp_b")
        for method, suffix in (("GET", ""), ("POST", "/withdraw"), ("POST", "/cancel")):
            answers = set()
            for leave_id in (self.pending.id, self.approved.id, 999999999):
                url = f"{PAGE}/{leave_id}{suffix}"
                if method == "POST":
                    response = self._hpe_post(url)
                else:
                    response = self.url_open(url, allow_redirects=False)
                body = re.sub(r'csrf_token: "[^"]*"', "", response.text)
                answers.add((response.status_code, body))
            with self.subTest(method=method, suffix=suffix):
                self.assertEqual(len(answers), 1)
                self.assertEqual(answers.pop()[0], 404)

    # Methods, CSRF and parameters

    def test_post_without_csrf_400_all_post_routes(self):
        self._hpe_login("hpe_emp_a")
        for url, data in self._posts():
            with self.subTest(url=url), mute_logger("odoo.http"):
                response = self.url_open(url, data=data, allow_redirects=False)
                self.assertEqual(response.status_code, 400)
        self._assert_nothing_changed()

    def test_get_routes_change_nothing(self):
        """A GET never does the work of a POST, whatever it carries."""
        self._hpe_login("hpe_emp_a")
        messages = self.env["mail.message"].sudo()
        before = messages.search_count([("model", "=", "hr.leave")])
        for route in GET_ROUTES:
            for url, params in self._posts():
                with self.subTest(route=route, params_of=url):
                    response = self.url_open(
                        self._url(route),
                        params=params,
                        allow_redirects=False,
                    )
                    self.assertEqual(response.status_code, 200)
        for url, params in self._posts():
            if url in GET_ROUTES:
                continue
            with self.subTest(url=url):
                response = self.url_open(url, params=params, allow_redirects=False)
                self.assertIn(response.status_code, (404, 405))
        self._assert_nothing_changed()
        self.assertEqual(messages.search_count([("model", "=", "hr.leave")]), before)

    def test_post_extra_fields_ignored(self):
        """Fields the forms do not have never reach the new request."""
        self._hpe_login("hpe_emp_a")
        extra = {
            "employee_id": self.employee_b.id,
            "employee_ids": self.employee_b.id,
            "user_id": self.user_b.id,
            "company_id": self.company_b.id,
            "state": "validate",
            "number_of_days": "99",
            "date_from": "2020-01-01 08:00:00",
            "private_name": "Extra",
            "notes": "Extra",
            "first_approver_id": self.employee_b.id,
        }
        for url, leave_type in (
            (f"{PAGE}/new", self.type_free),
            (f"{PAGE}/authorization", self.type_hours),
        ):
            with self.subTest(url=url):
                known = self.env["hr.leave"].sudo().search([])
                values = dict(self._posts())[url]
                response = self._hpe_post(url, {**values, **extra})
                self.assertEqual(response.status_code, 303)
                [leave] = self.env["hr.leave"].sudo().search([]) - known
                self.assertEqual(leave.employee_id, self.employee_a)
                self.assertEqual(leave.user_id, self.user_a)
                self.assertEqual(leave.company_id, self.company_a)
                self.assertEqual(leave.holiday_status_id, leave_type)
                self.assertEqual(leave.state, "confirm")
                self.assertLessEqual(leave.number_of_days, 1)
                self.assertEqual(leave.request_date_from, self._hpe_day(3))
                self.assertFalse(leave.first_approver_id)
                self.assertNotIn("Extra", f"{leave.private_name} {leave.notes}")
                leave.unlink()

    # Native access

    def test_call_kw_denied_on_leave_models(self):
        values = {
            "holiday_status_id": self.type_free.id,
            "employee_id": self.employee_a.id,
            "request_date_from": self._hpe_day(3).isoformat(),
            "request_date_to": self._hpe_day(3).isoformat(),
        }
        calls = [
            ("hr.leave", "search_read", [[]]),
            ("hr.leave", "create", [values]),
            ("hr.leave", "read", [self.pending.ids]),
            ("hr.leave", "write", [self.pending.ids, {"state": "validate"}]),
            ("hr.leave", "unlink", [self.pending.ids]),
            ("hr.leave", "action_approve", [self.pending.ids]),
            ("hr.leave.type", "search_read", [[]]),
            ("hr.leave.allocation", "search_read", [[]]),
            ("hr.employee", "_hpe_find_own_leave", [self.employee_a.ids, 1]),
            ("hr.employee", "_hpe_leave_create", [self.employee_a.ids, values]),
            ("hr.employee", "_hpe_leave_cancel", [self.employee_a.ids, 1]),
        ]
        for login in ("hpe_emp_a", "hpe_customer"):
            for model, method, args in calls:
                with self.subTest(login=login, model=model, method=method):
                    self.assertCallKwDenied(login, model, method, args)
        self._assert_nothing_changed()

    def test_own_document_opens(self):
        self._hpe_login("hpe_emp_a")
        page = self.url_open(f"{PAGE}/{self.pending.id}")
        url = f"{PAGE}/{self.pending.id}/document/{self.file.id}"
        self.assertIn(f'href="{url}"', page.text)
        response = self.url_open(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"%PDF-1.4 HPE document")
        for header, value in (
            ("Content-Type", "application/pdf"),
            ("Content-Disposition", "inline; filename*=UTF-8''proof.pdf"),
            ("Cache-Control", "no-store"),
            ("X-Content-Type-Options", "nosniff"),
        ):
            with self.subTest(header=header):
                self.assertEqual(response.headers[header], value)

    def test_other_types_are_saved_not_shown(self):
        self.file.sudo().mimetype = "text/html"
        self._hpe_login("hpe_emp_a")
        response = self.url_open(f"{PAGE}/{self.pending.id}/document/{self.file.id}")
        self.assertEqual(response.headers["Content-Type"], "application/octet-stream")
        self.assertIn("attachment;", response.headers["Content-Disposition"])

    def test_document_only_of_its_own_request(self):
        """A file of HR, of another request or of another record is not found."""
        of_hr = self._document(self.pending, self.user_officer)
        elsewhere = self._document(
            self.pending, self.user_a, res_model="res.partner", res_id=self.pending.id
        )
        self._hpe_login("hpe_emp_a")
        for leave, file_id in (
            (self.pending, of_hr.id),
            (self.pending, elsewhere.id),
            (self.approved, self.file.id),
            (self.pending, 999999999),
        ):
            with self.subTest(leave=leave.id, file=file_id):
                self.assertHpeNotFound(f"{PAGE}/{leave.id}/document/{file_id}")

    def test_attachment_not_downloadable(self):
        """Odoo's own routes never give the document to a portal user."""
        self._hpe_login("hpe_emp_a")
        url, values = next(self._posts())
        content = b"%PDF-1.4\nHPE document text\n"
        self._hpe_post(url, values, {"attachment": ("own.pdf", content)})
        leave = self.env["hr.leave"].sudo().search([]) - self.all_leaves
        file = leave.attachment_ids
        self.assertEqual((leave.employee_id, file.raw), (self.employee_a, content))
        for route in (
            f"/web/content/{file.id}",
            f"/web/content/{file.id}?download=1",
            f"/web/image/{file.id}",
            f"/web/content/hr.leave/{leave.id}/message_main_attachment_id",
        ):
            with self.subTest(route=route):
                response = self.url_open(route, allow_redirects=False)
                self.assertNotIn(b"HPE document text", response.content)
                if "image" not in route:  # Odoo answers with a placeholder there
                    self.assertNotEqual(response.status_code, 200)
        self.assertCallKwDenied(
            "hpe_emp_a", "ir.attachment", "read", [file.ids, ["raw"]]
        )

    def test_no_acl_rows_in_addon(self):
        data = self.env["ir.model.data"].search(
            [
                ("module", "=", "hr_portal_eg_leave"),
                ("model", "in", ("ir.model.access", "ir.rule", "res.groups")),
            ]
        )
        self.assertFalse(data.mapped("complete_name"))
        portal_groups = self.env.ref("base.group_portal") + self.env.ref(
            "hr_portal_eg.group_hpe_employee"
        )
        for model in ("hr.leave", "hr.leave.type", "hr.leave.allocation"):
            access = self.env["ir.model.access"].search(
                [("model_id.model", "=", model), ("group_id", "in", portal_groups.ids)]
            )
            self.assertFalse(access.mapped("name"), model)

    # Error texts

    def test_error_text_is_fixed(self):
        """No route shows the text of a native error."""

        error = ValidationError("Mona secret")

        def fail(*args, **kwargs):
            raise error

        self._hpe_login("hpe_emp_a")
        leave_class = self.registry["hr.leave"]
        with (
            patch.object(leave_class, "create", fail),
            patch.object(leave_class, "new", fail),
            self.assertLogs("odoo.addons.hr_portal_eg_leave", "ERROR"),
        ):
            urls = dict(self._posts())
            preview = self._hpe_post(PREVIEW, urls[PREVIEW])
        self.assertFalse(preview.json()["ok"])
        self.assertNotIn("secret", preview.text)
        with (
            patch.object(leave_class, "create", fail),
            patch.object(leave_class, "_force_cancel", fail),
            patch.object(leave_class, "_action_user_cancel", fail),
        ):
            for url, values in self._posts():
                if url == PREVIEW:
                    continue
                with self.subTest(url=url):
                    response = self._hpe_post(url, values)
                    self.assertNotIn("secret", response.text)
                    if response.status_code == 303:
                        location = response.headers["Location"]
                        self.assertTrue(
                            location.endswith("?hpe_notice=time_off_locked"), location
                        )
                    else:
                        self.assertIn("could not be submitted", response.text)
        self._assert_nothing_changed()


@tagged("post_install", "-at_install", "hpe_security")
class TestSudoInventory(TransactionCase):
    ADDON = "hr_portal_eg_leave"
    # The sudo inventory of plan.md: file -> methods that call sudo().
    INVENTORY = {
        "models/hr_employee.py": {
            "_hpe_offered_leave_types",
            "_hpe_time_off_balances",
            "_hpe_annual_leave_balance",
            "_hpe_pending_leave_count",
            "_hpe_find_own_leave",
            "_hpe_authorization_type",
            "_hpe_time_off_page_values",
            "_hpe_leave_detail_values",
            "_hpe_half_day_hours",
            "_hpe_leave_form_values",
            "_hpe_calendar_on",
            "_hpe_authorization_days_ahead",
            "_hpe_authorization_limits",
            "_hpe_authorization_notice",
            "_hpe_hours_left_today",
            "_hpe_leave_open_from",
            "_hpe_authorization_left",
            "_hpe_leave_check",
            "_hpe_leave_check_document",
            "_hpe_leave_create",
            "_hpe_leave_attach",
        },
        "models/hr_leave.py": {
            "_hpe_attendances",
            "_hpe_before_new_schedule",
            "_cron_hpe_close_unanswered",
        },
        "models/res_company.py": {
            "_check_hpe_annual_leave_type_company",
            "_check_hpe_authorization_type",
        },
    }

    def _sources(self, folder):
        """Relative path -> text of every .py file of a folder of the addon."""
        sources = {}
        for name in sorted(os.listdir(file_path(f"{self.ADDON}/{folder}"))):
            if name.endswith(".py"):
                with file_open(f"{self.ADDON}/{folder}/{name}") as handle:
                    sources[f"{folder}/{name}"] = handle.read()
        return sources

    def _sudo_methods(self, source):
        """Names of the functions whose body calls sudo()."""
        return {
            node.name
            for node in ast.walk(ast.parse(source))
            if isinstance(node, ast.FunctionDef)
            for call in ast.walk(node)
            if isinstance(call, ast.Call)
            and isinstance(call.func, ast.Attribute)
            and call.func.attr == "sudo"
        }

    def test_sudo_inventory_matches(self):
        """The inventory names every method that calls sudo(), and no other."""
        found = {
            path: methods
            for folder in ("models", "controllers")
            for path, source in self._sources(folder).items()
            if (methods := self._sudo_methods(source))
        }
        self.assertEqual(found, self.INVENTORY)

    def test_sudo_calls_are_documented(self):
        for path, source in self._sources("models").items():
            lines = source.splitlines()
            for number, line in enumerate(lines):
                if "sudo(" not in line:
                    continue
                with self.subTest(path=path, line=number + 1):
                    near = "\n".join(lines[max(number - 4, 0) : number + 1])
                    self.assertIn("# sudo:", near)
