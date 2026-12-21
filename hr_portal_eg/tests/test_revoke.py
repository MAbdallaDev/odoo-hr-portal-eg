from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import new_test_user, tagged

from .common_access import HpeAccessCommon, HpeAccessHttpCommon

SOFT_RELOAD = {"type": "ir.actions.client", "tag": "soft_reload"}
REVOKED_NOTE = "Portal access revoked by"
ARCHIVED_NOTE = "Portal access revoked because the employee was archived."


@tagged("post_install", "-at_install", "hpe_security")
class TestRevoke(HpeAccessHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_access_setup()

    def _group(self):
        return self.env.ref("hr_portal_eg.group_hpe_employee")

    def _snapshot(self, employee):
        group = self._group()
        employee.invalidate_recordset()
        user = employee.user_id
        user.invalidate_recordset()
        return (
            employee.hpe_portal_enabled,
            bool(user),
            user.active,
            group in user.all_group_ids if user else False,
        )

    def _notification(self, name):
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "type": "success",
                "message": f"Portal access revoked for {name}.",
                "sticky": False,
                "next": SOFT_RELOAD,
            },
        }

    def test_revoke_clears_flag_and_group(self):
        result = self.employee_a.with_user(
            self.user_officer
        ).action_hpe_revoke_portal_access()

        group = self._group()
        self.employee_a.invalidate_recordset()
        self.user_a.invalidate_recordset()
        self.assertFalse(self.employee_a.hpe_portal_enabled)
        self.assertNotIn(group, self.user_a.all_group_ids)
        self.assertEqual(self.employee_a.hpe_portal_state, "not_granted")
        self.assertEqual(result, self._notification(self.employee_a.name))

    def test_user_kept_active_and_type(self):
        user = self.user_a
        login = user.login

        self.employee_a.with_user(self.user_officer)._hpe_revoke_portal_access()

        user.invalidate_recordset()
        self.assertTrue(user.active)
        self.assertTrue(user._is_portal())
        self.assertFalse(user._is_internal())
        self.assertEqual(user.login, login)

    def test_shared_user_keeps_group(self):
        group = self._group()
        user = new_test_user(
            self.env,
            login="shared.portal@example.com",
            groups="base.group_portal,hr_portal_eg.group_hpe_employee",
            company_id=self.company_a.id,
            company_ids=[Command.set((self.company_a | self.company_b).ids)],
        )
        employee_a = self._hpe_make_employee(
            "Shared Employee A",
            "shared.portal@example.com",
            company=self.company_a,
            user_id=user.id,
            hpe_portal_enabled=True,
        )
        employee_b = self._hpe_make_employee(
            "Shared Employee B",
            "shared.portal@example.com",
            company=self.company_b,
            user_id=user.id,
            hpe_portal_enabled=True,
        )

        employee_a.with_user(self.user_officer)._hpe_revoke_portal_access()
        user.invalidate_recordset()
        self.assertFalse(employee_a.hpe_portal_enabled)
        self.assertTrue(employee_b.hpe_portal_enabled)
        self.assertIn(group, user.all_group_ids)

        employee_b.with_user(self.officer_b)._hpe_revoke_portal_access()
        user.invalidate_recordset()
        self.assertFalse(employee_b.hpe_portal_enabled)
        self.assertNotIn(group, user.all_group_ids)

    def test_idempotent(self):
        mt_note = self.env.ref("mail.mt_note")
        self.employee_a.with_user(self.user_officer)._hpe_revoke_portal_access()
        self.employee_a.invalidate_recordset()
        notes_before = self.employee_a.message_ids.filtered(
            lambda message: message.subtype_id == mt_note
            and REVOKED_NOTE in (message.body or "")
        )
        state_before = self._snapshot(self.employee_a)

        self.employee_a.with_user(self.user_officer)._hpe_revoke_portal_access()

        self.employee_a.invalidate_recordset()
        notes_after = self.employee_a.message_ids.filtered(
            lambda message: message.subtype_id == mt_note
            and REVOKED_NOTE in (message.body or "")
        )
        self.assertEqual(self._snapshot(self.employee_a), state_before)
        self.assertEqual(len(notes_after), len(notes_before))
        self.assertEqual(len(notes_after), 1)

    def test_denied_for_non_officer(self):
        before = self._snapshot(self.employee_a)
        for user in (
            self.user_a,
            self.user_customer,
            self.user_noof,
            self.officer_b,
        ):
            for call in ("action", "core"):
                with self.subTest(user=user.login, call=call):
                    with self.assertRaises(AccessError):
                        if call == "action":
                            self.employee_a.with_user(
                                user
                            ).action_hpe_revoke_portal_access()
                        else:
                            self.employee_a.with_user(user)._hpe_revoke_portal_access()
                    self.assertEqual(self._snapshot(self.employee_a), before)

    def test_rpc_denied_for_employee(self):
        self.assertCallKwDenied(
            "hpe_emp_a",
            "hr.employee",
            "action_hpe_revoke_portal_access",
            [[self.employee_a.id]],
        )

    def test_note_posted(self):
        self.employee_a.with_user(self.user_officer)._hpe_revoke_portal_access()

        mt_note = self.env.ref("mail.mt_note")
        self.employee_a.invalidate_recordset()
        notes = self.employee_a.message_ids.filtered(
            lambda message: message.subtype_id == mt_note
            and REVOKED_NOTE in (message.body or "")
        )

        self.assertEqual(len(notes), 1)
        self.assertIn(self.user_officer.name, notes.body)

    def test_notification_soft_reload(self):
        result = self.employee_a.with_user(
            self.user_officer
        ).action_hpe_revoke_portal_access()

        self.assertEqual(result, self._notification(self.employee_a.name))

    def test_context_flag_ignored_for_non_su(self):
        before = self._snapshot(self.employee_a)
        for user in (self.user_a, self.user_noof):
            with self.subTest(user=user.login), self.assertRaises(AccessError):
                self.employee_a.with_user(user).with_context(
                    hpe_auto_revoke=True
                )._hpe_revoke_portal_access()
            self.assertEqual(self._snapshot(self.employee_a), before)


@tagged("post_install", "-at_install", "hpe_security")
class TestArchiveRevokes(HpeAccessCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_access_setup()

    def _group(self):
        return self.env.ref("hr_portal_eg.group_hpe_employee")

    def _archive_notes(self, employee):
        mt_note = self.env.ref("mail.mt_note")
        employee.invalidate_recordset()
        return employee.message_ids.filtered(
            lambda message: message.subtype_id == mt_note
            and ARCHIVED_NOTE in (message.body or "")
        )

    def test_archive_revokes(self):
        group = self._group()

        self.employee_a.action_archive()

        self.employee_a.invalidate_recordset()
        self.user_a.invalidate_recordset()
        self.assertFalse(self.employee_a.active)
        self.assertFalse(self.employee_a.hpe_portal_enabled)
        self.assertNotIn(group, self.user_a.all_group_ids)
        self.assertEqual(len(self._archive_notes(self.employee_a)), 1)

    def test_unarchive_does_not_restore(self):
        group = self._group()
        self.employee_a.action_archive()
        self.employee_a.invalidate_recordset()

        self.employee_a.action_unarchive()

        self.employee_a.invalidate_recordset()
        self.user_a.invalidate_recordset()
        self.assertTrue(self.employee_a.active)
        self.assertFalse(self.employee_a.hpe_portal_enabled)
        self.assertNotIn(group, self.user_a.all_group_ids)

    def test_archive_without_flag_noop(self):
        employee = self._hpe_make_employee(
            "No Portal Archive", "no.portal.archive@example.com"
        )

        employee.action_archive()

        employee.invalidate_recordset()
        self.assertFalse(employee.active)
        self.assertFalse(employee.hpe_portal_enabled)
        self.assertFalse(self._archive_notes(employee))

    def test_archive_by_hr_user_without_officer_group(self):
        group = self._group()

        self.employee_a.with_user(self.user_noof).action_archive()

        self.employee_a.invalidate_recordset()
        self.user_a.invalidate_recordset()
        self.assertFalse(self.employee_a.active)
        self.assertFalse(self.employee_a.hpe_portal_enabled)
        self.assertNotIn(group, self.user_a.all_group_ids)
        self.assertEqual(len(self._archive_notes(self.employee_a)), 1)

    def test_other_write_does_not_revoke(self):
        group = self._group()

        self.employee_a.with_user(self.user_officer).write({"name": "Renamed A"})

        self.employee_a.invalidate_recordset()
        self.user_a.invalidate_recordset()
        self.assertEqual(self.employee_a.name, "Renamed A")
        self.assertTrue(self.employee_a.hpe_portal_enabled)
        self.assertIn(group, self.user_a.all_group_ids)
        self.assertFalse(self._archive_notes(self.employee_a))
