from odoo import Command
from odoo.exceptions import AccessError
from odoo.service.model import get_public_method
from odoo.tests import tagged

from .common import PORTAL_EMPLOYEE_GROUPS
from .common_access import HpeAccessCommon

EMPTY_HEADER = {"is_employee": False, "has_menu": False, "name": "", "initials": ""}


class HpeHeaderMixin:
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_access_setup()
        cls.company_a.name = "Nile Heights Developments"
        cls.company_b.name = "Red Sea Trading"
        cls.user_no_access = cls._hpe_new_user("hpe_no_access", "base.group_portal")
        cls.employee_no_access = cls._hpe_new_employee(
            "HPE No Access", cls.user_no_access
        )
        cls.employee_no_access.hpe_portal_enabled = False


@tagged("post_install", "-at_install", "hpe_security")
class TestHeaderValues(HpeHeaderMixin, HpeAccessCommon):
    def _values(self, user, **context):
        # An empty cache, like a real request: nothing is readable by accident.
        self.env.invalidate_all()
        employees = self.env(user=user, context=context)["hr.employee"]
        return employees._hpe_account_header_values()

    def test_keys_and_plain_values(self):
        for user in (self.user_a, self.user_no_access, self.user_customer):
            with self.subTest(user=user.login):
                values = self._values(user)

                self.assertEqual(
                    {key: type(value) for key, value in values.items()},
                    {
                        "is_employee": bool,
                        "has_menu": bool,
                        "name": str,
                        "initials": str,
                    },
                )

    def test_employee_with_access(self):
        self.assertEqual(
            self._values(self.user_a),
            {
                "is_employee": True,
                "has_menu": True,
                "name": "HPE Employee A",
                "initials": "NH",
            },
        )

    def test_employee_without_access(self):
        self.assertEqual(
            self._values(self.user_no_access),
            {"is_employee": True, "has_menu": False, "name": "", "initials": "NH"},
        )

    def test_internal_employee(self):
        with_flag = self._hpe_new_user(
            "hpe_int_flag", "base.group_user,hr_portal_eg.group_hpe_employee"
        )
        self._hpe_new_employee("HPE Internal Flag", with_flag)
        employee = self._hpe_new_employee("HPE Internal", self.user_internal_plain)
        employee.hpe_portal_enabled = False

        for user in (with_flag, self.user_internal_plain):
            with self.subTest(user=user.login):
                self.assertEqual(
                    self._values(user),
                    {
                        "is_employee": True,
                        "has_menu": False,
                        "name": "",
                        "initials": "NH",
                    },
                )

    def test_customer_and_public_user_empty(self):
        self.employee_b.active = False
        group_only = self._hpe_new_user("hpe_group_only", PORTAL_EMPLOYEE_GROUPS)

        for user in (
            self.user_customer,
            self.env.ref("base.public_user"),
            self.user_b,
            group_only,
        ):
            with self.subTest(user=user.login):
                self.assertEqual(self._values(user), EMPTY_HEADER)

    def test_name_is_own_name_only(self):
        self.assertEqual(self._values(self.user_a)["name"], "HPE Employee A")
        self.assertEqual(self._values(self.user_b)["name"], "HPE Employee B")
        # The recordset the method is called on does not change the answer.
        foreign = self.employee_b.with_user(self.user_a)
        self.assertEqual(foreign._hpe_account_header_values()["name"], "HPE Employee A")

    def test_company_of_the_session(self):
        self.user_a.company_ids = [Command.link(self.company_b.id)]

        own = self._values(self.user_a, allowed_company_ids=self.company_a.ids)
        other = self._values(self.user_a, allowed_company_ids=self.company_b.ids)

        self.assertEqual((own["initials"], own["has_menu"]), ("NH", True))
        self.assertEqual(
            other,
            {"is_employee": True, "has_menu": False, "name": "", "initials": "RS"},
        )

    def test_not_callable_by_rpc(self):
        for name in ("_hpe_account_header_values", "_hpe_user_is_employee"):
            with self.subTest(method=name), self.assertRaises(AccessError):
                get_public_method(self.env["hr.employee"], name)

    def test_query_count(self):
        cases = (
            (self.user_a, 2),
            (self.user_no_access, 2),
            (self.user_customer, 2),
            (self.env.ref("base.public_user"), 0),
        )
        for user, limit in cases:
            with self.subTest(user=user.login):
                self._values(user)
                env = self.env(user=user)
                env.invalidate_all()
                # What every page has read before the header.
                self.assertTrue(env.user.name and env.company.name)
                with self.assertQueryCount(limit):
                    env["hr.employee"]._hpe_account_header_values()
