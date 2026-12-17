from odoo.tests import tagged

from odoo.addons.hr_portal_eg.tests.common import HpeHttpCommon


@tagged("post_install", "-at_install", "hpe_security")
class TestCommonBase(HpeHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()

    def test_fixtures_exist(self):
        self.assertNotEqual(self.company_a, self.company_b)
        for user, login, employee, company in (
            (self.user_a, "hpe_emp_a", self.employee_a, self.company_a),
            (self.user_b, "hpe_emp_b", self.employee_b, self.company_a),
            (self.user_c, "hpe_emp_c", self.employee_c, self.company_b),
        ):
            with self.subTest(login=login):
                self.assertEqual(user.login, login)
                self.assertTrue(user._is_portal())
                self.assertTrue(user.has_group("hr_portal_eg.group_hpe_employee"))
                self.assertEqual(user.company_id, company)
                self.assertEqual(employee.user_id, user)
                self.assertEqual(employee.company_id, company)
                self.assertTrue(employee.hpe_portal_enabled)
                resolved = self._hpe_env_as(user)["hr.employee"]
                self.assertEqual(resolved._hpe_get_portal_employee().id, employee.id)

        self.assertEqual(self.user_customer.login, "hpe_customer")
        self.assertTrue(self.user_customer._is_portal())
        self.assertFalse(self.user_customer.employee_ids)
        self.assertEqual(self.user_officer.login, "hpe_officer")
        self.assertTrue(self.user_officer.has_group("hr_portal_eg.group_hpe_officer"))
        self.assertEqual(self.user_manager.login, "hpe_manager")
        self.assertTrue(self.user_manager.has_group("hr_portal_eg.group_hpe_manager"))
        self.assertEqual(self.user_internal_plain.login, "hpe_plain")
        self.assertTrue(self.user_internal_plain._is_internal())
        self.assertFalse(self.user_internal_plain.has_group("hr.group_hr_user"))

    def test_setup_idempotent(self):
        def snapshot():
            users = self.env["res.users"].search([("login", "=like", "hpe\\_%")])
            companies = self.env["res.company"].search([("name", "=like", "HPE %")])
            return users, companies, type(self).employee_a

        before = snapshot()

        type(self)._hpe_setup_base()

        self.assertEqual(snapshot(), before)

    def test_login_helper_roundtrip(self):
        self._hpe_login("hpe_emp_a")

        home = self.url_open("/my", allow_redirects=False)
        self.assertEqual(home.status_code, 200)
        response = self.url_open("/my/ess", allow_redirects=False)
        self.assertEqual(response.status_code, 200)

    def test_assert_not_found_helper(self):
        self._hpe_login("hpe_emp_a")

        self.assertHpeNotFound("/my/hpe-no-such-page")
        self.assertHpeNotFound("/my/hpe-no-such-page", method="POST", data={"a": "1"})
        # The helper must fail for a page that exists.
        with self.assertRaises(AssertionError):
            self.assertHpeNotFound("/my")

    def test_assert_redirects_to_login_helper(self):
        self._hpe_login("hpe_emp_a")

        # The helper asks anonymously, whoever was logged in before.
        self.assertRedirectsToLogin("/my")
        with self.assertRaises(AssertionError):
            self.assertRedirectsToLogin("/web/login")

    def test_assert_call_kw_denied_helper(self):
        self.assertCallKwDenied("hpe_customer", "hr.employee", "search_read", [[]])
        # The helper must fail when the call is allowed.
        with self.assertRaises(AssertionError):
            self.assertCallKwDenied("hpe_officer", "hr.employee", "search_read", [[]])
