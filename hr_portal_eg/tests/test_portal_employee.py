from datetime import date
from unittest.mock import patch

from freezegun import freeze_time

from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install", "hpe_security")
class TestPortalEmployee(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_a = cls.env.company
        cls.company_b = cls.env["res.company"].create({"name": "HPE Other Company"})
        cls.user_a = cls._portal_user("hpe_res_a")
        cls.user_b = cls._portal_user("hpe_res_b")
        cls.employee_a = cls._employee("HPE Resolve A", cls.user_a)
        cls.employee_b = cls._employee("HPE Resolve B", cls.user_b)

    @classmethod
    def _portal_user(cls, login, with_group=True):
        groups = "base.group_portal"
        if with_group:
            groups += ",hr_portal_eg.group_hpe_employee"
        return new_test_user(cls.env, login=login, groups=groups)

    @classmethod
    def _employee(cls, name, user, **values):
        return cls.env["hr.employee"].create(
            {
                "name": name,
                "user_id": user.id,
                "company_id": cls.company_a.id,
                "hpe_portal_enabled": True,
                **values,
            }
        )

    def _resolve(self, user):
        # Start with an empty cache, like a real request: values cached by the
        # test setup would otherwise be readable without any access check.
        self.env.invalidate_all()
        return self.env(user=user)["hr.employee"]._hpe_get_portal_employee()

    def test_resolves_own_employee(self):
        self.assertEqual(self._resolve(self.user_a).id, self.employee_a.id)
        self.assertEqual(self._resolve(self.user_b).id, self.employee_b.id)

    def test_result_not_sudo(self):
        employee = self._resolve(self.user_a)

        self.assertTrue(employee)
        self.assertFalse(employee.env.su)
        self.assertEqual(employee.env.user, self.user_a)

    def test_customer_gets_empty(self):
        customer = self._portal_user("hpe_res_customer", with_group=False)

        self.assertFalse(self._resolve(customer))

    def test_without_group_empty(self):
        user = self._portal_user("hpe_res_nogroup", with_group=False)
        self._employee("HPE No Group", user)

        self.assertFalse(self._resolve(user))

    def test_flag_off_empty(self):
        self.employee_a.hpe_portal_enabled = False

        self.assertFalse(self._resolve(self.user_a))

    def test_archived_employee_empty(self):
        self.employee_a.active = False

        self.assertFalse(self._resolve(self.user_a))

    def test_other_company_empty(self):
        self.user_a.company_ids += self.company_b
        self.employee_a.company_id = self.company_b

        self.assertFalse(self._resolve(self.user_a))
        # The same employee is found once that company is the active one.
        Employee = self.env(
            user=self.user_a, context={"allowed_company_ids": self.company_b.ids}
        )["hr.employee"]
        self.assertEqual(Employee._hpe_get_portal_employee().id, self.employee_a.id)

    def test_public_user_empty(self):
        self.assertFalse(self._resolve(self.env.ref("base.public_user")))

    def test_never_raises(self):
        plain = new_test_user(self.env, "hpe_res_plain", "base.group_user")
        Employee = self.env["hr.employee"]

        self.assertFalse(self._resolve(plain))
        self.assertFalse(Employee._hpe_get_portal_employee())
        # The recordset the method is called on does not change the answer.
        both = (self.employee_a + self.employee_b).with_user(self.user_a)
        self.assertEqual(both._hpe_get_portal_employee().id, self.employee_a.id)

    @freeze_time("2026-03-10 23:30:00")
    def test_today_uses_employee_tz(self):
        calendar = self.env["resource.calendar"].create(
            {"name": "HPE Kiritimati", "tz": "Pacific/Kiritimati"}
        )
        # The working calendar's timezone wins; portal users cannot read it.
        self.employee_a.resource_calendar_id = calendar
        self.assertEqual(self._resolve(self.user_a)._hpe_today(), date(2026, 3, 11))

        # Without a calendar, the employee's own timezone is used.
        self.employee_b.resource_calendar_id = False
        self.employee_b.tz = "Pacific/Kiritimati"
        self.assertEqual(self._resolve(self.user_b)._hpe_today(), date(2026, 3, 11))

    @freeze_time("2026-03-10 23:30:00")
    def test_today_empty_tz(self):
        # Written on the partner: writing on the user would sync to the employee.
        self.user_a.partner_id.tz = False
        employee = self._resolve(self.user_a)

        with patch.object(type(employee), "_get_tz", return_value=False):
            self.assertEqual(employee._hpe_today(), date(2026, 3, 10))

    def _is_employee(self, user):
        self.env.invalidate_all()
        return self.env(user=user)["hr.employee"]._hpe_user_is_employee()

    def test_user_is_employee(self):
        no_flag = self._portal_user("hpe_res_noflag")
        self._employee("HPE No Flag", no_flag, hpe_portal_enabled=False)
        no_group = self._portal_user("hpe_res_nogroup2", with_group=False)
        self._employee("HPE No Group 2", no_group)

        for user in (self.user_a, no_flag, no_group):
            with self.subTest(user=user.login):
                self.assertIs(self._is_employee(user), True)

    def test_user_is_not_employee(self):
        customer = self._portal_user("hpe_res_customer2", with_group=False)
        self.employee_a.active = False
        public = self.env.ref("base.public_user")
        # Even an employee record on the public user makes no visitor an employee.
        self._employee("HPE Public", public)

        for user in (customer, public, self.user_a):
            with self.subTest(user=user.login):
                self.assertIs(self._is_employee(user), False)
        Employee = self.env(user=public)["hr.employee"]
        # The first call fills the cache of the user: only our own query counts.
        Employee._hpe_user_is_employee()
        with self.assertQueryCount(0):
            Employee._hpe_user_is_employee()

    def test_user_is_employee_of_another_company(self):
        self.employee_a.company_id = self.company_b

        self.assertFalse(self._resolve(self.user_a))
        self.assertIs(self._is_employee(self.user_a), True)

    def test_header_values_plain(self):
        department = self.env["hr.department"].create({"name": "HPE Sales"})
        self.employee_a.write(
            {"job_title": "HPE Seller", "department_id": department.id}
        )

        values = self._resolve(self.user_a)._hpe_portal_header_values()

        self.assertEqual(
            values,
            {
                "name": "HPE Resolve A",
                "job_title": "HPE Seller",
                "department": "HPE Sales",
                "company": self.company_a.name,
            },
        )
        empty = self._resolve(self.user_b)._hpe_portal_header_values()
        self.assertEqual(empty["job_title"], "")
        self.assertEqual(empty["department"], "")

    def test_hooks_return_empty_lists(self):
        employee = self._resolve(self.user_a)

        # Spec 003 adds three tiles and spec 004 a tile and a card when installed;
        # the base hooks of spec 001 still return empty lists.
        from ..models.hr_employee import HrEmployee as HpeBaseEmployee

        self.assertEqual(HpeBaseEmployee._hpe_service_tiles(employee), [])
        self.assertEqual(HpeBaseEmployee._hpe_dashboard_cards(employee), [])
