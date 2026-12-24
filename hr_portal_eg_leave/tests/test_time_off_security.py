"""Security suite of the time off pages (S-04 to S-06, S-13)."""

from odoo.tests import tagged

from .common import HpeLeaveHttpCommon
from .test_time_off_controller import PAGE, HpeTimeOffPageMixin

NO_ACCESS = (
    "Your account does not have access to Employee Self-Service. Please contact HR."
)
PREVIEW = f"{PAGE}/preview"
# Every route of the addon; {id} is a request of employee A.
GET_ROUTES = (PAGE, f"{PAGE}/new", f"{PAGE}/authorization", f"{PAGE}/{{id}}")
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
                    self.url_open(
                        route.format(id=self.pending.id), allow_redirects=False
                    )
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
                found[method].add(rule.rule.replace("<int:leave_id>", "{id}"))
        self.assertEqual(found, {"GET": set(GET_ROUTES), "POST": set(POST_ROUTES)})

    def test_anonymous_redirected_to_login(self):
        for route in GET_ROUTES:
            with self.subTest(route=route):
                self.assertRedirectsToLogin(route.format(id=self.pending.id))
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
