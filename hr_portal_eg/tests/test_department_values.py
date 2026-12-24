from datetime import timedelta
from unittest.mock import patch

from odoo.tests import tagged

from .common_profile import HpeProfileCommon


@tagged("post_install", "-at_install")
class TestDepartmentValues(HpeProfileCommon):
    def test_keys(self):
        values = self.employee_a._hpe_department_values()
        self.assertEqual(
            set(values),
            {"department", "manager", "members", "total", "truncated"},
        )

    def test_members_of_own_department(self):
        values = self.employee_a._hpe_department_values()
        names = [member["name"] for member in values["members"]]
        self.assertEqual(names, ["HPE Colleague Col", "HPE Employee A"])
        self.assertEqual(names, sorted(names))
        by_name = {member["name"]: member for member in values["members"]}
        self.assertEqual(by_name["HPE Employee A"]["job_title"], "HPE Sales Rep")
        self.assertEqual(by_name["HPE Colleague Col"]["job_title"], "Account Manager")
        self.assertIs(by_name["HPE Employee A"]["is_me"], True)
        self.assertIs(by_name["HPE Colleague Col"]["is_me"], False)

    def test_total_and_not_truncated(self):
        values = self.employee_a._hpe_department_values()
        self.assertEqual(values["department"], "HPE Sales")
        self.assertEqual(values["total"], 2)
        self.assertEqual(len(values["members"]), 2)
        self.assertIs(values["truncated"], False)

    def test_other_department_not_listed(self):
        values = self.employee_a._hpe_department_values()
        text = repr(values)
        self.assertNotIn(self.HPE_MARKERS["employee_b_name"], text)
        self.assertNotIn(self.HPE_MARKERS["employee_d_name"], text)

    def test_other_company_not_listed(self):
        dept_b = self.env["hr.department"].create(
            {"name": "HPE Sales", "company_id": self.company_b.id}
        )
        self.env["hr.employee"].create(
            {
                "name": "HPE Company B Colleague",
                "company_id": self.company_b.id,
                "department_id": dept_b.id,
            }
        )
        values = self.employee_a._hpe_department_values()
        self.assertNotIn("HPE Company B Colleague", repr(values))
        self.assertEqual(values["total"], 2)

    def test_other_company_in_shared_department_not_listed(self):
        shared = self.env["hr.department"].create(
            {"name": "HPE Shared Dept", "company_id": False}
        )
        self.current_version.sudo().write({"department_id": shared.id})
        self.env["hr.employee"].create(
            {
                "name": "HPE Company B Shared",
                "company_id": self.company_b.id,
                "department_id": shared.id,
            }
        )
        values = self.employee_a._hpe_department_values()
        names = [member["name"] for member in values["members"]]
        self.assertEqual(names, ["HPE Employee A"])
        self.assertEqual(values["total"], 1)

    def test_archived_colleague_not_listed(self):
        archived = self.env["hr.employee"].create(
            {
                "name": "HPE Archived Colleague",
                "company_id": self.company_a.id,
                "department_id": self.dept_sales.id,
            }
        )
        archived.sudo().write({"active": False})
        values = self.employee_a._hpe_department_values()
        self.assertNotIn("HPE Archived Colleague", repr(values))
        self.assertEqual(values["total"], 2)

    def test_manager_name(self):
        values = self.employee_a._hpe_department_values()
        self.assertEqual(values["manager"], "HPE Manager Mia")
        self.dept_sales.sudo().write({"manager_id": False})
        values = self.employee_a._hpe_department_values()
        self.assertEqual(values["manager"], "")

    def test_no_department(self):
        employee = self.env["hr.employee"].create(
            {"name": "HPE No Department", "company_id": self.company_a.id}
        )
        self.assertEqual(
            employee._hpe_department_values(),
            {
                "department": "",
                "manager": "",
                "members": [],
                "total": 0,
                "truncated": False,
            },
        )

    def test_truncation(self):
        self.env["hr.employee"].create(
            {
                "name": "HPE Zeta Colleague",
                "company_id": self.company_a.id,
                "department_id": self.dept_sales.id,
            }
        )
        with patch(
            "odoo.addons.hr_portal_eg.tools.profile.HPE_DEPARTMENT_MEMBERS_LIMIT",
            2,
        ):
            values = self.employee_a._hpe_department_values()
        self.assertEqual(len(values["members"]), 2)
        self.assertEqual(values["total"], 3)
        self.assertIs(values["truncated"], True)

    def test_member_keys_only(self):
        values = self.employee_a._hpe_department_values()
        self.assertTrue(values["members"])
        for member in values["members"]:
            self.assertEqual(set(member), {"name", "job_title", "is_me"})
            self.assertIsInstance(member["name"], str)
            self.assertIsInstance(member["job_title"], str)
            self.assertIsInstance(member["is_me"], bool)

    def test_colleague_private_data_absent(self):
        values = self.employee_a._hpe_department_values()
        text = repr(values)
        for key in (
            "colleague_email",
            "colleague_work_phone",
            "colleague_private_phone",
        ):
            self.assertNotIn(self.HPE_MARKERS[key], text, key)

    def test_job_title_is_current_version_of_member(self):
        self.colleague.create_version(
            {
                "date_version": self.today - timedelta(days=365),
                "job_title": "MARK-OLDCOL-36",
                "contract_date_start": False,
                "contract_date_end": False,
            }
        )
        values = self.employee_a._hpe_department_values()
        self.assertNotIn("MARK-OLDCOL-36", repr(values))
        by_name = {member["name"]: member for member in values["members"]}
        self.assertEqual(by_name["HPE Colleague Col"]["job_title"], "Account Manager")

    def test_department_note_absent(self):
        values = self.employee_a._hpe_department_values()
        self.assertNotIn(self.HPE_MARKERS["department_note"], repr(values))
