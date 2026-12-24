from contextlib import closing
from datetime import timedelta
from unittest.mock import patch

from psycopg2.errors import SerializationFailure

from odoo.exceptions import UserError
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


@tagged("post_install", "-at_install", "hpe_security")
class TestWithdraw(HpeLeaveActionMixin, HpeLeaveTwoTransactionsMixin, HpeLeaveCommon):
    def _withdraw(self, leave_id):
        return self._portal()._hpe_leave_withdraw(leave_id)

    def test_withdraw_confirm_future_deletes(self):
        leave = self._leave()
        self.assertIs(self._withdraw(leave.id), True)
        self.assertFalse(leave.exists())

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

    def test_withdraw_started_locked(self):
        leave = self._leave()
        with self._today_is(self._hpe_day(0) + timedelta(days=1)):
            self._assert_locked(self._withdraw, leave)
        with self._today_is(self._hpe_day(0)):
            self.assertIs(self._withdraw(leave.id), True)

    def test_withdraw_native_unlink_refusal_is_mapped(self):
        """The controller answers after the error, so nothing may stay behind."""
        leave = self._leave()
        native_error = UserError("native text")

        def unlink(records):
            records.write({"private_name": "half done"})
            raise native_error

        caught = None
        with (
            patch.object(self.env.registry["hr.leave"], "unlink", unlink),
            self.assertLogs("odoo.addons.hr_portal_eg_leave", "INFO"),
        ):
            # Not assertRaises: the one of Odoo undoes the work itself.
            try:
                self._withdraw(leave.id)
            except HpeUserError as error:
                caught = error
        self.assertEqual(str(caught), LOCKED)
        self.assertFalse(leave.private_name)

    def _race(self, change):
        """Let `change` be committed after a withdrawal began; return its second try."""
        connection, employee, leave_id = self._committed_leave()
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
                late._hpe_leave_withdraw(leave_id)
            second.rollback()
            late.env.invalidate_all()
            try:
                return late._hpe_leave_withdraw(leave_id)
            except HpeUserError as error:
                self.assertEqual(
                    late.env["hr.leave"].browse(leave_id).exists().state, "validate"
                )
                return str(error)

    def test_withdraw_at_the_moment_of_an_approval(self):
        def approve(employee, leave_id):
            leave = employee.env["hr.leave"].browse(leave_id)
            leave._action_validate(check_state=False)

        self.assertEqual(self._race(approve), LOCKED)

    def test_double_click_on_withdraw(self):
        def withdraw(employee, leave_id):
            employee._hpe_leave_withdraw(leave_id)

        self.assertIs(self._race(withdraw), False)
