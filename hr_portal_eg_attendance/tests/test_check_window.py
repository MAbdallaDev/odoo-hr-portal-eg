from odoo.tests import tagged

from .common import CAIRO_TZ, NIGHT_LINES, HpeShiftCommon


@tagged("post_install", "-at_install")
class TestCheckWindow(HpeShiftCommon):
    def assertCode(self, result, code):
        self.assertEqual((result["code"], result["ok"]), (code, code in self.DONE))

    DONE = ("checked_in", "checked_out")

    def _codes(self, *moments, action="check_in"):
        """The answer at every moment, each for a new day without attendances."""
        codes = []
        for moment in moments:
            codes.append(self._hpe_check_at(moment, action)["code"])
            self._hpe_attendances().unlink()
        return codes

    def test_edges_to_the_second(self):
        self.assertEqual(
            self._codes(
                "2026-12-16 06:59:59",
                "2026-12-16 07:00:00",
                "2026-12-16 16:00:00",
                "2026-12-16 16:00:01",
            ),
            ["too_early", "checked_in", "checked_in", "too_late"],
        )

    def test_minutes_of_the_setting(self):
        for minutes, before, opens in (
            (0, "07:59:59", "08:00:00"),
            (60, "06:59:59", "07:00:00"),
            (90, "06:29:59", "06:30:00"),
        ):
            with self.subTest(minutes=minutes):
                self.company_a.hpe_check_in_early_minutes = minutes
                self.assertEqual(
                    self._codes(f"2026-12-16 {before}", f"2026-12-16 {opens}"),
                    ["too_early", "checked_in"],
                )

    def test_late_check_in(self):
        self.assertCode(self._hpe_check_at("2026-12-16 11:30"), "checked_in")
        self.assertEqual(
            self._hpe_attendances().check_in, self._hpe_at("2026-12-16 11:30")
        )

    def test_reasons_and_messages(self):
        self.env["resource.calendar.leaves"].create(
            [
                {
                    "name": "HPE time off",
                    "date_from": self._hpe_at("2026-12-15 08:00"),
                    "date_to": self._hpe_at("2026-12-15 16:00"),
                    "resource_id": self.employee_a.resource_id.id,
                },
                {
                    "name": "HPE holiday",
                    "date_from": self._hpe_at("2026-12-14 00:00"),
                    "date_to": self._hpe_at("2026-12-14 23:59:59"),
                    "calendar_id": self.schedule.id,
                },
            ]
        )
        hr = "If you are working today, please contact HR."
        for moment, code, message in (
            ("2026-12-16 05:00", "too_early", "Check-in opens at 07:00 AM."),
            (
                "2026-12-16 17:00",
                "too_late",
                "Check-in closed at 04:00 PM. Please contact HR.",
            ),
            ("2026-12-15 08:00", "time_off", f"You have approved time off today. {hr}"),
            ("2026-12-14 08:00", "public_holiday", f"Today is a public holiday. {hr}"),
            (
                "2026-12-18 08:00",
                "day_off",
                f"Today is not a working day for you. {hr}",
            ),
        ):
            with self.subTest(code):
                result = self._hpe_check_at(moment)
                self.assertCode(result, code)
                self.assertEqual(
                    result["message"],
                    message,
                )
                self.assertEqual(result["state"], "checked_out")
        self.assertFalse(self._hpe_attendances())

    def test_second_check_in_refused(self):
        self.assertCode(self._hpe_check_at("2026-12-16 08:00"), "checked_in")
        self.assertCode(
            self._hpe_check_at("2026-12-16 09:00", "check_out"), "checked_out"
        )
        for moment in ("2026-12-16 09:01", "2026-12-16 20:00"):
            result = self._hpe_check_at(moment)
            self.assertCode(result, "already_today")
            self.assertEqual(
                result["message"],
                "You already checked in and out today. If this is a mistake, please "
                "contact HR.",
            )
        self.assertEqual(len(self._hpe_attendances()), 1)
        self.assertCode(self._hpe_check_at("2026-12-17 08:00"), "checked_in")

    def _hr_record(self, start, stop):
        self.env["hr.attendance"].create(
            {
                "employee_id": self.employee_a.id,
                "check_in": self._hpe_at(start),
                "check_out": self._hpe_at(stop),
            }
        )

    def test_check_in_of_hr_counts(self):
        self._hr_record("2026-12-16 07:30", "2026-12-16 09:00")
        self.assertCode(self._hpe_check_at("2026-12-16 10:00"), "already_today")

    def test_record_outside_the_window_keeps_the_shift(self):
        # A training before work does not use up the shift (F-03 of the review)
        self._hr_record("2026-12-16 05:00", "2026-12-16 06:00")
        self.assertCode(self._hpe_check_at("2026-12-16 08:00"), "checked_in")
        self._hpe_check_at("2026-12-16 16:00", "check_out")
        self.assertCode(self._hpe_check_at("2026-12-16 16:00"), "already_today")

    def test_corrected_check_in_before_the_window_counts(self):
        # HR moved the check-in to 06:50; the shift is still the same one
        self._hr_record("2026-12-16 06:50", "2026-12-16 12:00")
        self.assertCode(self._hpe_check_at("2026-12-16 13:00"), "already_today")

    def test_training_at_noon_before_a_night_shift(self):
        self.employee_a.resource_calendar_id = self._hpe_schedule(NIGHT_LINES)
        self._hr_record("2026-12-14 12:00", "2026-12-14 14:00")
        self.assertCode(self._hpe_check_at("2026-12-14 21:50"), "checked_in")

    def test_records_are_read_in_order_of_time(self):
        # Around the clock: 23:30 belongs to Wednesday, because 10:00 took Tuesday,
        # also when HR enters 10:00 afterwards
        self.employee_a.resource_calendar_id = self._hpe_schedule(
            [(day, 0, 24) for day in "0123456"]
        )
        self._hr_record("2026-12-15 23:30", "2026-12-15 23:40")
        self._hr_record("2026-12-15 10:00", "2026-12-15 11:00")
        self.assertCode(self._hpe_check_at("2026-12-16 10:00"), "already_today")

    def test_absence_record_of_odoo_does_not_count(self):
        self.env["hr.attendance"].create(
            {
                "employee_id": self.employee_a.id,
                "check_in": self._hpe_at("2026-12-16 07:30"),
                "check_out": self._hpe_at("2026-12-16 07:30:01"),
                "in_mode": "technical",
                "out_mode": "technical",
            }
        )
        self.assertCode(self._hpe_check_at("2026-12-16 08:00"), "checked_in")

    def test_several_a_day(self):
        self.company_a.hpe_several_check_ins = True
        for start, stop in (("08:00", "09:00"), ("10:00", "11:00")):
            self.assertCode(self._hpe_check_at(f"2026-12-16 {start}"), "checked_in")
            self.assertCode(
                self._hpe_check_at(f"2026-12-16 {start}:30"), "already_checked_in"
            )
            self.assertCode(
                self._hpe_check_at(f"2026-12-16 {stop}", "check_out"), "checked_out"
            )
        self.assertEqual(len(self._hpe_attendances()), 2)

    def test_several_keeps_the_window(self):
        self.company_a.hpe_several_check_ins = True
        self._hpe_check_at("2026-12-16 08:00")
        self._hpe_check_at("2026-12-16 09:00", "check_out")
        for moment, code in (
            ("2026-12-16 16:00:01", "too_late"),
            ("2026-12-17 06:59:59", "too_early"),
            ("2026-12-18 08:00", "day_off"),
        ):
            with self.subTest(code):
                self.assertCode(self._hpe_check_at(moment), code)

    def test_day_in_the_timezone_of_the_employee(self):
        # 23:30 in Cairo is 00:30 of the next day in Riyadh
        for tz, code in ((CAIRO_TZ, "already_today"), ("Asia/Riyadh", "checked_in")):
            with self.subTest(tz):
                self.employee_a.resource_calendar_id = self._hpe_schedule(
                    [], schedule_type="flexible", tz=tz
                )
                self._hpe_check_at("2026-12-16 21:00")
                self._hpe_check_at("2026-12-16 21:30", "check_out")
                self.assertCode(self._hpe_check_at("2026-12-16 23:30"), code)
                self._hpe_attendances().unlink()

    def test_late_for_the_night_shift_then_next_evening(self):
        self.employee_a.resource_calendar_id = self._hpe_schedule(NIGHT_LINES)
        self.assertCode(self._hpe_check_at("2026-12-14 00:30"), "checked_in")
        self.assertCode(
            self._hpe_check_at("2026-12-14 06:10", "check_out"), "checked_out"
        )
        result = self._hpe_check_at("2026-12-14 12:00")
        self.assertCode(result, "too_early")
        self.assertIn("9:00", result["message"])
        self.assertCode(self._hpe_check_at("2026-12-14 21:00"), "checked_in")
        self.assertCode(
            self._hpe_check_at("2026-12-15 06:00", "check_out"), "checked_out"
        )
        # The shift of Monday is used, although it is Tuesday
        self.assertCode(self._hpe_check_at("2026-12-15 05:59"), "already_today")

    def test_between_two_windows(self):
        self.schedule.hpe_second_calendar_id = self._hpe_schedule([("2", 20, 23)])
        result = self._hpe_check_at("2026-12-16 17:00")
        self.assertCode(result, "too_early")
        self.assertIn("7:00", result["message"])
        self.assertCode(self._hpe_check_at("2026-12-16 19:00"), "checked_in")

    def test_check_out_after_work(self):
        self._hpe_check_at("2026-12-16 08:00")
        self.assertCode(
            self._hpe_check_at("2026-12-16 21:00", "check_out"), "checked_out"
        )
        self.assertEqual(
            self._hpe_attendances().check_out, self._hpe_at("2026-12-16 21:00")
        )

    def test_ten_requests_one_attendance(self):
        codes = [
            self._hpe_check_at(f"2026-12-16 08:00:{second:02}")["code"]
            for second in range(10)
        ]
        self.assertEqual(codes, ["checked_in"] + ["already_checked_in"] * 9)
        self._hpe_check_at("2026-12-16 12:00", "check_out")
        codes = [
            self._hpe_check_at(f"2026-12-16 12:01:{second:02}")["code"]
            for second in range(10)
        ]
        self.assertEqual(codes, ["already_today"] * 10)
        self.assertEqual(len(self._hpe_attendances()), 1)

    def test_refusal_writes_nothing(self):
        self._hpe_check_at("2026-12-15 08:00")
        self._hpe_check_at("2026-12-15 16:00", "check_out")
        done = self._hpe_attendances()
        before = done.read()
        for moment, action in (
            ("2026-12-15 17:00", "check_in"),
            ("2026-12-16 06:00", "check_in"),
            ("2026-12-16 16:30", "check_in"),
            ("2026-12-16 10:00", "check_out"),
            ("2026-12-18 10:00", "check_in"),
        ):
            with self.subTest(moment=moment):
                self.assertIs(self._hpe_check_at(moment, action)["ok"], False)
                self.assertEqual(self._hpe_attendances(), done)
        done.invalidate_recordset()
        self.assertEqual(done.read(), before)
