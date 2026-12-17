from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install", "hpe_security")
class TestGroups(TransactionCase):
    def _group(self, xml_id):
        return self.env.ref(xml_id)

    def test_implied_groups(self):
        officer = self._group("hr_portal_eg.group_hpe_officer")
        manager = self._group("hr_portal_eg.group_hpe_manager")

        self.assertEqual(
            officer.implied_ids,
            self._group("base.group_user") + self._group("hr.group_hr_user"),
        )
        self.assertEqual(
            manager.implied_ids,
            officer + self._group("hr.group_hr_manager"),
        )

    def test_employee_group_implies_nothing(self):
        employee = self._group("hr_portal_eg.group_hpe_employee")

        self.assertFalse(employee.implied_ids)
        self.assertEqual(employee.all_implied_ids, employee)

    def test_no_access_rows_for_portal_or_employee_group(self):
        forbidden = self._group("base.group_portal") + self._group(
            "hr_portal_eg.group_hpe_employee"
        )
        data = self.env["ir.model.data"].search(
            [
                ("module", "=like", "hr_portal_eg%"),
                ("model", "in", ["ir.model.access", "ir.rule"]),
            ]
        )
        for row in data:
            record = self.env[row.model].browse(row.res_id)
            with self.subTest(xml_id=row.complete_name):
                if row.model == "ir.rule":
                    self.assertFalse(record.groups & forbidden)
                else:
                    # An access row without a group applies to everyone.
                    self.assertTrue(record.group_id)
                    self.assertNotIn(record.group_id, forbidden)

    def test_flag_default_false_and_hr_only(self):
        employee = self.env["hr.employee"].create({"name": "HPE Flag Test"})
        hr_user = new_test_user(self.env, "hpe_flag_hr", "hr.group_hr_user")
        plain_user = new_test_user(self.env, "hpe_flag_plain", "base.group_user")
        Employee = self.env["hr.employee"]

        self.assertFalse(employee.hpe_portal_enabled)
        self.assertFalse(Employee._fields["hpe_portal_enabled"].copy)
        self.assertIn(
            "hpe_portal_enabled",
            Employee.with_user(hr_user).fields_get(["hpe_portal_enabled"]),
        )
        self.assertNotIn(
            "hpe_portal_enabled",
            Employee.with_user(plain_user).fields_get(["hpe_portal_enabled"]),
        )
