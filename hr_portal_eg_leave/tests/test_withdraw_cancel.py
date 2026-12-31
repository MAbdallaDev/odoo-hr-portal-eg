from contextlib import closing
from datetime import timedelta
from unittest.mock import patch

from freezegun import freeze_time
from psycopg2.errors import SerializationFailure

from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.sql_db import db_connect
from odoo.tests import tagged
from odoo.tools import mute_logger

from odoo.addons.hr_portal_eg.tools.validation import HpeUserError

from .common import HpeLeaveCommon

LOCKED = "This request can no longer be changed from the portal. Please contact HR."


class HpeLeaveActionMixin:
    def _portal(self, employee=None):
        employee = employee or self.employee_a
        return employee.with_user(employee.user_id)

    def _leave(self, employee=None, **kwargs):
        monday = self._hpe_day(0)
        return self._hpe_make_leave(
            employee or self.employee_a, self.type_free, monday, monday, **kwargs
        )

    def _today_is(self, day):
        return patch.object(
            self.env.registry["hr.employee"], "_hpe_today", lambda employee: day
        )

    def _assert_locked(self, action, leave):
        """The action is refused with the fixed text and changes nothing."""
        state = leave.state
        with self.assertRaises(HpeUserError) as caught:
            action(leave.id)
        self.assertEqual(str(caught.exception), LOCKED)
        self.assertEqual(leave.exists().state, state)


class HpeLeaveTwoTransactionsMixin:
    """A committed leave of a committed employee, for tests with real transactions.

    Other transactions cannot see the fixtures of a test. The cleanup deletes the leave.
    """

    def _committed_leave(self, state="confirm"):
        connection = db_connect(self.env.cr.dbname)
        employee = self.env.ref("hr.employee_admin")
        monday = self._hpe_monday()
        with closing(connection.cursor()) as own_cursor:
            env = self.env(cr=own_cursor)
            leave_type = env["hr.leave.type"].create(
                {
                    "name": "HPE Two Transactions",
                    "requires_allocation": False,
                    "leave_validation_type": "hr",
                    "company_id": employee.company_id.id,
                }
            )
            leave = env["hr.leave"].create(
                {
                    "employee_id": employee.id,
                    "holiday_status_id": leave_type.id,
                    "request_date_from": monday,
                    "request_date_to": monday,
                }
            )
            if state == "validate":
                leave._action_validate(check_state=False)
            own_cursor.commit()

        def clean():
            with closing(connection.cursor()) as own_cursor:
                env = self.env(cr=own_cursor)
                env["hr.leave"].browse(leave.id).exists()._force_cancel()
                env["hr.leave"].browse(leave.id).exists().unlink()
                env["hr.leave.type"].browse(leave_type.id).unlink()
                own_cursor.commit()

        self.addCleanup(clean)
        return connection, employee, leave.id

    def _race(self, action, change, state="confirm"):
        """Let `change` be committed after the action began; return its second try.

        Return also the state the request has after that second try.
        """
        connection, employee, leave_id = self._committed_leave(state)
        with (
            mute_logger("odoo.sql_db"),
            closing(connection.cursor()) as first,
            closing(connection.cursor()) as second,
        ):
            second.execute("SELECT 1 FROM hr_leave LIMIT 1")
            change(employee.with_env(self.env(cr=first)), leave_id)
            first.commit()
            late = employee.with_env(self.env(cr=second))
            with self.assertRaises(SerializationFailure):
                getattr(late, action)(leave_id)
            second.rollback()
            late.env.invalidate_all()
            try:
                result = getattr(late, action)(leave_id)
            except HpeUserError as error:
                result = str(error)
            return result, late.env["hr.leave"].browse(leave_id).exists().state


@tagged("post_install", "-at_install", "hpe_security")
class TestWithdraw(HpeLeaveActionMixin, HpeLeaveTwoTransactionsMixin, HpeLeaveCommon):
    def _withdraw(self, leave_id):
        return self._portal()._hpe_leave_withdraw(leave_id)

    def test_withdraw_keeps_the_request(self):
        """The employee and the approver still see that there was a request."""
        leave = self._leave()
        leave.sudo().activity_schedule(
            "hr_holidays.mail_act_leave_approval", user_id=self.env.user.id
        )
        self.assertIs(self._withdraw(leave.id), True)
        self.assertEqual((leave.state, leave.hpe_withdrawn), ("cancel", True))
        self.assertEqual(leave.hpe_closed_label, "Withdrawn")
        self.assertFalse(leave.sudo().activity_ids)
        self.assertIn(
            "The employee withdrew this request.",
            " ".join(leave.sudo().message_ids.mapped("body")),
        )
        [row] = self._portal()._hpe_time_off_page_values()["rows"]
        self.assertEqual(
            (row["portal_status"], row["status_label"]), ("cancelled", "Withdrawn")
        )
        # The same days can be asked for again, and a second click changes nothing
        self._leave()
        self.assertIs(self._withdraw(leave.id), True)

    def test_withdraw_deletes_only_the_own_files(self):
        leave = self._leave()
        attachment = self.env["ir.attachment"]
        values = {"raw": b"file", "res_model": "hr.leave", "res_id": leave.id}
        own = attachment.with_user(self.user_a).sudo().create({**values, "name": "a"})
        other = attachment.create({**values, "name": "b"})
        self._withdraw(leave.id)
        self.assertFalse(own.exists())
        self.assertTrue(other.exists())

    def test_reopened_by_hr_is_not_withdrawn(self):
        leave = self._leave()
        self._withdraw(leave.id)
        leave.sudo().state = "confirm"
        self.assertFalse(leave.hpe_closed_label)
        self.assertTrue(self._portal()._hpe_leave_can_withdraw(leave))

    def test_withdraw_foreign_returns_false(self):
        leave = self._leave(self.employee_b)
        self.assertIs(self._withdraw(leave.id), False)
        self.assertTrue(leave.exists())

    def test_withdraw_unknown_returns_false(self):
        self.assertIs(self._withdraw(999999999), False)

    def test_withdraw_other_states_locked(self):
        for state in ("validate1", "validate", "refuse", "cancel"):
            with self.subTest(state=state):
                leave = self._leave(state=state)
                self._assert_locked(self._withdraw, leave)
                leave.sudo().write({"state": "cancel"})

    def test_withdraw_after_the_days(self):
        """Nobody answered: the employee can still take the request back."""
        leave = self._leave()
        with freeze_time(f"{self._hpe_day(2)} 09:00:00"):
            for state in ("validate1", "validate", "refuse"):
                with self.subTest(state=state):
                    leave.sudo().write({"state": state})
                    self._assert_locked(self._withdraw, leave)
            leave.sudo().write({"state": "confirm"})
            self.assertIs(self._withdraw(leave.id), True)
        self.assertEqual(leave.state, "cancel")

    def test_withdraw_native_refusal_is_mapped(self):
        """The controller answers after the error, so nothing may stay behind."""
        leave = self._leave()
        native_error = UserError("native text")

        def force_cancel(records, *args):
            records.write({"private_name": "half done"})
            raise native_error

        caught = None
        with (
            patch.object(self.env.registry["hr.leave"], "_force_cancel", force_cancel),
            self.assertLogs("odoo.addons.hr_portal_eg_leave", "INFO"),
        ):
            # Not assertRaises: the one of Odoo undoes the work itself.
            try:
                self._withdraw(leave.id)
            except HpeUserError as error:
                caught = error
        self.assertEqual(str(caught), LOCKED)
        self.assertFalse(leave.private_name)

    def test_withdraw_at_the_moment_of_an_approval(self):
        def approve(employee, leave_id):
            leave = employee.env["hr.leave"].browse(leave_id)
            leave._action_validate(check_state=False)

        result = self._race("_hpe_leave_withdraw", approve)
        self.assertEqual(result, (LOCKED, "validate"))

    def test_double_click_on_withdraw(self):
        def withdraw(employee, leave_id):
            employee._hpe_leave_withdraw(leave_id)

        result = self._race("_hpe_leave_withdraw", withdraw)
        self.assertEqual(result, (True, "cancel"))


@tagged("post_install", "-at_install", "hpe_security")
class TestCancel(HpeLeaveActionMixin, HpeLeaveTwoTransactionsMixin, HpeLeaveCommon):
    def _cancel(self, leave_id, reason=None):
        return self._portal()._hpe_leave_cancel(leave_id, reason)

    def _reason_note(self, leave):
        """Return the only text posted; the tracking of the state has no body."""
        messages = leave.message_ids.filtered(
            lambda message: "cancelled for" in (message.body or "")
        )
        self.assertEqual(messages.subtype_id, self.env.ref("mail.mt_note"))
        self.assertEqual(len(messages), 1)
        return messages.body

    def test_cancel_approved_future(self):
        leave = self._leave(state="validate")
        self.assertIs(self._cancel(leave.id), True)
        self.assertEqual(leave.state, "cancel")

    def test_cancel_validate1_future(self):
        leave = self._leave(state="validate1")
        self.assertIs(self._cancel(leave.id), True)
        self.assertEqual(leave.state, "cancel")

    def test_cancel_with_reason_posts_internal_note(self):
        leave = self._leave(state="validate")
        self._cancel(leave.id, "The trip was moved")
        self.assertIn("The trip was moved", self._reason_note(leave))

    def test_reason_is_escaped(self):
        leave = self._leave(state="validate")
        self._cancel(leave.id, "<script>x</script><b>y</b>")
        body = self._reason_note(leave)
        self.assertIn("&lt;script&gt;x&lt;/script&gt;&lt;b&gt;y&lt;/b&gt;", body)
        self.assertNotIn("<script", body)
        self.assertNotIn("<b>", body)

    def test_reason_too_long_501(self):
        leave = self._leave(state="validate")
        with self.assertRaises(HpeUserError) as caught:
            self._cancel(leave.id, "x" * 501)
        self.assertEqual(
            str(caught.exception),
            "The reason is too long. The maximum is 500 characters.",
        )
        self.assertEqual(leave.state, "validate")

    def test_reason_500_ok(self):
        leave = self._leave(state="validate")
        self.assertIs(self._cancel(leave.id, "x" * 500), True)
        self.assertIn("x" * 500, self._reason_note(leave))

    def test_reason_none_ok(self):
        for reason in (None, ""):
            with self.subTest(reason=reason):
                leave = self._leave(state="validate")
                self.assertIs(self._cancel(leave.id, reason), True)
                note = self._reason_note(leave)
                self.assertIn("The employee gave no reason.", note)
                leave.sudo().unlink()

    def test_approver_is_told_with_and_without_a_reason(self):
        """Odoo tells the approvers only when there is a reason."""
        officers = self.env.ref("hr_holidays.group_hr_holidays_user")
        approver = self.env["res.users"].create(
            {
                "name": "HPE Approver",
                "login": "hpe_approver",
                "email": "hpe_approver@example.com",
                "group_ids": [Command.link(officers.id)],
            }
        )
        self.type_free.responsible_ids = approver
        for reason, expected in (
            ("The trip was moved", "The trip was moved"),
            (None, "The employee gave no reason."),
        ):
            with self.subTest(reason=reason):
                leave = self._leave(state="validate")
                self._cancel(leave.id, reason)
                [told] = self.env["mail.message"].search(
                    [
                        ("model", "=", "hr.leave"),
                        ("res_id", "=", leave.id),
                        ("message_type", "=", "user_notification"),
                        ("notified_partner_ids", "in", approver.partner_id.ids),
                        ("subject", "=", "Cancelled Time Off"),
                    ]
                )
                self.assertIn(expected, told.body)
                leave.sudo().unlink()

    def test_cancel_other_states_locked(self):
        for state in ("confirm", "refuse", "cancel"):
            with self.subTest(state=state):
                leave = self._leave(state=state)
                self._assert_locked(self._cancel, leave)
                leave.sudo().write({"state": "cancel"})

    def test_cancel_started_locked(self):
        leave = self._leave(state="validate")
        with self._today_is(self._hpe_day(0) + timedelta(days=1)):
            self._assert_locked(self._cancel, leave)
        with self._today_is(self._hpe_day(0)):
            self.assertIs(self._cancel(leave.id), True)

    def test_cancel_foreign_returns_false(self):
        leave = self._leave(self.employee_b, state="validate")
        self.assertIs(self._cancel(leave.id), False)
        self.assertIs(self._cancel(999999999), False)
        self.assertEqual(leave.state, "validate")

    def test_cancel_native_validation_error_mapped(self):
        """The native method posts before it writes, so nothing may stay behind."""
        leave = self._leave(state="validate")
        native_error = ValidationError("native text")

        def cancel(records, reason=None):
            records.write({"private_name": "half done"})
            raise native_error

        caught = None
        with (
            patch.object(self.env.registry["hr.leave"], "_action_user_cancel", cancel),
            self.assertLogs("odoo.addons.hr_portal_eg_leave", "INFO"),
        ):
            # Not assertRaises: the one of Odoo undoes the work itself.
            try:
                self._cancel(leave.id)
            except HpeUserError as error:
                caught = error
        self.assertEqual(str(caught), LOCKED)
        self.assertFalse(leave.private_name)

    def test_cancel_guard_is_ours(self):
        """Odoo itself would let these through under sudo: only our guards refuse."""
        foreign = self._leave(self.employee_b, state="validate")
        own = self._leave(state="validate")
        self.assertTrue((foreign | own).sudo()[0].can_cancel)
        self.assertIs(self._cancel(foreign.id), False)
        with self._today_is(self._hpe_day(2)):
            self.assertTrue(own.sudo().can_cancel)
            self._assert_locked(self._cancel, own)

    def _change_during_cancel(self, change):
        return self._race("_hpe_leave_cancel", change, state="validate")

    def test_cancel_at_the_moment_of_a_refusal(self):
        def refuse(employee, leave_id):
            employee.env["hr.leave"].browse(leave_id).action_refuse()

        result = self._change_during_cancel(refuse)
        self.assertEqual(result, (LOCKED, "refuse"))

    def test_cancel_at_the_moment_of_a_reset(self):
        """A manager who sends the request back to approval wins too."""

        def reset(employee, leave_id):
            employee.env["hr.leave"].browse(leave_id).write({"state": "confirm"})

        result = self._change_during_cancel(reset)
        self.assertEqual(result, (LOCKED, "confirm"))

    def test_double_click_on_cancel(self):
        def cancel(employee, leave_id):
            employee._hpe_leave_cancel(leave_id)

        result = self._change_during_cancel(cancel)
        self.assertEqual(result, (LOCKED, "cancel"))
