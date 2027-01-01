"""A new schedule from a date: what happens to the requests of the days after it.

The clock stands on Tuesday 12 January 2027 in Cairo. The schedule of the fixtures is
08:00 - 12:00 and 13:00 - 17:00; the new one, from Wednesday, starts two hours later.
"""

from datetime import date

from freezegun import freeze_time

from odoo.tests import new_test_user, tagged

from .test_attended_days import TODAY, HpeAttendedCommon, at

WEDNESDAY = date(2027, 1, 13)
THURSDAY = date(2027, 1, 14)
MOVED = (
    "The working hours changed: this time off was from 13:00 to 17:00 and is now from "
    "15:00 to 19:00."
)
REFUSED = (
    "Refused because the working hours changed: 08:00 to 10:00 is not in the new "
    "working hours."
)
SPLIT = (
    "The working hours change during this time off, so it was replaced by one request "
    "for each working schedule."
)
LABEL = "Working hours changed"


@tagged("post_install", "-at_install", "hpe_security")
@freeze_time(at(9))
class TestNewSchedule(HpeAttendedCommon):
    hpe_real_last_day = True

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.old = cls.employee_a.resource_calendar_id.copy(
            {"tz": "Africa/Cairo", "company_id": cls.company_a.id}
        )
        cls.employee_a.version_id.write(
            {
                "contract_date_start": date(2026, 1, 1),
                "date_version": date(2026, 1, 1),
                "resource_calendar_id": cls.old.id,
            }
        )
        cls.new = cls._later(2)

    @classmethod
    def _later(cls, hours):
        calendar = cls.old.copy({"name": f"HPE {hours} hours later"})
        for line in calendar.attendance_ids:
            line.write(
                {
                    "hour_from": line.hour_from + hours,
                    "hour_to": line.hour_to + hours,
                }
            )
        return calendar

    def _change(self, calendar=None, day=WEDNESDAY, user=None):
        """What the plus sign of the employee form does, then the new schedule."""
        employee = self.employee_a.with_user(user or self.env.user)
        version = employee.create_version({"date_version": day})
        version.resource_calendar_id = calendar or self.new
        return version

    def _authorization(self, start, day=WEDNESDAY, state="validate"):
        return self._hpe_make_leave(
            self.employee_a,
            self.type_hours,
            day,
            day,
            state=state,
            request_hour_from=start,
            request_hour_to=start + 2,
        )

    def _half(self, period="pm", day=WEDNESDAY, state="validate"):
        return self._hpe_make_leave(
            self.employee_a,
            self.type_half,
            day,
            day,
            state=state,
            request_date_from_period=period,
            request_date_to_period=period,
        )

    def _row(self, leave):
        row = self.employee._hpe_leave_row(leave.sudo())
        return row["portal_status"], row["schedule_label"], row["schedule_note"]

    def test_authorization_outside_is_refused(self):
        for state in ("validate", "confirm"):
            leave = self._authorization(8, state=state)
            with self.subTest(state=state):
                self._change()
                self.assertEqual(self._row(leave), ("refused", LABEL, REFUSED))
                row = self.employee._hpe_leave_row(leave.sudo())
                self.assertEqual(row["duration"], "2 hours")
                self.assertTrue(
                    leave.message_ids.filtered(
                        lambda m: REFUSED in m.body
                        and self.user_a.partner_id in m.partner_ids
                    )
                )
                self.employee_a.version_ids.filtered(
                    lambda version: version.date_version == WEDNESDAY
                ).unlink()

    def test_authorization_partly_outside_is_refused(self):
        leave = self._authorization(9)
        self._change()
        self.assertEqual(leave.state, "refuse")

    def test_authorization_inside_stays(self):
        leave = self._authorization(13, day=THURSDAY)
        self._change(self._later(1))
        # The break of the new schedule is 13:00 - 14:00: one hour of work is lost
        self.assertEqual(leave.state, "refuse")
        leave = self._authorization(14)
        self.employee_a.version_ids[-1].resource_calendar_id = self.old
        self.assertEqual(self._row(leave), ("approved", "", ""))

    def test_half_day_moves_and_says_so(self):
        leave = self._half()
        self._change()
        self.assertEqual(self._row(leave), ("approved", LABEL, MOVED))
        self.assertEqual(leave.number_of_days, 0.5)
        message = leave.message_ids.filtered(lambda m: MOVED in m.body)
        self.assertEqual(message.partner_ids, self.user_a.partner_id)
        self.assertIn("please contact HR", message.body)

    def test_full_day_says_nothing(self):
        leave = self._hpe_make_leave(
            self.employee_a, self.type_free, WEDNESDAY, WEDNESDAY, state="validate"
        )
        self._change()
        self.assertEqual(self._row(leave), ("approved", "", ""))
        self.assertEqual(leave.number_of_days, 1)

    def test_day_that_is_no_working_day_any_more(self):
        leave = self._hpe_make_leave(
            self.employee_a, self.type_free, WEDNESDAY, WEDNESDAY, state="validate"
        )
        self.new.attendance_ids.filtered(lambda line: line.dayofweek == "2").unlink()
        self._change()
        status, label, note = self._row(leave)
        self.assertEqual((status, label), ("refused", LABEL))
        self.assertIn("there is no work in this time any more", note)

    def test_days_before_the_new_schedule_stay(self):
        authorization = self._authorization(8)
        half = self._half(day=THURSDAY)
        self._change(day=date(2027, 1, 18))
        for leave in (authorization, half):
            self.assertEqual(self._row(leave), ("approved", "", ""))

    def test_refused_by_a_person_does_not_name_the_schedule(self):
        leave = self._half()
        self._change()
        leave.action_refuse()
        self.assertEqual(self._row(leave), ("refused", "", ""))

    def test_hr_officer_without_time_off_rights(self):
        officer = new_test_user(
            self.env,
            "hpe_officer_only",
            groups="hr.group_hr_user",
            company_id=self.company_a.id,
            company_ids=[(6, 0, self.company_a.ids)],
        )
        leave = self._authorization(8)
        self._change(user=officer)
        self.assertEqual(leave.state, "refuse")

    def test_other_employees_are_left_alone(self):
        leave = self._hpe_make_leave(
            self.employee_b,
            self.type_hours,
            WEDNESDAY,
            WEDNESDAY,
            state="validate",
            request_hour_from=8,
            request_hour_to=10,
        )
        self._change()
        self.assertEqual(leave.state, "validate")

    def test_form_has_the_hours_of_both_days(self):
        self._change()
        values = self.employee._hpe_authorization_form_values()
        self.assertEqual((values["work_start"], values["work_end"]), ("08:00", "17:00"))
        self.assertEqual(
            values["new_hours_text"],
            "On 01/13/2027 the working hours are 10:00 to 19:00.",
        )
        self.assertEqual(values["hour_options"][-1]["value"], "19.0")

    def test_request_for_the_first_day_of_the_new_schedule(self):
        self._change()
        posted = {
            "request_date_from": WEDNESDAY.isoformat(),
            "request_hour_from": "17.0",
            "request_hour_to": "19.0",
        }
        self.assertTrue(self.employee._hpe_leave_create(posted, authorization=True))
        posted["request_date_from"] = TODAY.isoformat()
        preview = self.employee._hpe_leave_preview(posted, authorization=True)
        self.assertFalse(preview["ok"])

    def _many(self, user=None):
        """The window of HR: Wednesday and Thursday for the whole company."""
        wizard = (
            self.env["hr.schedule.change.wizard"]
            .with_user(user or self.user_manager)
            .create(
                {
                    "calendar_id": self.new.id,
                    "date_from": WEDNESDAY,
                    "date_to": THURSDAY,
                }
            )
        )
        wizard.action_apply()
        return wizard

    def test_window_for_many_employees(self):
        """The HR manager has no rights on time off: the requests still change."""
        self.assertFalse(
            self.user_manager.has_group("hr_holidays.group_hr_holidays_user")
        )
        authorization = self._authorization(8)
        half = self._half(day=THURSDAY)
        later = self._half(day=date(2027, 1, 18))
        wizard = self._many()
        self.assertNotIn("please check", wizard.result)
        self.assertEqual(self._row(authorization), ("refused", LABEL, REFUSED))
        self.assertEqual(self._row(half), ("approved", LABEL, MOVED))
        self.assertEqual(self._row(later), ("approved", "", ""))

    def _parts(self, *states):
        leaves = self.env["hr.leave"].search(
            [("employee_id", "=", self.employee_a.id), ("state", "in", states)],
            order="request_date_from",
        )
        return [
            (
                leave.request_date_from,
                leave.request_date_to,
                leave.number_of_days,
                [time.hour for time in leave._hpe_local_times()],
            )
            for leave in leaves
        ]

    def test_time_off_over_the_first_day(self):
        """Every day is still time off with the same state, in the hours of its day."""
        for state in ("validate", "confirm"):
            with self.subTest(state=state), self.env.cr.savepoint() as savepoint:
                days = self._hpe_make_leave(
                    self.employee_a, self.type_free, TODAY, THURSDAY, state=state
                )
                wizard = self._many()
                self.assertNotIn("please check", wizard.result)
                self.assertEqual(
                    self._parts(state),
                    [
                        (TODAY, TODAY, 1, [8, 17]),
                        (WEDNESDAY, THURSDAY, 2, [10, 19]),
                    ],
                )
                self.assertEqual(self._row(days), ("refused", LABEL, SPLIT))
                savepoint.rollback()
                self.env.invalidate_all()

    def test_time_off_over_all_the_days(self):
        """The old schedule is back on Friday: three parts, and the document stays."""
        days = self._hpe_make_leave(
            self.employee_a, self.type_free, TODAY, date(2027, 1, 18), state="validate"
        )
        days.attachment_ids = [
            (0, 0, {"name": "note.txt", "raw": b"text", "res_model": "hr.leave"})
        ]
        self._many()
        self.assertEqual(
            [part[:2] for part in self._parts("validate")],
            [
                (TODAY, TODAY),
                (WEDNESDAY, THURSDAY),
                (date(2027, 1, 15), date(2027, 1, 18)),
            ],
        )
        parts = self.env["hr.leave"].search(
            [("employee_id", "=", self.employee_a.id), ("state", "=", "validate")]
        )
        self.assertEqual(
            [part.attachment_ids.mapped("raw") for part in parts], [[b"text"]] * 3
        )
