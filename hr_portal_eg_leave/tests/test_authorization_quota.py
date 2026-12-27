"""What is left of the authorizations of a month (spec 018, D28 and D29).

The clock stands on Tuesday 12 January 2027. The quota is the one of the demo and of the
quickstart: 8 hours, added at the end of each month, never more than 8.
"""

from datetime import date

from freezegun import freeze_time
from lxml import html

from odoo.tests import Form, tagged

from odoo.addons.hr_portal_eg.tools.validation import HpeUserError

from .common import HpeLeaveCommon, HpeLeaveHttpCommon
from .test_authorization import BALANCE, TOO_LONG
from .test_time_off_controller import PAGE, HpeTimeOffFormMixin

NOW = "2027-01-12 10:00:00"


class HpeQuotaMixin:
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.type_hours.requires_allocation = True
        for employee in (cls.employee_a, cls.employee_b):
            cls._hpe_quota(employee, cls.type_hours)

    def _book(self, day, hours, employee=None, state="confirm"):
        """A request that exists already, from 9:00 on, as HR or the portal made it."""
        return self._hpe_make_leave(
            employee or self.employee_a,
            self.type_hours,
            day,
            day,
            state=state,
            request_hour_from=9,
            request_hour_to=9 + hours,
        )

    def _posted(self, day, hours):
        return {
            "request_date_from": day.isoformat(),
            "request_hour_from": "13.0",
            "request_hour_to": str(13.0 + hours),
        }


@tagged("post_install", "-at_install", "hpe_security")
@freeze_time(NOW)
class TestAuthorizationQuota(HpeQuotaMixin, HpeLeaveCommon):
    def setUp(self):
        super().setUp()
        self.employee = self.employee_a.with_user(self.user_a)

    def _text(self, day=date(2027, 1, 12)):
        left = self.employee._hpe_authorization_left(self.type_hours.sudo(), day)
        return left and left["text"]

    def _send(self, day, hours):
        leave_id = self.employee._hpe_leave_create(
            self._posted(day, hours), authorization=True
        )
        return self.env["hr.leave"].browse(leave_id)

    def assertRefused(self, day, hours, message):
        domain = [("employee_id", "=", self.employee_a.id)]
        before = self.env["hr.leave"].search(domain)
        with self.assertRaises(HpeUserError) as caught:
            self._send(day, hours)
        self.assertEqual(str(caught.exception), message)
        self.assertEqual(self.env["hr.leave"].search(domain), before)

    def test_pending_counts(self):
        self.assertEqual(self._text(), "Left this month: 8 hours.")
        self._book(date(2027, 1, 13), 3)
        self.assertEqual(self._text(), "Left this month: 5 hours.")
        self._book(date(2027, 1, 14), 1, state="validate")
        self.assertEqual(self._text(), "Left this month: 4 hours.")
        self._book(date(2027, 1, 15), 2, state="refuse")
        self.assertEqual(self._text(), "Left this month: 4 hours.")

    def test_later_request_of_the_month_counts(self):
        for day in (20, 21):
            self._book(date(2027, 1, day), 3)
        self.assertEqual(self._text(), "Left this month: 2 hours.")
        self.assertRefused(
            date(2027, 1, 13), 3, TOO_LONG.format(left="Left this month: 2 hours.")
        )
        self.assertTrue(self._send(date(2027, 1, 13), 2))

    def test_refused_with_the_amount(self):
        for day, hours in ((13, 3), (14, 3), (15, 1)):
            self._book(date(2027, 1, day), hours)
        self.assertRefused(
            date(2027, 1, 18), 2, TOO_LONG.format(left="Left this month: 1 hour.")
        )

    def test_used_up(self):
        for day, hours in ((13, 3), (14, 3), (15, 2)):
            self._book(date(2027, 1, day), hours)
        self.assertRefused(
            date(2027, 1, 18), 1, TOO_LONG.format(left="Left this month: 0 hours.")
        )

    def test_exactly_the_rest(self):
        for day in (13, 14):
            self._book(date(2027, 1, day), 3)
        self.assertTrue(self._send(date(2027, 1, 18), 2))
        self.assertEqual(self._text(), "Left this month: 0 hours.")

    def test_later_month_is_named(self):
        february = date(2027, 2, 10)
        self._book(date(2027, 1, 13), 3, state="validate")
        self.assertEqual(self._text(february), "Left in February 2027: 8 hours.")
        self._send(february, 3)
        self.assertEqual(self._text(february), "Left in February 2027: 5 hours.")
        # The request of February takes nothing from January.
        self.assertEqual(self._text(), "Left this month: 5 hours.")
        self._send(date(2027, 2, 11), 3)
        self.assertRefused(
            date(2027, 2, 3),
            3,
            TOO_LONG.format(left="Left in February 2027: 2 hours."),
        )

    def test_past_month_shows_nothing(self):
        december = date(2026, 12, 15)
        self.assertIsNone(self._text(december))
        leave = self._book(december, 2)
        self.assertEqual(
            self.employee._hpe_leave_detail_values(leave.id)["left_text"], ""
        )
        preview = self.employee._hpe_leave_preview(
            self._posted(date(2026, 12, 16), 1), authorization=True
        )
        # Not a missing key: the script removes the text of the day chosen before.
        self.assertEqual((preview["ok"], preview["balance"]), (True, ""))

    def test_no_allocation_shows_nothing(self):
        self.type_hours.requires_allocation = False
        self.assertIsNone(self._text())
        values = self.employee._hpe_authorization_form_values()
        self.assertEqual((values["remaining_text"], values["left_text"]), ("", ""))
        preview = self.employee._hpe_leave_preview(
            self._posted(date(2027, 1, 13), 1), authorization=True
        )
        self.assertNotIn("balance", preview)
        for day in (13, 14, 15):
            leave = self._send(date(2027, 1, day), 3)
        self.assertEqual(
            self.employee._hpe_leave_detail_values(leave.id)["left_text"], ""
        )

    def test_allocation_without_a_plan(self):
        """It does not come back every month: no month in the text."""
        self.env["hr.leave.allocation"].search(
            [("holiday_status_id", "=", self.type_hours.id)]
        ).action_refuse()
        self.assertIsNone(self._text())
        self._hpe_allocate(self.employee_a, self.type_hours, 0.5)
        self._book(date(2027, 1, 20), 3)
        for day in (date(2027, 1, 12), date(2027, 2, 10)):
            with self.subTest(day=day):
                self.assertEqual(self._text(day), "Left: 1 hour.")
        self.assertRefused(date(2027, 1, 13), 2, BALANCE)

    def test_allocation_of_later_days_does_not_count(self):
        # Eight more hours that begin on 20 January
        self.env["hr.leave.allocation"].create(
            {
                "name": "HPE Later",
                "employee_id": self.employee_a.id,
                "holiday_status_id": self.type_hours.id,
                "number_of_days": 1,
                "date_from": date(2027, 1, 20),
            }
        ).action_approve()
        self.assertEqual(self._text(), "Left this month: 8 hours.")
        self.assertEqual(self._text(date(2027, 1, 21)), "Left this month: 16 hours.")

    def test_last_day_and_december(self):
        with freeze_time("2027-12-31 10:00:00"):
            last_day = date(2027, 12, 31)
            self._book(last_day, 3)
            self.assertEqual(self._text(last_day), "Left this month: 5 hours.")
            self.assertEqual(
                self._text(date(2028, 1, 5)), "Left in January 2028: 5 hours."
            )
        with freeze_time("2027-12-01 10:00:00"):
            self.assertEqual(self._text(date(2027, 12, 1)), "Left this month: 5 hours.")
            self.assertRefused(
                date(2027, 12, 1),
                3.5,
                "An authorization must be from 1 to 3 hours.",
            )
            self._send(date(2027, 12, 1), 3)
            self.assertRefused(
                last_day, 3, TOO_LONG.format(left="Left this month: 2 hours.")
            )

    def test_new_month_is_full_again(self):
        self._book(date(2027, 1, 13), 3, state="validate")
        with freeze_time("2027-02-01 10:00:00"):
            self.env["hr.leave.allocation"]._update_accrual()
            self.assertEqual(self._text(date(2027, 2, 1)), "Left this month: 8 hours.")

    def test_withdrawn_comes_back(self):
        leave = self._send(date(2027, 1, 13), 3)
        approved = self._book(date(2027, 1, 14), 2, state="validate")
        self.assertEqual(self._text(), "Left this month: 3 hours.")
        self.employee._hpe_leave_withdraw(leave.id)
        self.assertEqual(self._text(), "Left this month: 6 hours.")
        self.employee._hpe_leave_cancel(approved.id)
        self.assertEqual(self._text(), "Left this month: 8 hours.")

    def test_type_that_allows_a_negative_balance(self):
        """Odoo's own setting: HR lets people borrow, the portal does not forbid it."""
        self.type_hours.write({"allows_negative": True, "max_allowed_negative": 2})
        for day in (13, 14):
            self._book(date(2027, 1, day), 3)
        self.assertTrue(self._send(date(2027, 1, 18), 3))
        self.assertEqual(self._text(), "Left this month: -1 hours.")
        self.assertRefused(
            date(2027, 1, 19), 2, TOO_LONG.format(left="Left this month: -1 hours.")
        )

    def _hr(self, model, view=None):
        """A backend form of Odoo, as a Time Off administrator opens it."""
        return Form(self.env[model].with_user(self.hr_user), view=view)

    def test_setup_of_the_quickstart(self):
        """Quickstart of spec 018, part 8, with the forms of Odoo and no other value."""
        self.env["hr.leave.allocation"].search(
            [("holiday_status_id", "=", self.type_hours.id)]
        ).action_refuse()
        self.hr_user = self._hpe_new_user(
            "hpe_hr", "base.group_user,hr_holidays.group_hr_holidays_manager"
        )
        self.type_hours.requires_allocation = False

        # Step 1: the type.
        with Form(self.type_hours.with_user(self.hr_user)) as leave_type:
            leave_type.requires_allocation = True
        # Step 2: the plan. "At the end" is what Odoo proposes.
        plan_form = self._hr("hr.leave.accrual.plan")
        plan_form.name = "Authorizations: 8 hours a month"
        self.assertEqual(plan_form.accrued_gain_time, "end")
        plan = plan_form.save()
        # The button "Create a milestone" opens this form.
        context = plan.action_create_accrual_plan_level()["context"]
        level_model = self.env["hr.leave.accrual.level"].with_user(self.hr_user)
        level_form = Form(
            level_model.with_context(**{"default_accrual_plan_id": plan.id, **context})
        )
        level_form.added_value = 8
        level_form.added_value_type = "hour"
        level_form.frequency = "monthly"
        self.assertEqual(level_form.first_day, "1")
        level_form.cap_accrued_time = True
        level_form.maximum_leave = 8
        level = level_form.save()
        self.assertEqual(plan.level_ids, level)

        def allocate(employee, start):
            view = "hr_holidays.hr_leave_allocation_view_form_manager"
            form = self._hr("hr.leave.allocation", view)
            form.name = "Authorizations"
            form.employee_id = employee
            form.holiday_status_id = self.type_hours
            form.allocation_type = "accrual"
            form.accrual_plan_id = plan
            form.date_from = start
            allocation = form.save()
            if allocation.state != "validate":
                allocation.action_approve()
            return allocation

        def left(employee, day):
            leave_type = self.type_hours.sudo()
            return employee._hpe_authorization_left(leave_type, day)["amount"]

        # Step 3: one employee, from one month before the first month with a quota.
        december, february = date(2026, 12, 1), date(2027, 2, 9)
        allocate(self.employee_a, december)
        self.assertEqual(self._text(), "Left this month: 8 hours.")
        self._book(february, 3)
        self.assertEqual(self._text(february), "Left in February 2027: 5 hours.")

        # The mistake to avoid, a start in this month: this month has no hours.
        january = date(2027, 1, 1)
        too_late = allocate(self.employee_b, january)
        self.assertEqual(left(self.employee_b, january), 0)
        self.assertEqual(left(self.employee_b, february), 8)
        too_late.action_refuse()

        # Step 4: many employees at once.
        wizard = self._hr("hr.leave.allocation.generate.multi.wizard")
        wizard.employee_ids.add(self.employee_b)
        wizard.holiday_status_id = self.type_hours
        wizard.allocation_type = "accrual"
        wizard.accrual_plan_id = plan
        wizard.date_from = december
        self.assertEqual(wizard.duration, 0)
        wizard.save().action_generate_allocations()
        self.assertEqual(left(self.employee_b, date(2027, 1, 12)), 8)
        self.assertEqual(left(self.employee_b, february), 8)

        # Other numbers: 4 hours, in the milestone and in the cap.
        with Form(level) as level_form:
            level_form.added_value = 4
            level_form.maximum_leave = 4
        self.assertEqual(self._text(february), "Left in February 2027: 1 hour.")

    def test_colleague_has_no_effect(self):
        self._book(date(2027, 1, 13), 3, employee=self.employee_b)
        self.assertEqual(self._text(), "Left this month: 8 hours.")


@tagged("post_install", "-at_install", "hpe_security")
@freeze_time(NOW)
class TestAuthorizationQuotaPages(
    HpeQuotaMixin, HpeTimeOffFormMixin, HpeLeaveHttpCommon
):
    URL = f"{PAGE}/authorization"
    LEFT = "Left this month: 5 hours."
    SENT = "Your authorization request was submitted."

    def setUp(self):
        super().setUp()
        self._hpe_login("hpe_emp_a")

    def test_message_after_sending(self):
        response = self._submit(self._posted(date(2027, 1, 13), 3))

        [leave] = self._leaves()
        path = f"{PAGE}/{leave.id}?hpe_notice=authorization_submitted"
        self.assertTrue(response.headers["Location"].endswith(path))
        self.assertEqual(
            self._notices(self._tree(path)),
            [("alert-success", f"{self.SENT} {self.LEFT}")],
        )

    def test_number_in_the_address_ignored(self):
        leave = self._book(date(2027, 1, 13), 3)
        query = "?hpe_notice=authorization_submitted&left=99&left_text=99&amount=99"
        for url, notice in (
            (f"{PAGE}/{leave.id}{query}", f"{self.SENT} {self.LEFT}"),
            # Any other page gives the sentence without a number.
            (f"{PAGE}{query}", self.SENT),
            (f"/my{query}", self.SENT),
        ):
            with self.subTest(url=url):
                tree = self._tree(url)
                self.assertEqual(self._notices(tree), [("alert-success", notice)])
                self.assertNotIn("99", tree.xpath("//main")[0].text_content())

    def test_other_notices_have_no_number(self):
        leave = self._book(date(2027, 1, 13), 3)
        tree = self._tree(f"{PAGE}/{leave.id}?hpe_notice=time_off_locked")
        [(_style, text)] = self._notices(tree)
        self.assertNotIn("Left", text)

    def test_same_number_everywhere(self):
        leave = self._book(date(2027, 1, 13), 3)
        [output] = self._tree(self.URL).xpath("//form//output")
        self.assertEqual(output.text_content().strip(), self.LEFT)
        page = " ".join(self._tree().text_content().split())
        # The balance goes down with the approval; the sentence counts what is asked for
        self.assertIn("HPE Hours 8 hours 3 hours pending approval", page)
        page = " ".join(self._tree(f"{PAGE}/{leave.id}").text_content().split())
        self.assertIn(f"Available balance {self.LEFT}", page)
        preview = self._hpe_post(
            f"{PAGE}/preview",
            {**self._posted(date(2027, 1, 14), 1), "form": "authorization"},
        ).json()
        self.assertEqual(preview["balance"], self.LEFT)

        response = self._submit(self._posted(date(2027, 1, 14), 3))
        self.assertEqual(response.status_code, 303)
        response = self._submit(self._posted(date(2027, 1, 15), 3))
        [alert] = html.fromstring(response.text).xpath(
            "//div[contains(@class, 'alert-danger')]"
        )
        self.assertEqual(
            alert.text_content().strip(),
            TOO_LONG.format(left="Left this month: 2 hours."),
        )

    def test_time_off_request_has_no_number(self):
        leave = self._hpe_make_leave(
            self.employee_a, self.type_free, date(2027, 1, 13), date(2027, 1, 13)
        )
        text = self._tree(f"{PAGE}/{leave.id}").text_content()
        self.assertNotIn("Available balance", text)
