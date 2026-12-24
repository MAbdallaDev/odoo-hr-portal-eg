from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests import tagged

from .common_profile import HpeProfileCommon


@tagged("post_install", "-at_install")
class TestSecondSchedule(HpeProfileCommon):
    def _make_calendar(self, company=None, lines=(("6", 10.0, 18.0),), **extra):
        if company is None:
            company = self.company_a
        vals = {
            "name": extra.pop("name", "HPE Second"),
            "company_id": company.id if company else False,
            "attendance_ids": [
                Command.create(
                    {
                        "name": f"{day} {hour_from:g}-{hour_to:g}",
                        "dayofweek": day,
                        "hour_from": hour_from,
                        "hour_to": hour_to,
                        "day_period": "morning",
                    }
                )
                for day, hour_from, hour_to in lines
            ],
        }
        vals.update(extra)
        return self.env["resource.calendar"].create(vals)

    def _rows(self):
        self.calendar.invalidate_recordset()
        rows = self.employee_a._hpe_schedule_rows(self.calendar)
        return {row["day"]: row for row in rows}

    def test_second_time_on_matching_day(self):
        second = self._make_calendar(lines=(("6", 10.0, 18.0),))
        self.calendar.sudo().write({"hpe_second_calendar_id": second.id})

        rows = self._rows()

        self.assertEqual(rows["Sunday"]["second_hours"], "10:00 - 18:00")
        for day in ("Monday", "Tuesday", "Wednesday", "Thursday"):
            self.assertEqual(rows[day]["second_hours"], "", day)
        self.assertEqual(rows["Sunday"]["hours"], "08:00 - 12:00, 13:00 - 17:00")

    def test_day_only_in_second_schedule_ignored(self):
        second = self._make_calendar(lines=(("4", 10.0, 18.0),))
        self.calendar.sudo().write({"hpe_second_calendar_id": second.id})

        rows = self._rows()

        self.assertNotIn("Friday", rows)
        self.assertEqual(
            set(rows), {"Monday", "Tuesday", "Wednesday", "Thursday", "Sunday"}
        )
        self.assertTrue(all(row["second_hours"] == "" for row in rows.values()))

    def test_no_second_schedule(self):
        rows = self._rows()

        self.assertTrue(rows)
        self.assertTrue(all(row["second_hours"] == "" for row in rows.values()))

    def test_archived_flexible_or_two_week_second_ignored(self):
        second = self._make_calendar()
        self.calendar.sudo().write({"hpe_second_calendar_id": second.id})

        with self.subTest(case="archived"):
            second.write({"active": False})
            self.assertTrue(
                all(row["second_hours"] == "" for row in self._rows().values())
            )
            second.write({"active": True})
        with self.subTest(case="flexible"):
            second.write({"schedule_type": "flexible"})
            self.assertTrue(
                all(row["second_hours"] == "" for row in self._rows().values())
            )
            second.write({"schedule_type": "fully_fixed"})
        with self.subTest(case="two_weeks"):
            second.write({"two_weeks_calendar": True})
            self.assertTrue(
                all(row["second_hours"] == "" for row in self._rows().values())
            )
            second.write({"two_weeks_calendar": False})
        self.assertEqual(self._rows()["Sunday"]["second_hours"], "10:00 - 18:00")

    def test_second_of_second_not_followed(self):
        third = self._make_calendar(name="HPE Third", lines=(("6", 6.0, 7.0),))
        second = self._make_calendar(name="HPE Second", lines=(("6", 10.0, 18.0),))
        second.sudo().write({"hpe_second_calendar_id": third.id})
        self.calendar.sudo().write({"hpe_second_calendar_id": second.id})

        rows = self._rows()

        self.assertEqual(rows["Sunday"]["second_hours"], "10:00 - 18:00")
        self.assertNotIn("06:00", rows["Sunday"]["second_hours"])

    def test_cannot_be_itself(self):
        with self.assertRaises(ValidationError) as caught:
            self.calendar.sudo().write({"hpe_second_calendar_id": self.calendar.id})
        self.assertIn(
            "A schedule cannot be its own second schedule.",
            str(caught.exception),
        )

    def test_other_company_refused(self):
        other = self._make_calendar(company=self.company_b, name="HPE Other")
        with self.assertRaises(ValidationError) as caught:
            self.calendar.sudo().write({"hpe_second_calendar_id": other.id})
        self.assertIn(
            "The second schedule must be shared or belong to the same company.",
            str(caught.exception),
        )

    def test_shared_schedule_accepted(self):
        shared = self._make_calendar(company=False, name="HPE Shared")
        self.calendar.sudo().write({"hpe_second_calendar_id": shared.id})
        self.assertEqual(self.calendar.hpe_second_calendar_id, shared)

    def test_form_view_has_field(self):
        view = self.env.ref("hr_portal_eg.resource_calendar_view_form_hpe")
        self.assertEqual(view.model, "resource.calendar")
        self.assertEqual(
            view.inherit_id, self.env.ref("resource.resource_calendar_form")
        )
        arch = self.env["resource.calendar"].get_view(view_type="form")["arch"]
        self.assertIn('name="hpe_second_calendar_id"', arch)
        self.assertIn('invisible="flexible_hours or two_weeks_calendar"', arch)
        self.assertLess(
            arch.index('name="company_id"'),
            arch.index('name="hpe_second_calendar_id"'),
        )

    def test_hours_per_week_from_main_schedule(self):
        second = self._make_calendar(lines=(("6", 10.0, 18.0),))
        self.calendar.sudo().write({"hpe_second_calendar_id": second.id})

        values = self.employee_a._hpe_contract_values()

        self.assertEqual(values["schedule_hours_per_week"], "40")
        sunday = next(row for row in values["schedule_rows"] if row["day"] == "Sunday")
        self.assertEqual(sunday["hours"], "08:00 - 12:00, 13:00 - 17:00")
        self.assertEqual(sunday["second_hours"], "10:00 - 18:00")
