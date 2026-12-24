"""Native Odoo entry points a portal employee could use around the time off pages.

Every call is a real request of a logged-in portal user (research.md, "Native routes
and methods"). `request.env.user` is a sudo record, so a native method that continues
from it skips the access rights: reading the source is not enough.
"""

import json
from datetime import timedelta

from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests import JsonRpcException, tagged
from odoo.tools import mute_logger

from .common import HpeLeaveHttpCommon

ACCESS_ERROR = "odoo.exceptions.AccessError"
PORTAL_LOGINS = ("hpe_emp_a", "hpe_customer")


@tagged("post_install", "-at_install", "hpe_security")
class TestNativeLeaveGuard(HpeLeaveHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Odoo reads the working hours of a period with a contract only.
        for employee in (cls.employee_a, cls.employee_b):
            employee.write(
                {
                    "date_version": cls._hpe_monday(-20),
                    "contract_date_start": cls._hpe_monday(-20),
                }
            )

    def _call(self, model, method, *args, **kwargs):
        """The answer of the public RPC route, or the name of its error."""
        try:
            with mute_logger("odoo.http"):
                return self.make_jsonrpc_request(
                    f"/web/dataset/call_kw/{model}/{method}",
                    {"model": model, "method": method, "args": args, "kwargs": kwargs},
                )
        except JsonRpcException as error:
            return str(error)

    def _period(self):
        return self._hpe_day(0).isoformat(), self._hpe_day(6).isoformat()

    def _open_link(self, action, record):
        """Open an e-mail link of Odoo with the token Odoo would put in it."""
        token = self.env["mail.thread"]._encode_link(action, {"res_id": str(record.id)})
        with mute_logger("odoo.http"):
            response = self.url_open(
                f"{action}?res_id={record.id}&token={token}", allow_redirects=False
            )
        self.assertIn(response.status_code, (302, 303), action)
        self.env.invalidate_all()

    def _four_leaves(self):
        """An open and an approved request, of employee A and of employee B."""
        return [
            self._hpe_make_leave(
                employee, self.type_paid, self._hpe_day(day), self._hpe_day(day), state
            )
            for employee in (self.employee_a, self.employee_b)
            for day, state in enumerate(("confirm", "validate"))
        ]

    def _new_allocations(self):
        return self.env["hr.leave.allocation"].create(
            [
                {
                    "name": "HPE open",
                    "holiday_status_id": self.type_noalloc.id,
                    "employee_id": employee.id,
                    "number_of_days": 3,
                    "state": "confirm",
                }
                for employee in (self.employee_a, self.employee_b)
            ]
        )

    def test_leave_action_links_change_nothing(self):
        leaves = self._four_leaves()
        for login in PORTAL_LOGINS:
            self._hpe_login(login)
            for action in ("/leave/approve", "/leave/validate", "/leave/refuse"):
                for leave in leaves:
                    self._open_link(action, leave)
                with self.subTest(login=login, action=action):
                    self.assertEqual(
                        [leave.state for leave in leaves],
                        ["confirm", "validate"] * 2,
                    )

    def test_allocation_action_links_change_nothing(self):
        allocations = self._new_allocations()
        for login in PORTAL_LOGINS:
            self._hpe_login(login)
            for action in ("/allocation/validate", "/allocation/refuse"):
                for allocation in allocations:
                    self._open_link(action, allocation)
                with self.subTest(login=login, action=action):
                    self.assertEqual(
                        allocations.mapped("state"), ["confirm", "confirm"]
                    )

    def test_internal_approver_keeps_native_links(self):
        """The same links work for HR, so the refusals above are real ones."""
        self._hpe_login("hpe_manager")
        self.user_manager.group_ids += self.env.ref(
            "hr_holidays.group_hr_holidays_manager"
        )
        open_leave, approved, *_others = self._four_leaves()
        self._open_link("/leave/approve", open_leave)
        self.assertEqual(open_leave.state, "validate")
        self._open_link("/leave/refuse", approved)
        self.assertEqual(approved.state, "refuse")
        first, second = self._new_allocations()
        self._open_link("/allocation/validate", first)
        self._open_link("/allocation/refuse", second)
        self.assertEqual((first.state, second.state), ("validate", "refuse"))

    def test_portal_user_as_time_off_approver_cannot_approve(self):
        # Odoo makes an approver an internal user, which it refuses for a portal user.
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            self.employee_b.leave_manager_id = self.user_a
        # As old or imported data could have it.
        self.env.cr.execute(
            "UPDATE hr_employee SET leave_manager_id = %s WHERE id = %s",
            (self.user_a.id, self.employee_b.id),
        )
        self.env.invalidate_all()
        self.assertEqual(self.employee_b.leave_manager_id, self.user_a)
        leave = self._four_leaves()[2]
        self.env.flush_all()
        self._hpe_login("hpe_emp_a")
        for action in ("/leave/approve", "/leave/validate", "/leave/refuse"):
            self._open_link(action, leave)
        for model in ("hr.leave", "hr.leave.report.calendar"):
            for method in ("action_approve", "action_refuse"):
                with self.subTest(model=model, method=method):
                    self.assertEqual(self._call(model, method, leave.ids), ACCESS_ERROR)
        self.env.invalidate_all()
        self.assertEqual(leave.state, "confirm")

    def test_company_days_give_no_data(self):
        """Names and dates of public holidays and mandatory days, of any company."""
        day = self._hpe_day(2)
        for company in (self.company_a, self.company_b):
            self.env["hr.leave.mandatory.day"].create(
                {
                    "name": "HPE Stocktaking",
                    "start_date": day,
                    "end_date": day,
                    "company_id": company.id,
                }
            )
            self.env["resource.calendar.leaves"].with_company(company).create(
                {
                    "name": "HPE Feast",
                    "date_from": f"{day} 06:00:00",
                    "date_to": f"{day} 15:00:00",
                    "company_id": company.id,
                    "calendar_id": False,
                }
            )
        period = self._period()
        calls = (
            ("get_mandatory_days_data", period, "HPE Stocktaking"),
            ("get_public_holidays_data", period, "HPE Feast"),
            ("get_special_days_data", period, "HPE Feast"),
            ("get_mandatory_days", ([], *period), day.isoformat()),
        )
        companies = (self.company_a | self.company_b).ids
        for login in PORTAL_LOGINS:
            self._hpe_login(login)
            for method, args, _expected in calls:
                for context in ({}, {"allowed_company_ids": companies}):
                    with self.subTest(login=login, method=method, context=context):
                        self.assertEqual(
                            self._call("hr.employee", method, *args, context=context),
                            ACCESS_ERROR,
                        )
        # Internal users keep the native calendar.
        self._hpe_login("hpe_plain")
        for method, args, expected in calls:
            with self.subTest(method=method):
                self.assertIn(expected, str(self._call("hr.employee", method, *args)))

    def test_native_rpc_methods_give_no_data(self):
        leave = self._four_leaves()[3]
        start, end = self._period()
        days = (f"{start} 00:00:00", f"{end} 00:00:00")
        contact = self.employee_b.work_contact_id.ids
        of_b = {"context": {"employee_id": self.employee_b.id}}
        hours = "get_working_hours_for_all_attendees"
        calls = (
            ("hr.employee", "get_time_off_dashboard_data", (), {}),
            ("hr.employee", "get_time_off_dashboard_data", (), of_b),
            ("hr.employee", "get_allocation_requests_amount", (), {}),
            ("hr.employee", "get_allocation_requests_amount", (), of_b),
            ("hr.leave.type", "get_allocation_data_request", (), {}),
            ("hr.leave.type", "has_accrual_allocation", (), {}),
            ("hr.leave", "get_unusual_days", days, {}),
            ("hr.leave", "get_unusual_days", days, of_b),
            ("hr.leave.report.calendar", "get_unusual_days", days, {}),
            ("hr.leave.report.calendar", "search_read", ([], ["name"]), {}),
            ("hr.leave.report", "search_read", ([], ["name"]), {}),
            ("hr.leave.employee.type.report", "search_read", ([],), {}),
            ("calendar.event", "get_unusual_days", days, {}),
            ("res.partner", hours, (contact, start, end), {}),
            ("res.partner", hours, ([], start, end), {"everybody": True}),
            ("hr.holidays.cancel.leave", "create", ({"leave_id": leave.id},), {}),
            ("hr.leave.generate.multi.wizard", "create", ({},), {}),
            ("hr.leave.allocation.generate.multi.wizard", "create", ({},), {}),
            ("hr.holidays.summary.employee", "create", ({},), {}),
        )
        for model, method, args, kwargs in calls:
            for login in PORTAL_LOGINS:
                self._hpe_login(login)
                answer = self._call(model, method, *args, **kwargs)
                if login == "hpe_customer" and isinstance(answer, dict):
                    # No employee, no schedule: every day is "not unusual".
                    answer = any(answer.values())
                with self.subTest(login=login, model=model, method=method, **kwargs):
                    self.assertIn(answer, (ACCESS_ERROR, False))
                    if login == "hpe_emp_a":
                        self.assertEqual(answer, ACCESS_ERROR)
        # The colleague's day off is really in the answer an internal user gets.
        self._hpe_login("hpe_plain")
        week = self._call("res.partner", hours, contact, start, end)
        self.assertNotIn([2], [slot["daysOfWeek"] for slot in week])

    def test_messages_events_and_files_of_a_colleague(self):
        self.type_paid.create_calendar_meeting = True
        _own_open, own, _foreign_open, foreign = self._four_leaves()
        for leave in (own, foreign):
            leave.message_post(body="HPE Comment", subtype_xmlid="mail.mt_comment")
            leave.message_post(body="HPE Internal", subtype_xmlid="mail.mt_note")
        self.assertTrue(foreign.meeting_id)
        file = self.env["ir.attachment"].create(
            {
                "name": "b.pdf",
                "raw": b"%PDF-1.4 secret",
                "res_model": "hr.leave",
                "res_id": foreign.id,
            }
        )
        form = json.dumps(
            {
                "form": {
                    "date_from": self._hpe_day(0).isoformat(),
                    "holiday_type": "both",
                    "emp": self.employee_b.ids,
                }
            }
        )
        report = "/report/html/hr_holidays.report_holidayssummary"
        for login, own_ids in (("hpe_emp_a", own.ids), ("hpe_customer", [])):
            self._hpe_login(login)
            with self.subTest(login=login):
                messages = self._call(
                    "mail.message",
                    "search_read",
                    [["model", "=", "hr.leave"]],
                    ["body", "res_id"],
                )
                self.assertLessEqual({row["res_id"] for row in messages}, set(own_ids))
                self.assertNotIn("HPE Internal", str(messages))
                events = self._call("calendar.event", "search_read", [], ["name"])
                self.assertNotIn("Employee B", str(events))
                for route in (f"/web/content/{file.id}", f"/web/image/{file.id}"):
                    response = self.url_open(route, allow_redirects=False)
                    self.assertNotIn(b"secret", response.content)
                with mute_logger("odoo.http"):
                    response = self.url_open(f"{report}/1?options={form}")
                self.assertEqual(response.status_code, 403)
                self.assertNotIn("Employee B", response.text)

    def test_return_date_of_a_colleague(self):
        """Contacts under one parent let portal users read each other (G-L1-029)."""
        today = fields.Date.today()
        self.type_free.time_type = "leave"
        self._hpe_make_leave(
            self.employee_b,
            self.type_free,
            today - timedelta(days=7),
            today + timedelta(days=7),
            state="validate",
        )
        users = self.user_a | self.user_b
        users.partner_id.parent_id = self.company_a.partner_id
        self.env.flush_all()
        self.env.invalidate_all()
        self.registry.clear_cache()
        self.assertTrue(self.user_b.with_company(self.company_a).leave_date_to)

        def answers():
            """What a user can learn about the absence of employee B."""
            formatted = {"formatted_display_name": True}
            for model, record in (
                ("res.users", self.user_b),
                ("res.partner", self.user_b.partner_id),
            ):
                yield self._call(model, "read", record.ids, ["leave_date_to"])
                yield self._call(
                    model, "search_count", [["leave_date_to", "!=", False]]
                )
                [row] = self._call(model, "read", record.ids, ["im_status"])
                yield row["im_status"]
                [row] = self._call(
                    model, "read", record.ids, ["display_name"], context=formatted
                )
                self.assertIn("hpe_emp_b", row["display_name"])
                yield "Back on" in row["display_name"]

        self._hpe_login("hpe_emp_a")
        found = list(answers())
        self.assertEqual(found[0::4], [ACCESS_ERROR] * 2)
        self.assertNotIn(1, found[1::4])
        self.assertEqual(found[2::4], ["offline"] * 2)
        self.assertEqual(found[3::4], [False] * 2)
        # The own record and internal users keep the native fields.
        [row] = self._call("res.users", "read", self.user_a.ids, ["leave_date_to"])
        self.assertIs(row["leave_date_to"], False)
        self._hpe_login("hpe_plain")
        found = list(answers())
        self.assertEqual(found[2::4], ["leave_offline"] * 2)
        self.assertTrue(found[0][0]["leave_date_to"])
        self.assertTrue(found[3])
