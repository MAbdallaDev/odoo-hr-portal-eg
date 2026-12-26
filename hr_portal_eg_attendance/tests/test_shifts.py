from datetime import date, datetime, timedelta

from freezegun import freeze_time

from odoo import Command
from odoo.tests import tagged

from ..tools.shifts import group_shifts, work_days
from .common import CAIRO_TZ, WORK_DAYS, HpeShiftCommon

WEDNESDAY = date(2026, 12, 16)
NOON = "2026-12-16 10:00:00"  # 12:00 in Cairo
LAST_MOMENT = timedelta(microseconds=1)
NIGHT = [(day, 22, 24) for day in WORK_DAYS] + [
    (day, 0, 6) for day in ("0", "1", "2", "3", "4")
]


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
        self.employee_a.resource_calendar_id = self._hpe_schedule(NIGHT)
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
                self.employee_a.resource_calendar_id = self._hpe_schedule(NIGHT)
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
