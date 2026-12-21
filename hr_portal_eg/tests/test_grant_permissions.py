from odoo.exceptions import AccessError
from odoo.tests import tagged

from .common_access import HpeAccessHttpCommon


@tagged("post_install", "-at_install", "hpe_security")
class TestGrantPermissions(HpeAccessHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_access_setup()

    def _snapshot(self):
        group = self.env.ref("hr_portal_eg.group_hpe_employee")
        users = self.env["res.users"].with_context(active_test=False).search_count([])
        members = (
            self.env["res.users"]
            .with_context(active_test=False)
            .search_count([("group_ids", "in", group.ids)])
        )
        flags = (
            self.env["hr.employee"]
            .with_context(active_test=False)
            .search_count([("hpe_portal_enabled", "=", True)])
        )
        return users, members, flags

    def _assert_refused_without_change(self, user, employee, call):
        before = self._snapshot()
        with self.subTest(user=user.login, call=call):
            with self.assertRaises(AccessError):
                if call == "action":
                    employee.with_user(user).action_hpe_grant_portal_access()
                else:
                    employee.with_user(user)._hpe_grant_portal_access()
            self.assertEqual(self._snapshot(), before)

    def test_grant_denied_for_non_officers(self):
        for user in (
            self.user_a,
            self.user_customer,
            self.user_internal_plain,
            self.user_noof,
        ):
            self._assert_refused_without_change(user, self.employee_b, "action")
            self._assert_refused_without_change(user, self.employee_b, "core")

    def test_other_company_officer_denied(self):
        self._assert_refused_without_change(self.officer_b, self.employee_a, "core")

    def test_rpc_grant_denied_for_employee(self):
        self.assertCallKwDenied(
            "hpe_emp_a",
            "hr.employee",
            "action_hpe_grant_portal_access",
            [[self.employee_b.id]],
        )

    def test_private_core_not_callable_by_rpc(self):
        self.assertCallKwDenied(
            "hpe_officer",
            "hr.employee",
            "_hpe_grant_portal_access",
            [[self.employee_b.id]],
        )

    def test_officer_allowed(self):
        action = self.employee_b.with_user(
            self.user_officer
        ).action_hpe_grant_portal_access()
        self.assertEqual(action["res_model"], "hr.portal.access.wizard")
        self.assertEqual(action["context"]["default_employee_id"], self.employee_b.id)

        result = self.employee_a.with_user(self.user_officer)._hpe_grant_portal_access(
            send_invitation=False
        )
        self.assertFalse(result["created"])

    def test_manager_allowed(self):
        action = self.employee_b.with_user(
            self.user_manager
        ).action_hpe_grant_portal_access()
        self.assertEqual(action["res_model"], "hr.portal.access.wizard")
        self.assertEqual(action["context"]["default_employee_id"], self.employee_b.id)

        result = self.employee_a.with_user(self.user_manager)._hpe_grant_portal_access(
            send_invitation=False
        )
        self.assertFalse(result["created"])
