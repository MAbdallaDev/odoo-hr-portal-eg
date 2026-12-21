from unittest.mock import patch

from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests import new_test_user, tagged

from odoo.addons.auth_signup.models.res_users import ResUsers

from .common_access import HpeAccessCommon

SOFT_RELOAD = {"type": "ir.actions.client", "tag": "soft_reload"}


@tagged("post_install", "-at_install", "hpe_security")
class TestGrantWizard(HpeAccessCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_access_setup()

    def _wizard(self, employee, user=None, **vals):
        user = user or self.user_officer
        return (
            self.env["hr.portal.access.wizard"]
            .with_user(user)
            .create({"employee_id": employee.id, **vals})
        )

    def _notification(self, message):
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "type": "success",
                "message": message,
                "sticky": False,
                "next": SOFT_RELOAD,
            },
        }

    def test_action_opens_wizard(self):
        action = self.employee_a.with_user(
            self.user_officer
        ).action_hpe_grant_portal_access()

        self.assertEqual(action["type"], "ir.actions.act_window")
        self.assertEqual(action["res_model"], "hr.portal.access.wizard")
        self.assertEqual(action["view_mode"], "form")
        self.assertEqual(action["target"], "new")
        self.assertEqual(action["context"]["default_employee_id"], self.employee_a.id)

    def test_login_prefilled_normalised(self):
        employee = self._hpe_make_employee("Normalised Login", "Mixed.Case@Example.com")

        wizard = self._wizard(employee)

        self.assertEqual(wizard.login, "mixed.case@example.com")

    def test_login_of_linked_user_shown(self):
        user = new_test_user(
            self.env,
            login="linked.login@example.com",
            groups="base.group_portal",
            company_id=self.company_a.id,
            company_ids=[Command.set(self.company_a.ids)],
        )
        employee = self._hpe_make_employee("Linked Login", "linked.login@example.com")
        employee.sudo().write({"user_id": user.id})

        wizard = self._wizard(employee)

        self.assertEqual(wizard.user_id, user)
        self.assertEqual(wizard.login, user.login)

    def test_wizard_grant_new_user(self):
        employee = self._hpe_make_employee("Wizard Grant", "wizard.grant@example.com")
        wizard = self._wizard(employee, send_invitation=False)

        result = wizard.action_grant()

        employee.invalidate_recordset()
        self.assertTrue(employee.hpe_portal_enabled)
        self.assertTrue(employee.user_id)
        self.assertEqual(employee.user_id.login, "wizard.grant@example.com")
        self.assertEqual(
            result,
            self._notification("Portal access granted to Wizard Grant."),
        )

    def test_wizard_notification(self):
        employee = self._hpe_make_employee("Notify Plain", "notify.plain@example.com")
        wizard = self._wizard(employee, send_invitation=False)
        result = wizard.action_grant()
        self.assertEqual(
            result,
            self._notification("Portal access granted to Notify Plain."),
        )

        employee = self._hpe_make_employee(
            "Notify Invited", "notify.invited@example.com"
        )
        wizard = self._wizard(employee, send_invitation=True)
        with patch.object(
            ResUsers, "_action_reset_password", autospec=True, return_value=None
        ):
            result = wizard.action_grant()
        self.assertEqual(
            result,
            self._notification(
                "Portal access granted to Notify Invited. An invitation email was sent."
            ),
        )

        employee = self._hpe_make_employee("Notify Failed", "notify.failed@example.com")
        wizard = self._wizard(employee, send_invitation=True)
        with patch.object(
            ResUsers,
            "_action_reset_password",
            autospec=True,
            side_effect=UserError("mail server down"),
        ):
            result = wizard.action_grant()
        self.assertEqual(
            result,
            self._notification(
                "Portal access granted to Notify Failed, "
                "but the invitation email could not be sent."
            ),
        )

    def test_wizard_denied_for_non_officer(self):
        employee = self._hpe_make_employee("Wizard Denied", "wizard.denied@example.com")

        for user in (self.user_a, self.user_noof):
            with self.subTest(user=user.login), self.assertRaises(AccessError):
                self._wizard(employee, user=user)

    def test_wizard_other_company_denied(self):
        with self.assertRaises(AccessError):
            self._wizard(self.employee_a, user=self.officer_b)

    def test_wizard_own_only(self):
        employee = self._hpe_make_employee("Wizard Own", "wizard.own@example.com")
        wizard = self._wizard(employee)
        other_officer = new_test_user(
            self.env,
            login="hpe_officer2",
            groups="base.group_user,hr_portal_eg.group_hpe_officer",
            company_id=self.company_a.id,
            company_ids=[Command.set(self.company_a.ids)],
        )

        with self.assertRaises(AccessError):
            wizard.with_user(other_officer).read(["id"])

    def test_wizard_delete_not_allowed(self):
        employee = self._hpe_make_employee("Wizard Delete", "wizard.delete@example.com")
        wizard = self._wizard(employee)

        with self.assertRaises(AccessError):
            wizard.with_user(self.user_officer).unlink()
