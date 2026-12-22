import json

from odoo.tests import tagged
from odoo.tests.common import JsonRpcException
from odoo.tools import mute_logger

from .common_profile import HpeProfileHttpCommon


@tagged("post_install", "-at_install", "hpe_security")
class TestRpcSelfRead(HpeProfileHttpCommon):
    FIELDS = (
        "pin",
        "barcode",
        "additional_note",
        "private_street",
        "private_street2",
        "private_city",
        "private_zip",
        "private_state_id",
        "private_country_id",
        "private_phone",
        "private_email",
        "emergency_contact",
        "emergency_phone",
        "km_home_work",
        "visa_expire",
        "bank_account_ids",
        "employee_bank_account_ids",
        "category_ids",
        "work_email",
        "job_title",
        "work_location_id",
    )

    def _call_own_user(self, method, args, login="hpe_emp_a"):
        self._hpe_login(login)
        with mute_logger("odoo.http"):
            return self.make_jsonrpc_request(
                f"/web/dataset/call_kw/res.users/{method}",
                {
                    "model": "res.users",
                    "method": method,
                    "args": args,
                    "kwargs": {},
                },
            )

    def _read_own_user(self, fields):
        return self._call_own_user("read", [[self.user_a.id], list(fields)])

    def _assert_own_user_access_error(self, method, args, login="hpe_emp_a"):
        self._hpe_login(login)
        with mute_logger("odoo.http"), self.assertRaises(JsonRpcException) as caught:
            self.make_jsonrpc_request(
                f"/web/dataset/call_kw/res.users/{method}",
                {
                    "model": "res.users",
                    "method": method,
                    "args": args,
                    "kwargs": {},
                },
            )
        self.assertEqual(str(caught.exception), "odoo.exceptions.AccessError")

    def test_sensitive_fields_not_returned(self):
        markers = {
            "pin": self.HPE_MARKERS["pin"],
            "barcode": self.HPE_MARKERS["barcode"],
            "additional_note": self.HPE_MARKERS["additional_note"],
            "private_street": self.HPE_MARKERS["private_street"],
            "private_street2": self.HPE_MARKERS["private_street2"],
            "private_city": self.HPE_MARKERS["private_city"],
            "private_zip": self.HPE_MARKERS["private_zip"],
            "private_phone": self.HPE_MARKERS["private_phone"],
            "private_email": self.HPE_MARKERS["private_email"],
            "emergency_contact": self.HPE_MARKERS["emergency_contact"],
            "emergency_phone": self.HPE_MARKERS["emergency_phone"],
            "km_home_work": "8731",
            "visa_expire": self.HPE_DATE_MARKERS["visa_expire"].isoformat(),
        }
        users = self.env["res.users"]
        self._hpe_login("hpe_emp_a")
        for field in self.FIELDS:
            with self.subTest(field=field):
                with mute_logger("odoo.http"):
                    try:
                        result = self.make_jsonrpc_request(
                            "/web/dataset/call_kw/res.users/read",
                            {
                                "model": "res.users",
                                "method": "read",
                                "args": [[self.user_a.id], [field]],
                                "kwargs": {},
                            },
                        )
                    except JsonRpcException as exc:
                        self.assertEqual(str(exc), "odoo.exceptions.AccessError")
                        continue
                model_field = users._fields.get(field)
                self.assertFalse(
                    model_field and model_field.groups,
                    f"{field} is limited to a group and must be refused",
                )
                self.assertIsInstance(result, list)
                text = json.dumps(result)
                marker = markers.get(field)
                if marker is not None:
                    self.assertNotIn(marker, text, marker)

    def test_grouped_self_readable_fields_refused(self):
        users = self.env["res.users"]
        grouped = sorted(
            {
                name
                for name in users.SELF_READABLE_FIELDS
                if name in users._fields and users._fields[name].groups
            }
        )
        self.assertTrue(grouped)
        self._hpe_login("hpe_emp_a")
        for field in grouped:
            with self.subTest(field=field):
                self._assert_own_user_access_error("read", [[self.user_a.id], [field]])

    def test_pin_refused_by_rpc_reads_and_search(self):
        marker = self.HPE_MARKERS["pin"]
        calls = (
            ("read", "read", [[self.user_a.id], ["pin"]]),
            (
                "search_read",
                "search_read",
                [[["id", "=", self.user_a.id]], ["pin"]],
            ),
            (
                "web_read",
                "web_read",
                [[self.user_a.id], {"pin": {}}],
            ),
            (
                "search_domain",
                "search",
                [[["pin", "=", marker]]],
            ),
            (
                "search_read_domain",
                "search_read",
                [[["pin", "=", marker]], ["id"]],
            ),
        )
        self._hpe_login("hpe_emp_a")
        for label, method, args in calls:
            with self.subTest(call=label):
                self._assert_own_user_access_error(method, args)

    def test_internal_user_reads_own_private_fields(self):
        self.env["hr.employee"].create(
            {
                "name": "HPE Internal Person",
                "user_id": self.user_internal_plain.id,
                "company_id": self.company_a.id,
                "private_street": self.HPE_MARKERS["private_street"],
                "private_city": self.HPE_MARKERS["private_city"],
                "private_email": self.HPE_MARKERS["private_email"],
            }
        )
        fields = ["private_street", "private_city", "private_email"]
        result = self._call_own_user(
            "read",
            [[self.user_internal_plain.id], fields],
            login="hpe_plain",
        )
        text = json.dumps(result)
        for field in fields:
            with self.subTest(field=field):
                self.assertIn(self.HPE_MARKERS[field], text)

    def test_no_other_user_read(self):
        self._hpe_login("hpe_emp_a")
        with mute_logger("odoo.http"):
            try:
                result = self.make_jsonrpc_request(
                    "/web/dataset/call_kw/res.users/read",
                    {
                        "model": "res.users",
                        "method": "read",
                        "args": [[self.user_b.id], ["name"]],
                        "kwargs": {},
                    },
                )
            except JsonRpcException as exc:
                self.assertEqual(str(exc), "odoo.exceptions.AccessError")
                return
        self.assertFalse(result)

    def test_employee_ids_not_followed(self):
        self._hpe_login("hpe_emp_a")
        with mute_logger("odoo.http"):
            try:
                result = self.make_jsonrpc_request(
                    "/web/dataset/call_kw/res.users/read",
                    {
                        "model": "res.users",
                        "method": "read",
                        "args": [
                            [self.user_a.id],
                            [
                                "employee_id",
                                "employee_ids",
                                "employee_resource_calendar_id",
                                "work_contact_id",
                            ],
                        ],
                        "kwargs": {},
                    },
                )
            except JsonRpcException as exc:
                self.assertEqual(str(exc), "odoo.exceptions.AccessError")
                return
        text = json.dumps(result)
        for key, marker in self.HPE_MARKERS.items():
            with self.subTest(key=key):
                self.assertNotIn(marker, text, marker)
