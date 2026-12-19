from unittest import skip

from odoo.tests import tagged
from odoo.tests.common import JsonRpcException
from odoo.tools import mute_logger

from .common_access import HpeAccessHttpCommon

PORTAL_DENIED_MODELS = (
    "hr.employee",
    "hr.version",
    "hr.department",
    "hr.job",
    "hr.work.location",
    "hr.employee.public",
    "res.groups",
    "ir.model.access",
    "ir.rule",
)


@tagged("post_install", "-at_install", "hpe_security")
class TestAccessMatrix(HpeAccessHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_access_setup()

    def _rpc(self, model, method, args, kwargs=None):
        return self.make_jsonrpc_request(
            f"/web/dataset/call_kw/{model}/{method}",
            {
                "model": model,
                "method": method,
                "args": args,
                "kwargs": kwargs or {},
            },
        )

    def test_admin_in_manager_group(self):
        group = self.env.ref("hr_portal_eg.group_hpe_manager")
        self.assertIn(group, self.env.ref("base.user_admin").group_ids)
        self.assertIn(group, self.env.ref("base.user_root").group_ids)

    @skip("T016: hr.portal.access.wizard ACL row is created in phase 3")
    def test_module_acl_rows(self):
        forbidden = self.env.ref("base.group_portal") + self.env.ref(
            "hr_portal_eg.group_hpe_employee"
        )
        data = self.env["ir.model.data"].search(
            [
                ("module", "=", "hr_portal_eg"),
                ("model", "=", "ir.model.access"),
            ]
        )
        self.assertEqual(
            {row.name for row in data},
            {"access_hr_portal_access_wizard_officer"},
        )
        for row in data:
            access = self.env["ir.model.access"].browse(row.res_id)
            with self.subTest(xml_id=row.complete_name):
                self.assertNotIn(access.group_id, forbidden)

    @skip("T016: hr.portal.access.wizard rules are created in phase 3")
    def test_module_rules(self):
        forbidden = self.env.ref("base.group_portal") + self.env.ref(
            "hr_portal_eg.group_hpe_employee"
        )
        data = self.env["ir.model.data"].search(
            [("module", "=", "hr_portal_eg"), ("model", "=", "ir.rule")]
        )
        self.assertEqual(
            {row.name for row in data},
            {
                "rule_hr_portal_access_wizard_company",
                "rule_hr_portal_access_wizard_own",
            },
        )
        for row in data:
            rule = self.env["ir.rule"].browse(row.res_id)
            with self.subTest(xml_id=row.complete_name):
                self.assertFalse(rule.groups & forbidden)

    def test_portal_rpc_denied(self):
        for model in PORTAL_DENIED_MODELS:
            with self.subTest(model=model):
                self.assertCallKwDenied("hpe_emp_a", model, "search_read", [[]])

    @skip("T016: hr.portal.access.wizard is created in phase 3")
    def test_wizard_rpc_denied(self):
        self.assertCallKwDenied(
            "hpe_emp_a", "hr.portal.access.wizard", "search_read", [[]]
        )
        self.assertCallKwDenied(
            "hpe_customer", "hr.portal.access.wizard", "search_read", [[]]
        )

    def test_users_read_own_only(self):
        self._hpe_login("hpe_emp_a")

        users = self._rpc("res.users", "search_read", [[], ["id"]])
        self.assertEqual([row["id"] for row in users], [self.user_a.id])

        with mute_logger("odoo.http"), self.assertRaises(JsonRpcException) as caught:
            self._rpc(
                "res.users",
                "read",
                [[self.employee_b.user_id.id], ["id"]],
            )
        self.assertEqual(str(caught.exception), "odoo.exceptions.AccessError")

    def test_company_own_only(self):
        self._hpe_login("hpe_emp_a")

        companies = self._rpc("res.company", "search_read", [[], ["id"]])

        self.assertEqual([row["id"] for row in companies], [self.company_a.id])

    def test_customer_and_anonymous(self):
        for model in PORTAL_DENIED_MODELS:
            with self.subTest(login="hpe_customer", model=model):
                self.assertCallKwDenied("hpe_customer", model, "search_read", [[]])

        self.authenticate(None, None)
        with (
            mute_logger("odoo.http"),
            self.assertRaises(JsonRpcException),
        ):
            self._rpc("hr.employee", "search_read", [[]])
