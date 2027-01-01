from datetime import date

from odoo.exceptions import AccessError
from odoo.tests import tagged
from odoo.tests.common import JsonRpcException
from odoo.tools import mute_logger

from odoo.addons.hr.models.res_users import HR_WRITABLE_FIELDS
from odoo.addons.hr_portal_eg.models.res_users import (
    HPE_PORTAL_PROTECTED_USER_FIELDS,
)

from .common_access import HpeAccessHttpCommon

PROTECTED_MESSAGE = (
    "You are not allowed to change these details yourself. Please contact HR."
)

WEEKDAY_LOCATION_FIELDS = (
    "monday_location_id",
    "tuesday_location_id",
    "wednesday_location_id",
    "thursday_location_id",
    "friday_location_id",
    "saturday_location_id",
    "sunday_location_id",
)

SAMPLE = {
    "additional_note": "HPE note",
    "barcode": "HPE123",
    "category_ids": [],
    "display_name": "HPE Display",
    "email": "hpe.changed@example.com",
    "emergency_contact": "HPE Contact",
    "emergency_phone": "+201000000000",
    "employee_bank_account_ids": [],
    "image_1920": False,
    "job_title": "HPE Job",
    "km_home_work": 12,
    "mobile_phone": "+201111111111",
    "name": "HPE Changed Name",
    "phone": "+201222222222",
    "pin": "1234",
    "private_city": "Cairo",
    "private_country_id": False,
    "private_email": "hpe.private@example.com",
    "private_phone": "+201333333333",
    "private_state_id": False,
    "private_street": "Street 1",
    "private_street2": "Apt 2",
    "private_zip": "12345",
    "tz": "Africa/Cairo",
    "visa_expire": date(2030, 1, 31),
    "work_email": "hpe.work@example.com",
    "work_location_id": False,
    "work_phone": "+201444444444",
    "monday_location_id": False,
    "tuesday_location_id": False,
    "wednesday_location_id": False,
    "thursday_location_id": False,
    "friday_location_id": False,
    "saturday_location_id": False,
    "sunday_location_id": False,
}


@tagged("post_install", "-at_install", "hpe_security")
class TestResUsersProtection(HpeAccessHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_access_setup()

    def _snapshot(self):
        employee = self.employee_a.read(
            [
                "name",
                "job_title",
                "work_email",
                "work_phone",
                "mobile_phone",
                "barcode",
                "pin",
                "private_street",
                "private_street2",
                "private_city",
                "private_state_id",
                "private_zip",
                "private_country_id",
                "private_phone",
                "private_email",
                "km_home_work",
                "visa_expire",
                "additional_note",
                "emergency_contact",
                "emergency_phone",
                "work_location_id",
                "tz",
            ]
        )[0]
        partner = self.user_a.partner_id.read(
            ["name", "email", "phone", "image_1920", "tz"]
        )[0]
        user = self.user_a.read(["login", "lang", "active", "company_id"])[0]
        return employee, partner, user

    def test_each_protected_field_refused(self):
        self.assertEqual(len(SAMPLE), 35)
        self.assertTrue(set(WEEKDAY_LOCATION_FIELDS) <= set(SAMPLE))
        for name, value in SAMPLE.items():
            with self.subTest(field=name):
                before = self._snapshot()
                with self.assertRaises(AccessError):
                    self.user_a.with_user(self.user_a).write({name: value})
                self.assertEqual(self._snapshot(), before)

    def test_message_is_fixed(self):
        with self.assertRaises(AccessError) as caught:
            self.user_a.with_user(self.user_a).write({"work_phone": "+201000000001"})

        self.assertEqual(str(caught.exception), PROTECTED_MESSAGE)

    def test_rpc_work_location_refused(self):
        address = self.env["res.partner"].create(
            {"name": "HPE Home Address", "company_id": self.company_a.id}
        )
        home = self.env["hr.work.location"].create(
            {
                "name": "HPE Home",
                "location_type": "home",
                "address_id": address.id,
            }
        )
        before = self.employee_a.work_location_id
        self._hpe_login("hpe_emp_a")

        with mute_logger("odoo.http"), self.assertRaises(JsonRpcException) as caught:
            self.make_jsonrpc_request(
                "/web/dataset/call_kw/res.users/write",
                {
                    "model": "res.users",
                    "method": "write",
                    "args": [[self.user_a.id], {"work_location_id": home.id}],
                    "kwargs": {},
                },
            )

        self.assertEqual(str(caught.exception), "odoo.exceptions.AccessError")
        self.employee_a.invalidate_recordset()
        self.assertEqual(self.employee_a.work_location_id, before)

    def test_rpc_weekday_locations_refused(self):
        address = self.env["res.partner"].create(
            {"name": "HPE Weekday Address", "company_id": self.company_a.id}
        )
        home = self.env["hr.work.location"].create(
            {
                "name": "HPE Weekday Home",
                "location_type": "home",
                "address_id": address.id,
            }
        )
        self._hpe_login("hpe_emp_a")

        for field in WEEKDAY_LOCATION_FIELDS:
            with self.subTest(field=field):
                before = self.employee_a[field].id
                with (
                    mute_logger("odoo.http"),
                    self.assertRaises(JsonRpcException) as caught,
                ):
                    self.make_jsonrpc_request(
                        "/web/dataset/call_kw/res.users/write",
                        {
                            "model": "res.users",
                            "method": "write",
                            "args": [[self.user_a.id], {field: home.id}],
                            "kwargs": {},
                        },
                    )
                self.assertEqual(str(caught.exception), "odoo.exceptions.AccessError")
                self.employee_a.invalidate_recordset()
                self.assertEqual(self.employee_a[field].id, before)

    def test_mixed_request_refused(self):
        before = self._snapshot()

        with self.assertRaises(AccessError):
            self.user_a.with_user(self.user_a).write(
                {"work_phone": "+201000000002", "lang": "fr_FR"}
            )

        self.assertEqual(self._snapshot(), before)

    def test_customer_refused(self):
        with self.assertRaises(AccessError):
            self.user_customer.with_user(self.user_customer).write(
                {"phone": "+201000000003"}
            )


@tagged("post_install", "-at_install", "hpe_security")
class TestResUsersProtectionSafety(HpeAccessHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_access_setup()

    def test_lang_still_allowed(self):
        lang = self.env["res.lang"].search([("active", "=", True)], limit=1).code
        self.assertTrue(lang)
        self._hpe_login("hpe_emp_a")

        result = self.make_jsonrpc_request(
            "/web/dataset/call_kw/res.users/write",
            {
                "model": "res.users",
                "method": "write",
                "args": [[self.user_a.id], {"lang": lang}],
                "kwargs": {},
            },
        )

        self.assertTrue(result)
        self.user_a.invalidate_recordset()
        self.assertEqual(self.user_a.lang, lang)

    def test_internal_user_still_writes_private(self):
        employee = self.env["hr.employee"].create(
            {
                "name": "HPE Internal Plain",
                "user_id": self.user_internal_plain.id,
                "company_id": self.user_internal_plain.company_id.id,
                "hpe_portal_enabled": False,
            }
        )

        self.user_internal_plain.with_user(self.user_internal_plain).write(
            {"private_city": "Cairo"}
        )

        employee.invalidate_recordset()
        self.assertEqual(employee.private_city, "Cairo")

    def test_sudo_write_allowed(self):
        self.user_a.sudo().write({"phone": "+201555555555"})

        self.user_a.partner_id.invalidate_recordset()
        self.assertEqual(self.user_a.partner_id.phone, "+201555555555")

    def test_protected_fields_cover_hr_self_writeable(self):
        self.assertGreaterEqual(
            HPE_PORTAL_PROTECTED_USER_FIELDS,
            set(HR_WRITABLE_FIELDS),
            "extend HPE_PORTAL_PROTECTED_USER_FIELDS",
        )
        self.assertGreaterEqual(
            HPE_PORTAL_PROTECTED_USER_FIELDS,
            set(self.env["res.users"]._get_employee_fields_to_sync()),
            "extend HPE_PORTAL_PROTECTED_USER_FIELDS",
        )

    def test_protected_field_count(self):
        self.assertEqual(len(HPE_PORTAL_PROTECTED_USER_FIELDS), 35)
