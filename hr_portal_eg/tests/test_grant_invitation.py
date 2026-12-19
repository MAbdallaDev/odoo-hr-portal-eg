from unittest.mock import patch

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import new_test_user, tagged

from odoo.addons.auth_signup.models.res_users import ResUsers

from .common_access import HpeAccessCommon


@tagged("post_install", "-at_install", "hpe_security")
class TestGrantInvitation(HpeAccessCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_access_setup()

    def _linked_user(self, login, logged=False):
        user = new_test_user(
            self.env,
            login=login,
            groups="base.group_portal",
            company_id=self.company_a.id,
            company_ids=[Command.set(self.company_a.ids)],
        )
        if logged:
            self.env["res.users.log"].with_user(user).sudo().create({})
            user.invalidate_recordset()
        employee = self._hpe_make_employee("Invitation Person", login)
        employee.sudo().write({"user_id": user.id})
        employee.invalidate_recordset()
        return employee, user

    def test_invitation_requested_once(self):
        employee = self._hpe_make_employee("Invitation New", "invite.new@example.com")
        with patch.object(
            ResUsers, "_action_reset_password", autospec=True, return_value=None
        ) as reset:
            result = self._hpe_grant(self.user_officer, employee, send_invitation=True)

        self.assertEqual(
            result,
            {"created": True, "invited": True, "invitation_failed": False},
        )
        self.assertEqual(reset.call_count, 1)

    def test_no_invitation_when_option_off(self):
        employee = self._hpe_make_employee("Invitation Off", "invite.off@example.com")
        with patch.object(
            ResUsers, "_action_reset_password", autospec=True, return_value=None
        ) as reset:
            result = self._hpe_grant(self.user_officer, employee, send_invitation=False)

        self.assertFalse(result["invited"])
        self.assertFalse(result["invitation_failed"])
        self.assertEqual(reset.call_count, 0)

    def test_no_invitation_for_active_existing_user(self):
        employee, user = self._linked_user("active.invite@example.com", logged=True)
        self.assertEqual(user.state, "active")
        with patch.object(
            ResUsers, "_action_reset_password", autospec=True, return_value=None
        ) as reset:
            result = self._hpe_grant(self.user_officer, employee, send_invitation=True)

        self.assertFalse(result["created"])
        self.assertFalse(result["invited"])
        self.assertEqual(reset.call_count, 0)

    def test_invitation_for_never_logged_user(self):
        employee, user = self._linked_user("never.logged@example.com", logged=False)
        self.assertEqual(user.state, "new")
        with patch.object(
            ResUsers, "_action_reset_password", autospec=True, return_value=None
        ) as reset:
            result = self._hpe_grant(self.user_officer, employee, send_invitation=True)

        self.assertFalse(result["created"])
        self.assertTrue(result["invited"])
        self.assertFalse(result["invitation_failed"])
        self.assertEqual(reset.call_count, 1)

    def test_mail_failure_keeps_grant(self):
        email = "mail.failure@example.com"
        employee = self._hpe_make_employee("Mail Failure", email)
        with (
            self.assertLogs(
                "odoo.addons.hr_portal_eg.models.hr_employee_access",
                level="INFO",
            ) as logs,
            patch.object(
                ResUsers,
                "_action_reset_password",
                autospec=True,
                side_effect=UserError("mail server down"),
            ),
        ):
            result = self._hpe_grant(self.user_officer, employee, send_invitation=True)

        employee.invalidate_recordset()
        self.assertTrue(result["created"])
        self.assertFalse(result["invited"])
        self.assertTrue(result["invitation_failed"])
        self.assertTrue(employee.hpe_portal_enabled)
        self.assertTrue(employee.user_id)
        self.assertIn(
            self.env.ref("hr_portal_eg.group_hpe_employee"),
            employee.user_id.group_ids,
        )
        self.assertNotIn(email, "\n".join(logs.output))

    def test_no_reset_password_on_create(self):
        employee = self._hpe_make_employee("No Auto Mail", "no.auto.mail@example.com")
        mail_count = self.env["mail.mail"].search_count([])

        result = self._hpe_grant(self.user_officer, employee, send_invitation=False)

        self.assertTrue(result["created"])
        self.assertEqual(self.env["mail.mail"].search_count([]), mail_count)
