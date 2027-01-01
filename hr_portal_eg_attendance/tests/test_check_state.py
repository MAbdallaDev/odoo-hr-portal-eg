from unittest.mock import patch

from odoo import fields
from odoo.sql_db import Cursor
from odoo.tests import tagged
from odoo.tools import SQL

from .common import HpeAttendanceCommon


@tagged("post_install", "-at_install")
class TestCheckState(HpeAttendanceCommon):
    def _attendances(self, employee=None):
        employee = employee or self.employee_a
        return self.env["hr.attendance"].search([("employee_id", "=", employee.id)])

    def test_check_out_without_open_attendance(self):
        result = self._hpe_check(self.employee_a, action="check_out")
        self.assertIs(result["ok"], False)
        self.assertEqual(result["code"], "not_checked_in")
        self.assertEqual(result["message"], "You are not checked in.")
        self.assertEqual(result["state"], "checked_out")
        self.assertFalse(self._attendances())

    def test_double_check_in_creates_one_attendance(self):
        first = self._hpe_check(self.employee_a)
        second = self._hpe_check(self.employee_a)
        self.assertEqual(first["code"], "checked_in")
        self.assertIs(second["ok"], False)
        self.assertEqual(second["code"], "already_checked_in")
        self.assertEqual(second["message"], "You are already checked in.")
        self.assertEqual(len(self._attendances()), 1)

    def test_double_check_in_answers_state_before_position(self):
        # The state check comes before the locations: a far second tap still
        # answers "already checked in".
        self._hpe_check(self.employee_a)
        second = self._hpe_check(self.employee_a, lat=0.5, lon=0.5)
        self.assertEqual(second["code"], "already_checked_in")
        self.assertEqual(len(self._attendances()), 1)

    def test_ten_consecutive_check_ins_one_open_attendance(self):
        codes = [self._hpe_check(self.employee_a)["code"] for _i in range(10)]
        self.assertEqual(codes, ["checked_in"] + ["already_checked_in"] * 9)
        attendances = self._attendances()
        self.assertEqual(len(attendances), 1)
        self.assertFalse(attendances.check_out)

    def test_check_in_after_check_out_creates_second_attendance(self):
        self.company_a.hpe_several_check_ins = True
        self.assertEqual(self._hpe_check(self.employee_a)["code"], "checked_in")
        result = self._hpe_check(self.employee_a, action="check_out")
        self.assertEqual(result["code"], "checked_out")
        self.assertEqual(self._hpe_check(self.employee_a)["code"], "checked_in")
        attendances = self._attendances()
        self.assertEqual(len(attendances), 2)
        self.assertEqual(len(attendances.filtered(lambda a: not a.check_out)), 1)

    def test_check_out_twice_answers_not_checked_in(self):
        self._hpe_check(self.employee_a)
        self.assertEqual(
            self._hpe_check(self.employee_a, action="check_out")["code"],
            "checked_out",
        )
        result = self._hpe_check(self.employee_a, action="check_out")
        self.assertEqual(result["code"], "not_checked_in")
        self.assertEqual(result["state"], "checked_out")
        self.assertEqual(len(self._attendances()), 1)

    def test_state_in_result(self):
        first = self._hpe_check(self.employee_a)
        self.assertEqual(first["state"], "checked_in")
        refused = self._hpe_check(self.employee_a)
        self.assertEqual(refused["state"], "checked_in")
        closed = self._hpe_check(self.employee_a, action="check_out")
        self.assertEqual(closed["state"], "checked_out")

    def test_lock_statement_executed(self):
        statements = []
        execute = Cursor.execute

        def record(cr, query, params=None, log_exceptions=True):
            statements.append(query.code if isinstance(query, SQL) else str(query))
            return execute(cr, query, params, log_exceptions)

        with patch.object(Cursor, "execute", autospec=True, side_effect=record):
            result = self._hpe_check(self.employee_a, action="check_out")
        self.assertEqual(result["code"], "not_checked_in")
        locks = [s for s in statements if "FOR UPDATE" in s and "hr_employee" in s]
        self.assertTrue(locks, "the employee row must be locked")

    def test_no_lock_for_invalid_input(self):
        statements = []
        execute = Cursor.execute

        def record(cr, query, params=None, log_exceptions=True):
            statements.append(query.code if isinstance(query, SQL) else str(query))
            return execute(cr, query, params, log_exceptions)

        with patch.object(Cursor, "execute", autospec=True, side_effect=record):
            result = self._hpe_check(self.employee_a, lat="abc")
        self.assertEqual(result["code"], "invalid_position")
        self.assertFalse([s for s in statements if "FOR UPDATE" in s])

    def test_closed_by_hr_between_calls(self):
        attendance = self.env["hr.attendance"].create(
            {
                "employee_id": self.employee_a.id,
                "check_in": fields.Datetime.subtract(fields.Datetime.now(), hours=2),
            }
        )
        self.assertEqual(self.employee_a.attendance_state, "checked_in")
        attendance.write(
            {"check_out": fields.Datetime.subtract(fields.Datetime.now(), hours=1)}
        )
        result = self._hpe_check(self.employee_a, action="check_out")
        self.assertEqual(result["code"], "not_checked_in")
        self.assertEqual(result["state"], "checked_out")
        self.assertEqual(len(self._attendances()), 1)
