from datetime import date, datetime, timedelta

from freezegun import freeze_time

from odoo import Command
from odoo.tests import tagged

from ..tools.shifts import cut, extend_absences, group_shifts, work_days
from .common import CAIRO_TZ, NIGHT_LINES, WORK_DAYS, HpeShiftCommon

WEDNESDAY = date(2026, 12, 16)
NOON = "2026-12-16 10:00:00"  # 12:00 in Cairo
LAST_MOMENT = timedelta(microseconds=1)


class HpeShiftCase(HpeShiftCommon):
    def _shifts(self, employee=None):
        shifts, self.reasons = (employee or self.employee_a)._hpe_attendance_shifts()
        self.assertEqual(shifts, sorted(shifts, key=lambda shift: shift["day"]))
        return {shift["day"]: shift["windows"] for shift in shifts}

    def _window(self, start, stop, tz=CAIRO_TZ):
        return (self._hpe_at(start, tz), self._hpe_at(stop, tz))

    def _second(self, lines, **values):
        self.schedule.hpe_second_calendar_id = self._hpe_schedule(lines, **values)
        return self.schedule.hpe_second_calendar_id


@tagged("post_install", "-at_install")
class TestShifts(HpeShiftCase):
    @freeze_time(NOON)
    def test_window_of_a_normal_day(self):
        shifts = self._shifts()
        self.assertEqual(
            shifts[WEDNESDAY], [self._window("2026-12-16 07:00", "2026-12-16 16:00")]
        )
        # From two days before to two days after; Friday is free
        self.assertEqual(
            sorted(shifts), [WEDNESDAY + timedelta(days=n) for n in (-2, -1, 0, 1)]
        )
        self.assertEqual(self.reasons, {date(2026, 12, 18): "day_off"})

        self.company_a.hpe_check_in_early_minutes = 0
        self.assertEqual(
            self._shifts()[WEDNESDAY],
            [self._window("2026-12-16 08:00", "2026-12-16 16:00")],
        )

    @freeze_time(NOON)
    def test_gap_inside_a_schedule_stays_open(self):
        self.employee_a.resource_calendar_id = self._hpe_schedule(
            [("2", 8, 11), ("2", 14, 18)]
        )
        self.assertEqual(
            self._shifts()[WEDNESDAY],
            [self._window("2026-12-16 07:00", "2026-12-16 18:00")],
        )

    @freeze_time(NOON)
    def test_second_schedule_counts(self):
        self._second([("2", 10, 18)])
        shifts = self._shifts()
        self.assertEqual(
            shifts[WEDNESDAY], [self._window("2026-12-16 07:00", "2026-12-16 18:00")]
        )
        self.assertEqual(
            shifts[date(2026, 12, 15)],
            [self._window("2026-12-15 07:00", "2026-12-15 16:00")],
        )

    @freeze_time(NOON)
    def test_second_schedule_apart(self):
        self._second([("2", 20, 23)])
        self.assertEqual(
            self._shifts()[WEDNESDAY],
            [
                self._window("2026-12-16 07:00", "2026-12-16 16:00"),
                self._window("2026-12-16 19:00", "2026-12-16 23:00"),
            ],
        )

    @freeze_time(NOON)
    def test_second_schedule_of_a_free_day_ignored(self):
        self._second([("4", 10, 18)])
        self.assertNotIn(date(2026, 12, 18), self._shifts())
        self.assertEqual(self.reasons[date(2026, 12, 18)], "day_off")

    @freeze_time(NOON)
    def test_second_schedule_not_valid(self):
        expected = [self._window("2026-12-16 07:00", "2026-12-16 16:00")]
        for name, values in (
            ("archived", {"active": False}),
            ("flexible", {"schedule_type": "flexible"}),
            ("two weeks", {"two_weeks_calendar": True}),
        ):
            with self.subTest(name):
                self._second([("2", 10, 18)]).write(values)
                self.assertEqual(self._shifts()[WEDNESDAY], expected)

    @freeze_time(NOON)
    def test_two_week_schedule(self):
        week = self.env["resource.calendar.attendance"].get_week_type(WEDNESDAY)
        calendar = self._hpe_schedule([])
        calendar.write(
            {
                "two_weeks_calendar": True,
                "attendance_ids": [Command.clear()]
                + [
                    Command.create(
                        {
                            "name": "Wednesday",
                            "dayofweek": "2",
                            "week_type": str(week_type),
                            "hour_from": hours[0],
                            "hour_to": hours[1],
                            "day_period": "full_day",
                        }
                    )
                    for week_type, hours in ((week, (9, 15)), (1 - week, (11, 19)))
                ],
            }
        )
        self.employee_a.resource_calendar_id = calendar
        self.assertEqual(
            self._shifts()[WEDNESDAY],
            [self._window("2026-12-16 08:00", "2026-12-16 15:00")],
        )
        with freeze_time("2026-12-23 10:00:00"):
            self.assertEqual(
                self._shifts()[date(2026, 12, 23)],
                [self._window("2026-12-23 10:00", "2026-12-23 19:00")],
            )

    @freeze_time(NOON)
    def test_night_shift_is_one(self):
        self.employee_a.resource_calendar_id = self._hpe_schedule(NIGHT_LINES)
        shifts = self._shifts()
        self.assertEqual(
            shifts,
            {
                day: [
                    self._window(f"{day} 21:00", f"{day + timedelta(days=1)} 06:00"),
                ]
                for day in (WEDNESDAY + timedelta(days=n) for n in (-2, -1, 0, 1))
            },
        )
        # Friday morning is the end of Thursday, not a working day
        self.assertEqual(self.reasons, {date(2026, 12, 18): "day_off"})

    @freeze_time(NOON)
    def test_round_the_clock_schedule(self):
        for hours in (((0, 24),), ((0, 8), (8, 16), (16, 24))):
            with self.subTest(hours=hours):
                self.employee_a.resource_calendar_id = self._hpe_schedule(
                    [(str(day), *part) for day in range(7) for part in hours]
                )
                shifts = self._shifts()
                self.assertEqual(len(shifts), 5)
                [(opens, closes)] = shifts[WEDNESDAY]
                self.assertEqual(opens, self._hpe_at("2026-12-15 23:00"))
                self.assertEqual(
                    closes,
                    self._hpe_at("2026-12-17 00:00") - LAST_MOMENT,
                )

    @freeze_time(NOON)
    def test_start_at_midnight_opens_the_day_before(self):
        self.employee_a.resource_calendar_id = self._hpe_schedule([("2", 0, 8)])
        self.assertEqual(
            self._shifts(),
            {WEDNESDAY: [self._window("2026-12-15 23:00", "2026-12-16 08:00")]},
        )

    def test_daylight_saving_start_and_end(self):
        # Cairo: 30 April 2027 has no 00:00, 28 October 2027 has 23:00 twice
        cases = (
            ("2027-04-29", "05:00", "2027-05-02", "04:00", "19:00", "03:00"),
            ("2027-10-28", "04:00", "2027-10-31", "05:00", "18:00", "04:00"),
        )
        for before, opens, after, opens_after, night, morning in cases:
            with self.subTest(before), freeze_time(f"{before} 10:00:00"):
                self.employee_a.resource_calendar_id = self.schedule
                day = date.fromisoformat(before)
                self.assertEqual(
                    self._shifts()[day][0][0],
                    datetime.fromisoformat(f"{before} {opens}"),
                )
                # The shift of Thursday passes the change of the clock
                self.employee_a.resource_calendar_id = self._hpe_schedule(NIGHT_LINES)
                self.assertEqual(
                    self._shifts()[day],
                    [
                        (
                            datetime.fromisoformat(f"{before} {night}"),
                            datetime.fromisoformat(
                                f"{day + timedelta(days=1)} {morning}"
                            ),
                        )
                    ],
                )
            with self.subTest(after), freeze_time(f"{after} 10:00:00"):
                self.employee_a.resource_calendar_id = self.schedule
                self.assertEqual(
                    self._shifts()[date.fromisoformat(after)][0][0],
                    datetime.fromisoformat(f"{after} {opens_after}"),
                )

    @freeze_time(NOON)
    def test_timezone_of_the_schedule(self):
        self.schedule.tz = "Asia/Riyadh"
        expected = [self._window("2026-12-16 07:00", "2026-12-16 16:00", "Asia/Riyadh")]
        self.assertEqual(self._shifts()[WEDNESDAY], expected)
        # The schedule decides, as for the date of the attendance
        self.employee_a.tz = "America/New_York"
        self.assertEqual(self.employee_a._get_tz(), "Asia/Riyadh")
        self.assertEqual(self._shifts()[WEDNESDAY], expected)

    def test_version_of_today(self):
        late = self._hpe_schedule([(day, 12, 20) for day in WORK_DAYS])
        self.employee_a.create_version(
            {"date_version": "2026-12-16", "resource_calendar_id": late.id}
        )
        with freeze_time("2026-12-15 10:00:00"):
            self.assertEqual(
                self._shifts()[date(2026, 12, 15)],
                [self._window("2026-12-15 07:00", "2026-12-15 16:00")],
            )
        with freeze_time(NOON):
            self.assertEqual(
                self._shifts()[WEDNESDAY],
                [self._window("2026-12-16 11:00", "2026-12-16 20:00")],
            )

    @freeze_time(NOON)
    def test_flexible_and_none(self):
        flexible = self._hpe_schedule([], schedule_type="flexible")
        for calendar in (flexible, self.env["resource.calendar"]):
            with self.subTest(calendar=bool(calendar)):
                self.employee_a.write(
                    {"resource_calendar_id": calendar.id, "tz": CAIRO_TZ}
                )
                shifts = self._shifts()
                self.assertEqual(len(shifts), 5)
                self.assertEqual(self.reasons, {})
                self.assertEqual(
                    shifts[date(2026, 12, 18)],
                    [
                        (
                            self._hpe_at("2026-12-18 00:00"),
                            self._hpe_at("2026-12-19 00:00") - LAST_MOMENT,
                        )
                    ],
                )

    def test_work_days(self):
        sunday, monday = date(2026, 12, 13), date(2026, 12, 14)
        night = [
            {"day": day, "windows": [self._window(f"{day} 21:00", f"{after} 06:00")]}
            for day, after in ((sunday, monday), (monday, date(2026, 12, 15)))
        ]
        at = self._hpe_at
        self.assertEqual(work_days([], night), [])
        # Late for the shift of Sunday; Monday evening is free
        late = (at("2026-12-14 00:30"), monday)
        self.assertEqual(work_days([late], night), [sunday])
        evening = (at("2026-12-14 21:30"), monday)
        self.assertEqual(work_days([late, evening], night), [sunday, monday])
        # A second record of HR inside the same shift stays on its working day
        again = (at("2026-12-14 03:00"), monday)
        self.assertEqual(work_days([late, again], night), [sunday, sunday])
        # Outside of every window: the date
        self.assertEqual(work_days([(at("2026-12-14 12:00"), monday)], night), [monday])

    def test_group_shifts(self):
        def at(day, hour):
            return datetime(2026, 12, day) + timedelta(hours=hour)

        def group(*pieces):
            periods = [
                (date(2026, 12, day), at(day, a), at(day, b)) for day, a, b in pieces
            ]
            return {day.day: value for day, value in group_shifts(periods).items()}

        # Every night without an end: the days do not run into each other
        self.assertEqual(
            group((13, 0, 6), (13, 22, 24), (14, 0, 6), (14, 22, 24), (15, 0, 6)),
            {
                13: [(at(13, 0), at(13, 6)), (at(13, 22), at(14, 6))],
                14: [(at(14, 22), at(15, 6))],
            },
        )
        # 24 hours or more stay two days
        self.assertEqual(
            group((13, 8, 24), (14, 0, 8)),
            {13: [(at(13, 8), at(14, 0))], 14: [(at(14, 0), at(14, 8))]},
        )
        # A gap of a minute touches, more does not
        self.assertEqual(
            group((13, 22, 24 - 1 / 60), (14, 0, 6)), {13: [(at(13, 22), at(14, 6))]}
        )
        self.assertEqual(len(group((13, 22, 24 - 2 / 60), (14, 0, 6))), 2)


@tagged("post_install", "-at_install")
class TestShiftAbsences(HpeShiftCase):
    def _absence(self, start, stop, employee=None, company=None, **values):
        """A line as hr_holidays writes it; without an employee a public holiday."""
        line = self.env["resource.calendar.leaves"].create(
            {
                "name": "HPE absence",
                "date_from": self._hpe_at(start),
                "date_to": self._hpe_at(stop),
                "resource_id": employee.resource_id.id if employee else False,
                "calendar_id": self.schedule.id if employee else False,
                **values,
            }
        )
        if not line.calendar_id:
            # Odoo takes the company of its environment, here not the one of the test
            line.company_id = company or self.company_a
        return line

    def _wednesday(self, employee=None):
        """The windows of Wednesday, or the reason why it has none."""
        windows = self._shifts(employee).get(WEDNESDAY)
        return windows or self.reasons[WEDNESDAY]

    def _of(self, *hours):
        """Windows of Wednesday from pairs of "HH:MM"."""
        return [
            self._window(f"2026-12-16 {opens}", f"2026-12-16 {closes}")
            for opens, closes in hours
        ]

    @freeze_time(NOON)
    def test_full_day(self):
        self._absence("2026-12-16 08:00", "2026-12-16 16:00", self.employee_a)
        self.assertEqual(self._wednesday(), "time_off")
        # Only this day
        self.assertIn(date(2026, 12, 15), self._shifts())

    @freeze_time(NOON)
    def test_full_day_with_second_schedule(self):
        self._second([("2", 10, 18)])
        self._absence("2026-12-16 08:00", "2026-12-16 16:00", self.employee_a)
        self.assertEqual(self._wednesday(), "time_off")

    @freeze_time(NOON)
    def test_morning_off(self):
        absence = self._absence("2026-12-16 08:00", "2026-12-16 12:00", self.employee_a)
        self.assertEqual(self._wednesday(), self._of(("11:00", "16:00")))
        # The second hours of the morning are off, too
        self._second([("2", 7, 18)])
        self.assertEqual(self._wednesday(), self._of(("11:00", "18:00")))
        absence.unlink()
        self.assertEqual(self._wednesday(), self._of(("06:00", "18:00")))

    @freeze_time(NOON)
    def test_afternoon_off_with_second_schedule(self):
        self._absence("2026-12-16 12:00", "2026-12-16 16:00", self.employee_a)
        self.assertEqual(self._wednesday(), self._of(("07:00", "12:00")))
        self._second([("2", 10, 18)])
        self.assertEqual(self._wednesday(), self._of(("07:00", "12:00")))

    @freeze_time(NOON)
    def test_authorization_inside_the_day_changes_nothing(self):
        self._absence("2026-12-16 11:00", "2026-12-16 13:00", self.employee_a)
        self.assertEqual(self._wednesday(), self._of(("07:00", "16:00")))

    @freeze_time(NOON)
    def test_authorization_at_the_start(self):
        self._absence("2026-12-16 08:00", "2026-12-16 10:00", self.employee_a)
        self.assertEqual(self._wednesday(), self._of(("09:00", "16:00")))

    @freeze_time(NOON)
    def test_public_holiday(self):
        self._absence("2026-12-16 00:00", "2026-12-17 00:00")
        self.assertEqual(self._wednesday(), "public_holiday")
        # Also with time off on the same day
        self._absence("2026-12-16 08:00", "2026-12-16 16:00", self.employee_a)
        self.assertEqual(self._wednesday(), "public_holiday")

    @freeze_time(NOON)
    def test_holiday_until_23_59_59(self):
        self.employee_a.resource_calendar_id = self._hpe_schedule(
            [("2", 14, 19), ("2", 19, 24)]
        )
        self._absence("2026-12-16 00:00", "2026-12-16 23:59:59")
        self.assertEqual(self._wednesday(), "public_holiday")

    @freeze_time(NOON)
    def test_opening_is_a_full_minute(self):
        # The rest of a night shift after a day off: 11:00 PM, not 10:59 PM (F-05)
        self.employee_a.resource_calendar_id = self._hpe_schedule(NIGHT_LINES)
        self._absence("2026-12-16 00:00", "2026-12-16 23:59:59")
        self.assertEqual(
            self._wednesday(), [self._window("2026-12-16 23:00", "2026-12-17 06:00")]
        )

    @freeze_time(NOON)
    def test_holiday_of_another_schedule_or_company_ignored(self):
        other = self._hpe_schedule([("2", 8, 16)])
        day = ("2026-12-16 00:00", "2026-12-17 00:00")
        self._absence(*day, calendar_id=other.id)
        foreign = self._absence(*day, company=self.company_b)
        self.assertEqual(foreign.company_id, self.company_b)
        self.assertEqual(self._wednesday(), self._of(("07:00", "16:00")))
        with self.subTest("own schedule"):
            holiday = self._absence(*day, calendar_id=self.schedule.id)
            self.assertEqual(self._wednesday(), "public_holiday")
            holiday.unlink()
        with self.subTest("no company"):
            # Not possible on the form; older data may hold it
            self.env.flush_all()
            self.env.cr.execute(
                "UPDATE resource_calendar_leaves SET company_id = NULL WHERE id = %s",
                [foreign.id],
            )
            self.env.invalidate_all()
            self.assertEqual(self._wednesday(), "public_holiday")

    @freeze_time(NOON)
    def test_time_off_of_a_colleague_ignored(self):
        self._absence("2026-12-16 08:00", "2026-12-16 16:00", self.employee_b)
        self.assertEqual(self._wednesday(), self._of(("07:00", "16:00")))
        self.assertEqual(self._wednesday(self.employee_b), "time_off")

    @freeze_time(NOON)
    def test_training_is_work(self):
        self._absence(
            "2026-12-16 08:00", "2026-12-16 16:00", self.employee_a, time_type="other"
        )
        self.assertEqual(self._wednesday(), self._of(("07:00", "16:00")))

    @freeze_time(NOON)
    def test_flexible_full_day_and_two_hours(self):
        flexible = self._hpe_schedule([], schedule_type="flexible", hours_per_day=8)
        none = self.env["resource.calendar"]
        for calendar in (flexible, none):
            self.employee_a.write({"resource_calendar_id": calendar.id, "tz": CAIRO_TZ})
            for hours, expected in (
                (("08:00", "16:00"), "time_off"),
                (("10:00", "12:00"), "open"),
            ):
                with self.subTest(calendar=bool(calendar), hours=hours):
                    absence = self._absence(
                        *(f"2026-12-16 {hour}" for hour in hours),
                        self.employee_a,
                        calendar_id=calendar.id,
                    )
                    found = self._wednesday()
                    self.assertEqual(
                        found if isinstance(found, str) else "open", expected
                    )
                    absence.unlink()
            with self.subTest(calendar=bool(calendar), case="holiday"):
                holiday = self._absence("2026-12-16 00:00", "2026-12-16 23:59:59")
                self.assertEqual(self._wednesday(), "public_holiday")
                holiday.unlink()

    def test_cut_and_extend(self):
        def at(hour):
            return datetime(2026, 12, 16) + timedelta(hours=hour)

        def pairs(*hours):
            return [(at(start), at(stop)) for start, stop in hours]

        main = pairs((8, 12), (12, 16))
        self.assertEqual(cut(main, []), main)
        self.assertEqual(cut(main, pairs((11, 13))), pairs((8, 11), (13, 16)))
        # Less than a minute left is nothing
        self.assertEqual(cut(main, pairs((0, 16 - 0.01))), [])
        self.assertEqual(cut(main, pairs((0, 15))), pairs((15, 16)))
        second = pairs((6, 18))
        for absence, expected in (
            ((8, 16), (6, 18)),
            ((8, 10), (6, 10)),
            ((14, 16), (14, 18)),
            ((10, 12), (10, 12)),
        ):
            with self.subTest(absence=absence):
                self.assertEqual(
                    extend_absences(pairs(absence), main, second), pairs(expected)
                )
