from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import new_test_user, tagged

from .common_access import HpeAccessCommon

ARCHIVED_EMPLOYEE = "Archived employees cannot get portal access."
INVALID_LOGIN = "Please enter a valid email address as the login."
LOGIN_USED = (
    "A user with this email already exists but is not linked to this employee. "
    "Ask an administrator to link it on the Settings tab of the employee."
)
USER_ARCHIVED = (
    "The user linked to this employee is archived. "
    "Ask an administrator to restore it first."
)
COMPANY_MISMATCH = "The main company of the user must be the company of the employee."


@tagged("post_install", "-at_install", "hpe_security")
class TestGrant(HpeAccessCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_access_setup()

    def _snapshot(self):
        group = self.env.ref("hr_portal_eg.group_hpe_employee")
        return (
            self.env["res.users"].with_context(active_test=False).search_count([]),
            self.env["res.users"]
            .with_context(active_test=False)
            .search_count([("group_ids", "in", group.ids)]),
            self.env["hr.employee"]
            .with_context(active_test=False)
            .search_count([("hpe_portal_enabled", "=", True)]),
        )

    def _assert_refused(self, employee, message):
        before = self._snapshot()
        employee.invalidate_recordset()
        state_before = (
            employee.user_id.id or False,
            employee.hpe_portal_enabled,
        )

        with self.assertRaises(UserError) as caught:
            self._hpe_grant(self.user_officer, employee, send_invitation=False)

        self.assertEqual(str(caught.exception), message)
        self.assertEqual(self._snapshot(), before)
        employee.invalidate_recordset()
        self.assertEqual(
            (employee.user_id.id or False, employee.hpe_portal_enabled),
            state_before,
        )

    def _grant_new(self, name, email):
        employee = self._hpe_make_employee(name, email)
        result = self._hpe_grant(self.user_officer, employee, send_invitation=False)
        employee.invalidate_recordset()
        return employee, result

    def test_new_user_is_portal(self):
        employee, result = self._grant_new("New Person", "New.Person@Example.com")

        self.assertEqual(
            result,
            {"created": True, "invited": False, "invitation_failed": False},
        )
        user = employee.user_id
        self.assertTrue(user)
        self.assertEqual(user.login, "new.person@example.com")
        self.assertTrue(user._is_portal())
        self.assertFalse(user._is_internal())
        self.assertEqual(user.company_ids, employee.company_id)
        self.assertEqual(
            user.group_ids,
            self.env.ref("base.group_portal")
            + self.env.ref("hr_portal_eg.group_hpe_employee"),
        )
        self.assertEqual(employee.user_id, user)
        self.assertTrue(employee.hpe_portal_enabled)
        self.assertEqual(user.partner_id, employee.work_contact_id)
        self.assertFalse(user.partner_id.parent_id)

    def test_existing_internal_user_kept(self):
        user = new_test_user(
            self.env,
            login="existing.internal@example.com",
            groups="base.group_user,hr.group_hr_user",
            company_id=self.company_a.id,
            company_ids=[Command.set(self.company_a.ids)],
        )
        employee = self._hpe_make_employee(
            "Existing Internal", "existing.internal@example.com"
        )
        employee.sudo().write({"user_id": user.id})
        group = self.env.ref("hr_portal_eg.group_hpe_employee")
        groups_before = set(user.group_ids.ids)

        result = self._hpe_grant(self.user_officer, employee, send_invitation=False)

        employee.invalidate_recordset()
        self.assertFalse(result["created"])
        self.assertEqual(employee.user_id, user)
        self.assertTrue(user._is_internal())
        self.assertEqual(set(user.group_ids.ids), groups_before | {group.id})
        self.assertEqual(
            self.env["res.users"].search_count([("login", "=", user.login)]), 1
        )

    def test_existing_portal_user_kept(self):
        user = new_test_user(
            self.env,
            login="existing.portal@example.com",
            groups="base.group_portal",
            company_id=self.company_a.id,
            company_ids=[Command.set(self.company_a.ids)],
        )
        employee = self._hpe_make_employee(
            "Existing Portal", "existing.portal@example.com"
        )
        employee.sudo().write({"user_id": user.id})
        group = self.env.ref("hr_portal_eg.group_hpe_employee")
        groups_before = set(user.group_ids.ids)

        result = self._hpe_grant(self.user_officer, employee, send_invitation=False)

        employee.invalidate_recordset()
        self.assertFalse(result["created"])
        self.assertEqual(employee.user_id, user)
        self.assertTrue(user._is_portal())
        self.assertEqual(set(user.group_ids.ids), groups_before | {group.id})

    def test_idempotent(self):
        employee, _result = self._grant_new(
            "Idempotent Person", "idempotent@example.com"
        )
        user = employee.user_id
        group = self.env.ref("hr_portal_eg.group_hpe_employee")
        notes_before = employee.message_ids.filtered(
            lambda message: "Portal access granted by" in (message.body or "")
        )
        users_before = self.env["res.users"].search_count([("login", "=", user.login)])

        second = self._hpe_grant(self.user_officer, employee, send_invitation=False)

        employee.invalidate_recordset()
        self.assertFalse(second["created"])
        self.assertEqual(
            self.env["res.users"].search_count([("login", "=", user.login)]),
            users_before,
        )
        self.assertEqual(
            self.env["res.users"].search_count(
                [("id", "=", user.id), ("group_ids", "in", group.ids)]
            ),
            1,
        )
        self.assertIn(group, user.group_ids)
        self.assertEqual(
            len(
                employee.message_ids.filtered(
                    lambda message: "Portal access granted by" in (message.body or "")
                )
            ),
            len(notes_before),
        )

    def test_repairs_missing_group(self):
        employee, _result = self._grant_new("Repair Group", "repair@example.com")
        user = employee.user_id
        group = self.env.ref("hr_portal_eg.group_hpe_employee")
        user.sudo().write({"group_ids": [Command.unlink(group.id)]})

        result = self._hpe_grant(self.user_officer, employee, send_invitation=False)

        employee.invalidate_recordset()
        self.assertFalse(result["created"])
        self.assertIn(group, user.group_ids)
        self.assertTrue(employee.hpe_portal_enabled)
        self.assertEqual(employee.hpe_portal_state, "active")

    def test_grant_reaches_demo_state(self):
        employee, _result = self._grant_new("Demo State", "demo.state@example.com")

        self.assertEqual(employee.user_id.group_ids, self.user_a.group_ids)
        self.assertEqual(
            employee.hpe_portal_enabled, self.employee_a.hpe_portal_enabled
        )
        self.assertEqual(employee.hpe_portal_state, "active")

    def test_refuse_archived_employee(self):
        employee = self._hpe_make_employee(
            "Archived Employee", "archived.employee@example.com"
        )
        employee.write({"active": False})

        self._assert_refused(employee, ARCHIVED_EMPLOYEE)

    def test_refuse_no_email(self):
        employee = self._hpe_make_employee("No Email", False)

        self._assert_refused(employee, INVALID_LOGIN)

    def test_refuse_invalid_email(self):
        employee = self._hpe_make_employee("Invalid Email", "not-an-email")

        self._assert_refused(employee, INVALID_LOGIN)

    def test_refuse_login_taken(self):
        for archived in (False, True):
            with self.subTest(archived=archived):
                email = (
                    "taken.archived@example.com"
                    if archived
                    else "taken.active@example.com"
                )
                other = new_test_user(self.env, login=email, groups="base.group_portal")
                if archived:
                    other.write({"active": False})
                employee = self._hpe_make_employee("Taken Login", email)

                self._assert_refused(employee, LOGIN_USED)

    def test_refuse_partner_has_user(self):
        employee = self._hpe_make_employee("Partner Owner", "partner.owner@example.com")
        new_test_user(
            self.env,
            login="partner.owner@example.com",
            groups="base.group_portal",
            partner_id=employee.work_contact_id.id,
        )

        self._assert_refused(employee, LOGIN_USED)

    def test_refuse_archived_user(self):
        user = new_test_user(
            self.env,
            login="archived.linked@example.com",
            groups="base.group_portal",
            company_id=self.company_a.id,
            company_ids=[Command.set(self.company_a.ids)],
        )
        employee = self._hpe_make_employee(
            "Archived User", "archived.linked@example.com"
        )
        employee.sudo().write({"user_id": user.id})
        user.sudo().write({"active": False})

        self._assert_refused(employee, USER_ARCHIVED)

    def test_refuse_company_mismatch(self):
        user = new_test_user(
            self.env,
            login="company.user@example.com",
            groups="base.group_portal",
            company_id=self.company_b.id,
            company_ids=[Command.set(self.company_b.ids)],
        )
        employee = self._hpe_make_employee(
            "Company Mismatch",
            "company.user@example.com",
            company=self.company_a,
        )
        employee.sudo().write({"user_id": user.id})

        self._assert_refused(employee, COMPANY_MISMATCH)

    def test_note_posted(self):
        employee, _result = self._grant_new("Note Person", "note@example.com")
        mt_note = self.env.ref("mail.mt_note")
        notes = employee.message_ids.filtered(
            lambda message: message.subtype_id == mt_note
            and "Portal access granted by" in (message.body or "")
        )

        self.assertEqual(len(notes), 1)
        self.assertIn(self.user_officer.name, notes.body)
