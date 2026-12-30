"""One window gives many employees another working schedule for some days."""

from datetime import date
from unittest.mock import patch

from odoo.exceptions import AccessError, UserError
from odoo.tests import Form, tagged
from odoo.tools import mute_logger

from .common import HpeTestCommon

START, FIRST, LAST, AFTER = (
    date(2027, 1, 1),
    date(2027, 2, 8),
    date(2027, 3, 9),
    date(2027, 3, 10),
)


@tagged("post_install", "-at_install", "hpe_security")
class TestScheduleChange(HpeTestCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls.old = cls.env["resource.calendar"].create(
            {"name": "HPE Old", "company_id": cls.company_a.id}
        )
        cls.new = cls.old.copy({"name": "HPE Ramadan"})
        for employee in (cls.employee_a, cls.employee_b):
            employee.version_id.write(
                {
                    "date_version": START,
                    "contract_date_start": START,
                    "resource_calendar_id": cls.old.id,
                }
            )

    def _wizard(self, user=None, **values):
        env = self.env(user=user or self.user_manager)
        return (
            env["hr.schedule.change.wizard"]
            .with_company(self.company_a)
            .create(
                {
                    "calendar_id": self.new.id,
                    "date_from": FIRST,
                    "date_to": LAST,
                    **values,
                }
            )
        )

    def _schedules(self, employee):
        versions = employee.version_ids.sorted("date_version")
        return [(v.date_version, v.resource_calendar_id) for v in versions]

    def test_days_for_the_whole_company(self):
        wizard = self._wizard()
        self.assertEqual(wizard.employee_count, 2)
        action = wizard.action_apply()
        self.assertEqual(action["res_id"], wizard.id)
        for employee in (self.employee_a, self.employee_b):
            with self.subTest(employee=employee.name):
                self.assertEqual(
                    self._schedules(employee),
                    [(START, self.old), (FIRST, self.new), (AFTER, self.old)],
                )
        self.assertNotIn(self.new, self.employee_c.version_ids.resource_calendar_id)
        self.assertIn("Changed employees: 2", wizard.result)

    def test_second_click_changes_nothing(self):
        self._wizard().action_apply()
        before = self._schedules(self.employee_a)
        wizard = self._wizard()
        wizard.action_apply()
        self.assertEqual(self._schedules(self.employee_a), before)
        self.assertIn("Changed employees: 0", wizard.result)

    def test_without_a_last_day(self):
        self._wizard(date_to=False).action_apply()
        self.assertEqual(
            self._schedules(self.employee_a), [(START, self.old), (FIRST, self.new)]
        )

    def test_version_inside_the_days(self):
        """A raise in the middle: the hours change in it too, and the raise stays."""
        middle = date(2027, 2, 20)
        self.employee_a.create_version({"date_version": middle}).wage = 9999
        self._wizard().action_apply()
        self.assertEqual(
            self._schedules(self.employee_a),
            [
                (START, self.old),
                (FIRST, self.new),
                (middle, self.new),
                (AFTER, self.old),
            ],
        )
        last = self.employee_a.version_ids.sorted("date_version")[-1]
        self.assertEqual(last.wage, 9999)

    def test_contract_that_ends(self):
        self.employee_a.version_id.contract_date_end = date(2027, 2, 20)
        self.employee_b.version_id.contract_date_end = date(2027, 1, 31)
        wizard = self._wizard()
        wizard.action_apply()
        self.assertEqual(
            self._schedules(self.employee_a), [(START, self.old), (FIRST, self.new)]
        )
        self.assertEqual(self._schedules(self.employee_b), [(START, self.old)])
        self.assertIn("no contract on these days: 1", wizard.result)

    def test_departments_and_chosen_employees(self):
        department = self.env["hr.department"].create(
            {"name": "HPE Sales", "company_id": self.company_a.id}
        )
        self.employee_b.department_id = department
        for values in (
            {"apply_to": "department", "department_ids": [(6, 0, department.ids)]},
            {"apply_to": "employee", "employee_ids": [(6, 0, self.employee_b.ids)]},
        ):
            with self.subTest(apply_to=values["apply_to"]):
                wizard = self._wizard(**values)
                self.assertEqual(wizard._hpe_employees(), self.employee_b)

    def test_one_failure_does_not_stop_the_others(self):
        model = type(self.env["hr.schedule.change.wizard"])
        native = model._hpe_change
        message = "Not enough days"

        def change(wizard, employee):
            done = native(wizard, employee)
            if employee == self.employee_a:
                raise UserError(message)
            return done

        with patch.object(model, "_hpe_change", change):
            wizard = self._wizard()
            wizard.action_apply()
        self.assertEqual(self._schedules(self.employee_a), [(START, self.old)])
        self.assertEqual(len(self._schedules(self.employee_b)), 3)
        self.assertIn(f"HPE Employee A: {message}", wizard.result)

    def test_values_are_checked(self):
        foreign = self.env["resource.calendar"].create(
            {"name": "HPE Foreign", "company_id": self.company_b.id}
        )
        for values in (
            {"date_to": date(2027, 2, 7)},
            {"calendar_id": foreign.id},
            {"calendar_id": False},
            {"date_from": False},
        ):
            with self.subTest(values=values), self.assertRaises(UserError):
                self._wizard(**values).action_apply()
        self.assertEqual(self._schedules(self.employee_a), [(START, self.old)])

    def test_only_hr_managers(self):
        for user in (self.user_officer, self.user_a, self.user_internal_plain):
            with (
                self.subTest(user=user.login),
                mute_logger("odoo.addons.base.models.ir_model"),
                self.assertRaises(AccessError),
            ):
                self._wizard(user=user)
        wizard = self._wizard().with_user(self.user_officer).sudo()
        with self.assertRaises(AccessError):
            wizard.action_apply()

    def test_other_company(self):
        with self.assertRaises(AccessError):
            self._wizard(company_id=self.company_b.id)

    def test_form(self):
        env = self.env(user=self.user_manager)
        with Form(env["hr.schedule.change.wizard"]) as form:
            form.calendar_id = self.new
            form.date_from = FIRST
        self.assertEqual(form.record.company_id, self.company_a)
