from datetime import date, timedelta
from unittest.mock import patch

from freezegun import freeze_time
from lxml import etree

from odoo.exceptions import UserError
from odoo.fields import Domain
from odoo.tests import tagged
from odoo.tools import mute_logger
from odoo.tools.safe_eval import safe_eval

from .common import NIGHT_LINES, HpeShiftCommon

TUESDAY = "2026-12-15"
WEDNESDAY = "2026-12-16"
DAILY_MORNINGS = [(day, 0, 9) for day in "0123456"]
HR_EMPLOYEE = "odoo.addons.hr_attendance.models.hr_employee.HrEmployee"


class HpeLeftOpenCase(HpeShiftCommon):
    def _forget(self, moment=f"{TUESDAY} 08:00"):
        """A check-in without a check-out."""
        self.assertEqual(self._hpe_check_at(moment)["code"], "checked_in")
        return self._hpe_attendances()[-1:]

    def _status(self, moment):
        with freeze_time(self._hpe_at(moment)):
            return self.employee_a.with_user(self.user_a)._hpe_attendance_status()


@tagged("post_install", "-at_install")
class TestLeftOpen(HpeLeftOpenCase):
    def test_new_day_can_start(self):
        old = self._forget()
        status = self._status(f"{WEDNESDAY} 08:00")
        self.assertEqual(status["state"], "checked_out")
        self.assertFalse(status["open"])
        self.assertEqual(status["left_open"], old)
        self.assertIs(status["refusal"], False)
        self.assertEqual(status["missed"], [date(2026, 12, 15)])

        result = self._hpe_check_at(f"{WEDNESDAY} 08:00")
        self.assertEqual((result["code"], result["state"]), ("checked_in",) * 2)
        new = self._hpe_attendances() - old
        self.assertEqual(new.check_in, self._hpe_at(f"{WEDNESDAY} 08:00"))
        self.assertFalse(new.check_out)
        status = self._status(f"{WEDNESDAY} 09:00")
        self.assertEqual((status["state"], status["open"]), ("checked_in", new))
        # The message stays until HR has corrected the day
        self.assertEqual(status["missed"], [date(2026, 12, 15)])
        self.assertEqual(
            self._hpe_check_at(f"{WEDNESDAY} 16:00", "check_out")["code"], "checked_out"
        )
        self.assertAlmostEqual(new.worked_hours, 8.0)

    def test_old_day_has_no_hours_and_a_mark(self):
        old = self._forget()
        self._hpe_check_at(f"{WEDNESDAY} 08:00")
        self.assertEqual(old.check_out, old.check_in + timedelta(seconds=1))
        self.assertLess(old.worked_hours, 0.001)
        self.assertEqual((old.in_mode, old.out_mode), ("hpe_portal", "technical"))
        self.assertFalse(old.hpe_out_work_location_id)
        # Odoo shows it in red
        self.assertEqual(old.color, 1)

    def test_note_for_hr(self):
        self.env["res.lang"]._activate_lang("fr_FR")
        old = self._forget()
        messages = old.message_ids
        self._hpe_check_at(f"{WEDNESDAY} 08:00")
        # Odoo also logs the change of the check-out; that message has no body
        note = (old.message_ids - messages).filtered("body")
        self.assertEqual(len(note), 1)
        self.assertEqual(
            str(note.body),
            "<p>The employee did not check out and checked in again on 12/16/2026. "
            "This attendance counts no hours until HR enters the real check-out "
            "time.</p>",
        )
        self.assertEqual(note.subtype_id, self.env.ref("mail.mt_note"))
        self.assertEqual(note.author_id, self.env.ref("base.partner_root"))
        self.assertFalse(note.notified_partner_ids)

        # The language of the company, not the one of the employee
        old.message_ids.unlink()
        self.company_a.partner_id.lang = "fr_FR"
        with freeze_time(self._hpe_at(f"{WEDNESDAY} 08:00")):
            self.employee_a._hpe_attendance_end_left_open(old)
        self.assertIn("16/12/2026", str(self._last_note(old).body))

    def _last_note(self, attendance):
        return attendance.message_ids.filtered("body").sorted("id")[-1:]

    def test_hr_enters_the_time(self):
        old = self._forget()
        self._hpe_check_at(f"{WEDNESDAY} 08:00")
        old.check_out = self._hpe_at(f"{TUESDAY} 16:30")
        self.assertEqual(old.out_mode, "manual")
        self.assertAlmostEqual(old.worked_hours, 8.5)
        self.assertEqual(self._status(f"{WEDNESDAY} 09:00")["missed"], [])

    def test_not_touched_before_an_accepted_check_in(self):
        old = self._forget()
        before = old.read()
        with freeze_time(self._hpe_at(f"{WEDNESDAY} 09:00")):
            self.employee_a.with_user(self.user_a)._hpe_attendance_page_values()
            self.employee_a.with_user(self.user_a)._hpe_attendance_status_card()
        for moment, action, values, code in (
            (f"{WEDNESDAY} 05:00", "check_in", {}, "too_early"),
            (f"{WEDNESDAY} 08:00", "check_in", {"lat": 1.0}, "outside"),
            (f"{WEDNESDAY} 08:00", "check_in", {"accuracy": 9999}, "low_accuracy"),
            (f"{WEDNESDAY} 08:00", "check_out", {}, "missed_check_out"),
            ("2026-12-18 08:00", "check_in", {}, "day_off"),
        ):
            with self.subTest(code):
                result = self._hpe_check_at(moment, action, **values)
                self.assertEqual(result["code"], code)
                self.assertEqual(result["state"], "checked_out")
        old.invalidate_recordset()
        self.assertEqual(old.read(), before)
        self.assertEqual(self._hpe_attendances(), old)

    def test_check_out_refused(self):
        self._forget()
        result = self._hpe_check_at(f"{WEDNESDAY} 08:00", "check_out")
        self.assertEqual(
            (result["ok"], result["code"], result["message"]),
            (
                False,
                "missed_check_out",
                "You did not check out on 12/15/2026. Please contact HR.",
            ),
        )

    def test_overtime_after_midnight(self):
        old = self._forget(f"{TUESDAY} 10:00")
        self.assertEqual(self._status(f"{WEDNESDAY} 01:00")["open"], old)
        self.assertEqual(
            self._hpe_check_at(f"{WEDNESDAY} 01:00", "check_out")["code"], "checked_out"
        )
        self.assertEqual(old.check_out, self._hpe_at(f"{WEDNESDAY} 01:00"))
        self.assertEqual(self._hpe_check_at(f"{WEDNESDAY} 08:00")["code"], "checked_in")

    def test_no_limit_on_the_same_day(self):
        # 16 hours 59 minutes after the check-in, but still the same working day
        old = self._forget(f"{TUESDAY} 07:00")
        self.assertEqual(self._status(f"{TUESDAY} 23:59:59")["open"], old)
        self.assertEqual(self._status(f"{WEDNESDAY} 00:00")["left_open"], old)

    def test_border_next_check_in(self):
        old = self._forget(f"{TUESDAY} 16:00")
        self.assertEqual(self._status(f"{WEDNESDAY} 06:59:59")["open"], old)
        status = self._status(f"{WEDNESDAY} 07:00:00")
        self.assertEqual(status["left_open"], old)
        self.assertIs(status["refusal"], False)

    def test_border_16_hours(self):
        # Thursday 12:00; Friday is free, so no check-in opens
        old = self._forget("2026-12-17 12:00")
        self.assertEqual(self._status("2026-12-18 04:00:00")["open"], old)
        self.assertEqual(self._status("2026-12-18 04:00:01")["left_open"], old)

    def test_flexible_schedule_has_no_opening(self):
        # No hours, so only the 16 hours decide: work until after midnight is possible
        self.employee_a.resource_calendar_id = self._hpe_schedule(
            [], schedule_type="flexible"
        )
        old = self._forget(f"{TUESDAY} 20:00")
        self.assertEqual(self._status(f"{WEDNESDAY} 12:00:00")["open"], old)
        self.assertEqual(self._status(f"{WEDNESDAY} 12:00:01")["left_open"], old)
        self.assertEqual(
            self._hpe_check_at(f"{WEDNESDAY} 01:00", "check_out")["code"], "checked_out"
        )

    def test_night_shift_is_not_forgotten(self):
        self.employee_a.resource_calendar_id = self._hpe_schedule(NIGHT_LINES)
        old = self._forget("2026-12-13 22:00")
        self.assertEqual(self._status("2026-12-14 06:30")["open"], old)
        self.assertEqual(self._status("2026-12-14 14:00")["open"], old)
        self.assertEqual(self._status("2026-12-14 14:00:01")["left_open"], old)
        self.assertEqual(
            self._hpe_check_at("2026-12-14 06:30", "check_out")["code"], "checked_out"
        )

    def test_start_at_midnight_is_the_day_of_tomorrow(self):
        self.employee_a.resource_calendar_id = self._hpe_schedule([("2", 0, 8)])
        old = self._forget(f"{TUESDAY} 23:10")
        self.assertEqual(self._status(f"{TUESDAY} 23:20")["open"], old)
        self.assertEqual(self._status(f"{WEDNESDAY} 20:00")["open"], old)

    def _schedule(self, *lines):
        self.employee_a.resource_calendar_id = self._hpe_schedule(list(lines))

    def assertOpen(self, moment, attendance):
        """At this moment the person is at work and may check out."""
        status = self._status(moment)
        self.assertEqual(status["open"], attendance, moment)
        self.assertFalse(status["missed"], moment)

    def test_shift_of_16_hours_can_check_out(self):
        # 17:00 to 09:00 of the next day (F-01 of the review)
        self._schedule(*[(day, 17, 24) for day in "0123456"], *DAILY_MORNINGS)
        old = self._forget("2026-12-14 16:45")
        for moment in ("2026-12-15 08:50", "2026-12-15 09:00", "2026-12-15 09:10"):
            self.assertOpen(moment, old)
        self.assertEqual(
            self._hpe_check_at("2026-12-15 09:10", "check_out")["code"], "checked_out"
        )
        self.assertEqual(self._hpe_check_at("2026-12-15 16:30")["code"], "checked_in")

    def test_shift_of_16_hours_forgotten(self):
        # Four hours of overtime after a long shift; then it is forgotten
        self._schedule(*[(day, 17, 24) for day in "0123456"], *DAILY_MORNINGS)
        old = self._forget("2026-12-14 16:45")
        self.assertOpen("2026-12-15 13:00:00", old)
        self.assertEqual(self._status("2026-12-15 13:00:01")["left_open"], old)

    def test_duty_of_24_hours(self):
        # 08:00 to 08:00 of the next day, on Monday and Wednesday
        self._schedule(("0", 8, 24), ("1", 0, 8), ("2", 8, 24), ("3", 0, 8))
        old = self._forget("2026-12-14 07:30")
        for moment in ("2026-12-15 00:30", "2026-12-15 08:00", "2026-12-15 12:00:00"):
            self.assertOpen(moment, old)
        self.assertEqual(self._status("2026-12-15 12:00:01")["left_open"], old)
        self.assertEqual(
            self._hpe_check_at("2026-12-15 08:15", "check_out")["code"], "checked_out"
        )
        self.assertEqual(self._hpe_check_at("2026-12-15 08:20")["code"], "too_late")
        self.assertEqual(self._hpe_check_at("2026-12-16 08:00")["code"], "checked_in")

    def test_shift_of_20_hours_forgotten(self):
        # 08:00 to 04:00: the next check-in opens three hours after the end
        self._schedule(
            *[(day, *hours) for day in "0123456" for hours in ((8, 24), (0, 4))]
        )
        old = self._forget("2026-12-14 08:00")
        for moment in ("2026-12-15 04:00", "2026-12-15 06:59:59"):
            self.assertOpen(moment, old)
        self.assertEqual(self._status("2026-12-15 07:00")["left_open"], old)
        self.assertEqual(self._hpe_check_at("2026-12-15 07:30")["code"], "checked_in")
        self.assertLess(old.worked_hours, 0.001)

    def test_next_check_in_opens_before_the_end(self):
        # 08:00 to 07:30: the next one opens at 07:00, while the person is at work
        self._schedule(
            *[(day, *hours) for day in "0123456" for hours in ((8, 24), (0, 7.5))]
        )
        old = self._forget("2026-12-14 08:00")
        for moment in ("2026-12-15 07:10", "2026-12-15 07:40"):
            self.assertOpen(moment, old)
        self.assertEqual(
            self._hpe_check_at("2026-12-15 07:40", "check_out")["code"], "checked_out"
        )

    def test_schedule_around_the_clock(self):
        # The demo schedule "every day, any time"
        self._schedule(*[(day, 0, 24) for day in "0123456"])
        old = self._forget("2026-12-14 23:50")
        for moment in ("2026-12-15 00:01", "2026-12-15 08:00", "2026-12-15 15:50:00"):
            self.assertOpen(moment, old)
        self.assertEqual(self._status("2026-12-15 15:50:01")["left_open"], old)
        # On the working day itself there is no limit, as with a flexible schedule
        self.assertEqual(
            self._hpe_check_at("2026-12-15 07:00", "check_out")["code"], "checked_out"
        )

    def test_start_at_midnight_forgotten(self):
        # The next shift opens at 23:00, still on the working day of the last one (F-02)
        self._schedule(*[(day, 0, 8) for day in "0123456"])
        old = self._forget("2026-12-13 23:10")
        self.assertOpen("2026-12-14 12:00", old)
        self.assertOpen("2026-12-14 22:59:59", old)
        status = self._status("2026-12-14 23:05")
        self.assertEqual((status["left_open"], status["refusal"]), (old, False))
        self.assertEqual(
            self._hpe_check_at("2026-12-14 23:05", "check_out")["code"],
            "missed_check_out",
        )
        self.assertEqual(self._hpe_check_at("2026-12-14 23:05")["code"], "checked_in")
        self.assertEqual(old.out_mode, "technical")
        self.assertLess(old.worked_hours, 0.001)

    def test_overtime_when_the_next_day_opens_early(self):
        # With 720 minutes the shift of tomorrow opens at 20:00 today
        self.company_a.hpe_check_in_early_minutes = 720
        old = self._forget(f"{TUESDAY} 08:00")
        self.assertOpen(f"{TUESDAY} 21:30", old)
        self.assertEqual(self._status(f"{WEDNESDAY} 00:00:01")["left_open"], old)

    def test_later_record_of_hr(self):
        old = self._forget("2026-12-14 08:00")
        self.env["hr.attendance"].create(
            {
                "employee_id": self.employee_a.id,
                "check_in": self._hpe_at(f"{TUESDAY} 08:00"),
                "check_out": self._hpe_at(f"{TUESDAY} 16:00"),
            }
        )
        self.assertEqual(self._status(f"{WEDNESDAY} 08:00")["left_open"], old)
        self.assertEqual(self._hpe_check_at(f"{WEDNESDAY} 08:00")["code"], "checked_in")
        self.assertEqual(old.out_mode, "technical")
        self.assertEqual(len(self._open()), 1)

    def _open(self):
        return self._hpe_attendances().filtered(lambda record: not record.check_out)

    def test_automatic_check_out_of_odoo_first(self):
        self.company_a.write({"auto_check_out": True, "auto_check_out_tolerance": 2})
        old = self._forget()
        with freeze_time(self._hpe_at(f"{WEDNESDAY} 04:00")):
            self.env["hr.attendance"]._cron_auto_check_out()
        self.assertEqual(old.out_mode, "auto_check_out")
        closed = old.check_out
        self.assertEqual(self._status(f"{WEDNESDAY} 08:00")["missed"], [])
        self.assertEqual(self._hpe_check_at(f"{WEDNESDAY} 08:00")["code"], "checked_in")
        self.assertEqual((old.out_mode, old.check_out), ("auto_check_out", closed))

    def test_failure_undoes_both(self):
        old = self._forget()
        messages = old.message_ids
        with (
            patch(
                f"{HR_EMPLOYEE}._attendance_action_change",
                autospec=True,
                side_effect=UserError("HPE"),
            ),
            mute_logger("odoo.addons.hr_portal_eg_attendance.models.hr_employee"),
        ):
            result = self._hpe_check_at(f"{WEDNESDAY} 08:00")
        self.assertEqual((result["code"], result["state"]), ("error", "checked_out"))
        self.env.invalidate_all()
        self.assertFalse(old.check_out)
        self.assertNotEqual(old.out_mode, "technical")
        self.assertEqual(old.message_ids, messages)
        self.assertEqual(self._hpe_attendances(), old)

    def test_never_two_open(self):
        actions = ("check_in", "check_out", "check_in", "check_in")
        for several in (False, True):
            self.company_a.hpe_several_check_ins = several
            for day in range(13, 18):
                for hour in (6, 8, 12, 17):
                    for minute, action in enumerate(actions[day % 2 :]):
                        moment = f"2026-12-{day} {hour:02}:{minute:02}"
                        self._hpe_check_at(moment, action)
                        self.assertLessEqual(len(self._open()), 1)
            days = self._hpe_attendances().mapped("date")
            if not several:
                self.assertEqual(len(days), len(set(days)))
            self._hpe_attendances().unlink()

    def test_message_shows_three_days(self):
        for day in (8, 9, 10, 13, 14, 15):
            self._forget(f"2026-12-{day:02} 08:00")
        self.assertEqual(
            self._status(f"{WEDNESDAY} 08:00")["missed"],
            [date(2026, 12, day) for day in (15, 14, 13)],
        )

    def test_absence_record_of_odoo_is_not_forgotten(self):
        self.env["hr.attendance"].create(
            {
                "employee_id": self.employee_a.id,
                "check_in": self._hpe_at(f"{TUESDAY} 12:00"),
                "check_out": self._hpe_at(f"{TUESDAY} 12:00:01"),
                "in_mode": "technical",
                "out_mode": "technical",
            }
        )
        self.assertEqual(self._status(f"{WEDNESDAY} 08:00")["missed"], [])


@tagged("post_install", "-at_install")
class TestLeftOpenBackend(HpeLeftOpenCase):
    """HR finds the forgotten days with one filter (FR-047)."""

    def _filter(self):
        """What the filter of the search view finds on Wednesday."""
        arch = self.env["hr.attendance"].get_view(
            self.env.ref("hr_attendance.hr_attendance_view_filter").id, "search"
        )["arch"]
        [node] = etree.fromstring(arch).xpath("//filter[@name='hpe_missed_check_out']")
        self.assertEqual(node.get("string"), "Missing check-out")
        domain = Domain("employee_id", "=", self.employee_a.id) & Domain(
            safe_eval(node.get("domain"))
        )
        with freeze_time(self._hpe_at(f"{WEDNESDAY} 12:00")):
            return self.env["hr.attendance"].search(domain, order="check_in")

    def test_filter_finds_old_open_and_marked(self):
        old = self._forget(f"{TUESDAY} 08:00")
        self.assertEqual(self._filter(), old)
        self._hpe_check_at(f"{WEDNESDAY} 08:00")
        # The open attendance of today is not forgotten
        self.assertEqual(old.out_mode, "technical")
        self.assertEqual(self._filter(), old)
        old.check_out = self._hpe_at(f"{TUESDAY} 16:00")
        self.assertFalse(self._filter())

    def test_filter_leaves_absence_records_out(self):
        moment = self._hpe_at(f"{TUESDAY} 12:00")
        self.env["hr.attendance"].create(
            {
                "employee_id": self.employee_a.id,
                "check_in": moment,
                "check_out": moment + timedelta(seconds=1),
                "in_mode": "technical",
                "out_mode": "technical",
            }
        )
        self.assertFalse(self._filter())

    def test_form_warning(self):
        arch = self.env["hr.attendance"].get_view(
            self.env.ref("hr_attendance.hr_attendance_view_form").id, "form"
        )["arch"]
        [warning] = etree.fromstring(arch).xpath("//sheet/div[@name='hpe_missed']")
        self.assertIn("alert-warning", warning.get("class"))
        self.assertIn("This day counts no hours.", " ".join(warning.itertext()))
        for in_mode, out_mode, shown in (
            ("hpe_portal", "technical", True),
            ("kiosk", "technical", True),
            ("technical", "technical", False),
            ("hpe_portal", "manual", False),
        ):
            with self.subTest(in_mode=in_mode, out_mode=out_mode):
                hidden = safe_eval(
                    warning.get("invisible"), {"in_mode": in_mode, "out_mode": out_mode}
                )
                self.assertEqual(not hidden, shown)
