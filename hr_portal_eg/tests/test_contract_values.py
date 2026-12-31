import unittest
from datetime import timedelta
from unittest.mock import patch

from odoo import Command, fields
from odoo.tests import tagged
from odoo.tools.misc import format_date

from .common_profile import HpeProfileCommon


@tagged("post_install", "-at_install")
class TestContractValues(HpeProfileCommon):
    CONTRACT_KEYS = {
        "has_version",
        "job_title",
        "department",
        "manager",
        "work_location",
        "schedule_name",
        "schedule_hours_per_week",
        "schedule_flexible",
        "schedule_rows",
        "contract_type",
        "contract_status",
        "contract_status_label",
        "contract_start",
        "contract_end",
        "trial_end",
    }

    def _set_own_contract_dates(self, start, end):
        versions = (self.current_version | self.future_version).sudo()
        versions.with_context(sync_contract_dates=True).write(
            {"contract_date_start": start, "contract_date_end": end}
        )

    def test_keys_without_wage(self):
        values = self.employee_a._hpe_contract_values()
        self.assertEqual(set(values), self.CONTRACT_KEYS)
        self.assertNotIn("wage", values)

    def test_current_version_values(self):
        values = self.employee_a._hpe_contract_values()
        self.assertIs(values["has_version"], True)
        self.assertEqual(values["job_title"], "HPE Sales Rep")
        self.assertEqual(values["department"], "HPE Sales")
        self.assertEqual(values["manager"], "HPE Manager Mia")
        self.assertEqual(values["work_location"], "HPE Cairo HQ")
        self.assertEqual(values["schedule_name"], "HPE 40h")
        self.assertEqual(values["schedule_hours_per_week"], "40")
        self.assertIs(values["schedule_flexible"], False)
        self.assertEqual(values["contract_type"], "Permanent")

    def test_dates_formatted(self):
        values = self.employee_a._hpe_contract_values()
        self.assertEqual(
            values["contract_start"],
            format_date(self.env, self.today - timedelta(days=400)),
        )
        self.assertEqual(values["contract_end"], "")
        self.assertEqual(
            values["trial_end"],
            format_date(self.env, self.today - timedelta(days=300)),
        )

    def test_status_active(self):
        values = self.employee_a._hpe_contract_values()
        self.assertEqual(values["contract_status"], "active")
        self.assertEqual(values["contract_status_label"], "Active")

    def test_other_versions_not_used(self):
        values = self.employee_a._hpe_contract_values()
        text = repr(values)
        for key in (
            "old_job_title",
            "future_job_title",
            "old_department",
            "old_work_location",
        ):
            self.assertNotIn(self.HPE_MARKERS[key], text, key)

    def test_version_context_key_ignored(self):
        plain = self.employee_a._hpe_contract_values()
        in_context = self.employee_a.with_context(
            version_id=self.old_version.id
        )._hpe_contract_values()
        self.assertEqual(in_context, plain)

    def test_future_only_version(self):
        employee = self.env["hr.employee"].create(
            {"name": "HPE Future Only", "company_id": self.company_a.id}
        )
        version = employee.current_version_id
        today = employee._hpe_today()
        version.sudo().write(
            {
                "date_version": today + timedelta(days=60),
                "job_title": "HPE Future Role",
                "contract_date_start": today + timedelta(days=30),
                "contract_date_end": False,
            }
        )
        employee.invalidate_recordset()
        values = employee._hpe_contract_values()
        self.assertEqual(values["job_title"], "HPE Future Role")
        self.assertEqual(values["contract_status"], "upcoming")
        self.assertEqual(values["contract_status_label"], "Not started yet")

    def test_status_ended(self):
        today = self.employee_a._hpe_today()
        self._set_own_contract_dates(
            today - timedelta(days=30), today - timedelta(days=1)
        )
        values = self.employee_a._hpe_contract_values()
        self.assertEqual(values["contract_status"], "ended")
        self.assertEqual(values["contract_status_label"], "Ended")

    def test_status_none(self):
        self._set_own_contract_dates(False, False)
        values = self.employee_a._hpe_contract_values()
        self.assertEqual(values["contract_status"], "none")
        self.assertEqual(values["contract_status_label"], "No contract recorded")

    def test_schedule_rows(self):
        rows = self.employee_a._hpe_contract_values()["schedule_rows"]
        self.assertEqual(
            [row["day"] for row in rows],
            ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday"],
        )
        for row in rows:
            self.assertEqual(row["hours"], "08:00 - 12:00, 13:00 - 17:00")
            self.assertEqual(row["second_hours"], "")

    def _days(self, lang):
        """The numbers of the shown days, 0 is Monday."""
        employee = self.employee_a.with_context(lang=lang)
        labels = self.env["resource.calendar.attendance"]._fields["dayofweek"]
        days = {
            label: day for day, label in labels._description_selection(employee.env)
        }
        rows = employee._hpe_contract_values()["schedule_rows"]
        return "".join(days[row["day"]] for row in rows)

    def test_first_day_of_the_week(self):
        english = self.env.ref("base.lang_en")
        self.env["res.lang"]._activate_lang("ar_001")
        # Friday and Saturday are off: Sunday comes first in both languages.
        for lang in ("en_US", "ar_001", None):
            with self.subTest(lang=lang):
                self.assertEqual(self._days(lang), "60123")

        self.current_version.resource_calendar_id.sudo().attendance_ids = [
            Command.create(
                {"name": "Saturday", "dayofweek": "5", "hour_from": 8, "hour_to": 12}
            )
        ]
        self.assertEqual(self._days("ar_001"), "560123")
        self.assertEqual(self._days("en_US"), "601235")
        english.week_start = "1"
        self.assertEqual(self._days("en_US"), "012356")

    def test_touching_periods_are_merged(self):
        calendar = self.env["resource.calendar"].create(
            {
                "name": "HPE Touching",
                "company_id": self.company_a.id,
                "attendance_ids": [
                    Command.create(
                        {
                            "name": "Monday morning",
                            "dayofweek": "0",
                            "hour_from": 8.0,
                            "hour_to": 12.0,
                            "day_period": "morning",
                        }
                    ),
                    Command.create(
                        {
                            "name": "Monday afternoon",
                            "dayofweek": "0",
                            "hour_from": 12.0,
                            "hour_to": 16.0,
                            "day_period": "afternoon",
                        }
                    ),
                ],
            }
        )
        self.current_version.sudo().write({"resource_calendar_id": calendar.id})
        rows = self.employee_a._hpe_contract_values()["schedule_rows"]
        self.assertEqual(
            rows,
            [
                {
                    "day": "Monday",
                    "hours": "08:00 - 16:00",
                    "second_hours": "",
                }
            ],
        )

    def test_lunch_line_not_listed(self):
        before = self.employee_a._hpe_contract_values()["schedule_rows"]
        self.env["resource.calendar.attendance"].create(
            {
                "name": "Lunch",
                "calendar_id": self.calendar.id,
                "dayofweek": "0",
                "hour_from": 12.0,
                "hour_to": 13.0,
                "day_period": "lunch",
            }
        )
        after = self.employee_a._hpe_contract_values()["schedule_rows"]
        self.assertEqual(after, before)

    def test_flexible_calendar_has_no_rows(self):
        calendar = self.env["resource.calendar"].create(
            {
                "name": "HPE Flex",
                "company_id": self.company_a.id,
                "schedule_type": "flexible",
                "hours_per_week": 37.5,
            }
        )
        self.current_version.sudo().write({"resource_calendar_id": calendar.id})
        values = self.employee_a._hpe_contract_values()
        self.assertEqual(values["schedule_rows"], [])
        self.assertTrue(values["schedule_flexible"])
        self.assertEqual(values["schedule_hours_per_week"], "37.5")

    def test_two_weeks_calendar_has_no_rows(self):
        calendar = self.env["resource.calendar"].create(
            {
                "name": "HPE Two Weeks",
                "company_id": self.company_a.id,
                "two_weeks_calendar": True,
            }
        )
        self.current_version.sudo().write({"resource_calendar_id": calendar.id})
        values = self.employee_a._hpe_contract_values()
        self.assertEqual(values["schedule_rows"], [])

    def test_no_calendar_no_manager_no_location(self):
        employee = self.env["hr.employee"].create(
            {"name": "HPE Bare", "company_id": self.company_a.id}
        )
        employee.sudo().write(
            {
                "parent_id": False,
                "resource_calendar_id": False,
                "work_location_id": False,
                "job_title": False,
                "job_id": False,
                "department_id": False,
                "contract_type_id": False,
                "contract_date_start": False,
                "contract_date_end": False,
                "trial_date_end": False,
            }
        )
        values = employee._hpe_contract_values()
        for key in (
            "job_title",
            "department",
            "manager",
            "work_location",
            "schedule_name",
            "schedule_hours_per_week",
            "contract_type",
            "contract_start",
            "contract_end",
            "trial_end",
        ):
            self.assertEqual(values[key], "", key)
        self.assertEqual(values["schedule_rows"], [])
        self.assertIs(values["schedule_flexible"], False)
        self.assertEqual(values["contract_status"], "none")

    def test_employee_without_version(self):
        employee = self.env["hr.employee"].create(
            {"name": "HPE No Version", "company_id": self.company_a.id}
        )
        # Odoo keeps at least one version per employee; remove it to test the
        # defensive branch of the read method (rolled back with the test).
        self.env.cr.execute(
            "UPDATE hr_employee SET current_version_id = NULL WHERE id = %s",
            [employee.id],
        )
        self.env.cr.execute(
            "DELETE FROM hr_version WHERE employee_id = %s", [employee.id]
        )
        self.env.invalidate_all()
        employee = self.env["hr.employee"].browse(employee.id)
        values = employee._hpe_contract_values()
        self.assertFalse(values["has_version"])
        self.assertEqual(values["contract_status"], "none")
        self.assertEqual(values["contract_status_label"], "No contract recorded")

    def test_plain_values_only(self):
        values = self.employee_a._hpe_contract_values()
        for key, value in values.items():
            if key in ("has_version", "schedule_flexible"):
                self.assertIsInstance(value, bool, key)
            elif key == "schedule_rows":
                self.assertIsInstance(value, list, key)
                for row in value:
                    self.assertEqual(set(row), {"day", "hours", "second_hours"})
                    for row_key, row_value in row.items():
                        self.assertIsInstance(row_value, str, row_key)
            else:
                self.assertIsInstance(value, str, key)

    def test_job_title_from_version_not_employee_context(self):
        in_context = self.employee_a.with_context(version_id=self.old_version.id)
        self.assertEqual(in_context.job_title, self.HPE_MARKERS["old_job_title"])
        values = in_context._hpe_contract_values()
        self.assertEqual(values["job_title"], "HPE Sales Rep")
        self.assertEqual(values["department"], "HPE Sales")

    def test_called_with_portal_env(self):
        values = self.employee_a.with_user(self.user_a)._hpe_contract_values()
        self.assertEqual(values, self.employee_a._hpe_contract_values())
        self.assertNotIn("wage", values)


@tagged("post_install", "-at_install")
class TestWageRule(HpeProfileCommon):
    def _seen_field_names(self):
        # The field descriptor sees both version.wage and version["wage"].
        original = fields.Monetary.__get__
        seen = []

        def spy(field, record, owner=None):
            if record is not None and field.model_name == "hr.version":
                seen.append(field.name)
            return original(field, record, owner)

        with patch.object(fields.Monetary, "__get__", spy):
            values = self.employee_a._hpe_contract_values()
        return values, seen

    def test_wage_key_absent_by_default(self):
        values = self.employee_a._hpe_contract_values()
        self.assertNotIn("wage", values)

    def test_wage_not_in_repr_when_off(self):
        values = self.employee_a._hpe_contract_values()
        text = repr(values)
        self.assertNotIn("5233", text)
        self.assertNotIn("5,233", text)

    def test_wage_field_not_read_when_off(self):
        values, seen = self._seen_field_names()
        self.assertNotIn("wage", values)
        self.assertNotIn("wage", seen)
        self.assertNotIn("contract_wage", seen)

        self._hpe_set_show_wage(self.company_a, True)
        values, seen = self._seen_field_names()
        self.assertIn("wage", values)
        self.assertIn("wage", seen)
        self.assertNotIn("contract_wage", seen)

    def test_wage_shown_when_on(self):
        self._hpe_set_show_wage(self.company_a, True)
        values = self.employee_a._hpe_contract_values()
        currency = self.company_a.currency_id
        self.assertIn("5,233.00", values["wage"])
        self.assertIn(currency.symbol, values["wage"])

    def test_wage_uses_current_version(self):
        self._hpe_set_show_wage(self.company_a, True)
        wage = self.employee_a._hpe_contract_values()["wage"]
        self.assertIn("5,233", wage)
        self.assertNotIn("7,311", wage)
        self.assertNotIn("9,477", wage)

    def test_wage_zero_is_hidden(self):
        self._hpe_set_show_wage(self.company_a, True)
        self.current_version.sudo().write({"wage": 0.0})
        values = self.employee_a._hpe_contract_values()
        self.assertNotIn("wage", values)

    def test_setting_is_per_company(self):
        self.employee_c.current_version_id.sudo().write({"wage": 1111.0})
        self._hpe_set_show_wage(self.company_a, True)
        values_a = self.employee_a._hpe_contract_values()
        self.assertIn("wage", values_a)
        values_c = self.employee_c._hpe_contract_values()
        self.assertNotIn("wage", values_c)
        self.assertNotIn("1,111", repr(values_c))

    def test_setting_read_from_employee_company(self):
        self._hpe_set_show_wage(self.company_a, True)
        values = self.employee_a.with_company(self.company_b)._hpe_contract_values()
        self.assertIn("wage", values)
        self._hpe_set_show_wage(self.company_a, False)
        self._hpe_set_show_wage(self.company_b, True)
        values = self.employee_a.with_company(self.company_b)._hpe_contract_values()
        self.assertNotIn("wage", values)

    def test_wage_formatted_with_language(self):
        if not self.env["res.lang"]._lang_get("ar_001"):
            raise unittest.SkipTest("ar_001 language is not installed")
        self._hpe_set_show_wage(self.company_a, True)
        values = self.employee_a.with_context(lang="ar_001")._hpe_contract_values()
        self.assertTrue(values["wage"])

    def test_no_other_money_key(self):
        self._hpe_set_show_wage(self.company_a, True)
        values = self.employee_a._hpe_contract_values()
        for key, value in values.items():
            if key == "wage":
                continue
            self.assertNotIn("5233", repr(value), key)
            self.assertNotIn("5,233", repr(value), key)

    def test_contract_wage_never_returned(self):
        values = self.employee_a._hpe_contract_values()
        self.assertNotIn("contract_wage", values)
        self._hpe_set_show_wage(self.company_a, True)
        values = self.employee_a._hpe_contract_values()
        self.assertIn("wage", values)
        self.assertNotIn("contract_wage", values)
