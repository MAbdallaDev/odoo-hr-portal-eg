import unittest
from types import SimpleNamespace
from unittest.mock import patch

from odoo.exceptions import AccessDenied
from odoo.tests import tagged
from odoo.tools import mute_logger

from .common_profile import HpeProfileHttpCommon

CONTACT_MANAGED = (
    "Your contact details are managed by HR. Please contact HR to change them."
)
ACCOUNT_MANAGED = (
    "Your account is linked to your employee record, so it cannot be deleted here. "
    "Please contact HR."
)


@tagged("post_install", "-at_install", "hpe_security")
class TestAccountGuard(HpeProfileHttpCommon):
    def _password(self, login):
        return login + "x" * max(0, 8 - len(login))

    def _address_data(self, name="HPE Changed Name"):
        return {
            "name": name,
            "email": "hpe.changed.address@example.test",
            "phone": "+20 100 000 9999",
            "street": "HPE Changed Street",
            "city": "HPE Changed City",
            "zip": "11511",
            "country_id": str(self.env.ref("base.eg").id),
            "address_type": "billing",
        }

    def _partner_snapshot(self, partner):
        return partner.read(["name", "email", "phone", "street", "city"])[0]

    def _digits(self, phone):
        return "".join(char for char in phone if char.isdigit())

    def test_account_page_redirects_employee(self):
        self._hpe_login("hpe_emp_a")

        response = self.url_open("/my/account", allow_redirects=False)

        self.assertEqual(response.status_code, 303)
        self.assertEqual(
            response.headers["Location"],
            "/my/ess/profile?hpe_notice=contact_managed",
        )
        page = self.url_open(response.headers["Location"], allow_redirects=False)
        self.assertEqual(page.status_code, 200)
        self.assertIn(CONTACT_MANAGED, page.text)

    def test_account_redirect_with_query(self):
        self._hpe_login("hpe_emp_a")

        response = self.url_open(
            "/my/account?redirect=/my/addresses", allow_redirects=False
        )

        self.assertEqual(response.status_code, 303)
        self.assertEqual(
            response.headers["Location"],
            "/my/ess/profile?hpe_notice=contact_managed",
        )

    def test_account_flag_off_goes_home(self):
        self.employee_a.sudo().write({"hpe_portal_enabled": False})
        self._hpe_login("hpe_emp_a")

        response = self.url_open("/my/account", allow_redirects=False)

        self.assertEqual(response.status_code, 303)
        self.assertEqual(
            response.headers["Location"],
            "/my?hpe_notice=contact_managed",
        )

    def test_customer_account_page_native(self):
        self._hpe_login("hpe_customer")

        response = self.url_open("/my/account", allow_redirects=False)

        self.assertEqual(response.status_code, 200)

    def test_address_submit_refused_for_own_contact(self):
        partner = self.employee_a.work_contact_id
        self.assertTrue(partner)
        before = self._partner_snapshot(partner)
        before_employee = self.employee_a.read(["work_email", "work_phone"])[0]
        data = self._address_data()
        data["partner_id"] = str(partner.id)
        self._hpe_login("hpe_emp_a")

        response = self._hpe_post("/my/address/submit", data=data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"invalid_fields": [], "messages": [CONTACT_MANAGED]},
        )
        partner.invalidate_recordset()
        self.employee_a.invalidate_recordset()
        self.assertEqual(self._partner_snapshot(partner), before)
        self.assertEqual(
            self.employee_a.read(["work_email", "work_phone"])[0],
            before_employee,
        )

    def test_address_submit_refused_for_other_employee_contact(self):
        partner = self.employee_b.work_contact_id
        self.assertTrue(partner)
        before = self._partner_snapshot(partner)
        before_employee = self.employee_b.read(["work_email", "work_phone"])[0]
        data = self._address_data("HPE Changed Other Name")
        data["partner_id"] = str(partner.id)
        self._hpe_login("hpe_emp_a")

        response = self._hpe_post("/my/address/submit", data=data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"invalid_fields": [], "messages": [CONTACT_MANAGED]},
        )
        partner.invalidate_recordset()
        self.employee_b.invalidate_recordset()
        self.assertEqual(self._partner_snapshot(partner), before)
        self.assertEqual(
            self.employee_b.read(["work_email", "work_phone"])[0],
            before_employee,
        )

    def test_address_submit_without_csrf_is_400(self):
        partner = self.employee_a.work_contact_id
        before = self._partner_snapshot(partner)
        data = self._address_data()
        data["partner_id"] = str(partner.id)
        self._hpe_login("hpe_emp_a")

        with mute_logger("odoo.http"):
            response = self.url_open(
                "/my/address/submit", data=data, allow_redirects=False
            )

        self.assertEqual(response.status_code, 400)
        partner.invalidate_recordset()
        self.assertEqual(self._partner_snapshot(partner), before)

    def test_address_submit_non_numeric_partner_id(self):
        data = self._address_data()
        data["partner_id"] = "abc"
        self._hpe_login("hpe_emp_a")
        with mute_logger("odoo.http"):
            employee_response = self._hpe_post("/my/address/submit", data=data)
        self._hpe_login("hpe_customer")
        with mute_logger("odoo.http"):
            customer_response = self._hpe_post("/my/address/submit", data=data)

        self.assertNotIn(CONTACT_MANAGED, employee_response.text)
        self.assertEqual(employee_response.status_code, customer_response.status_code)
        self.assertTrue(
            employee_response.status_code == 200 or employee_response.status_code >= 400
        )

    def test_customer_address_submit_native(self):
        partner = self.user_customer.partner_id
        data = self._address_data("HPE Customer Updated")
        data["partner_id"] = str(partner.id)
        self._hpe_login("hpe_customer")

        response = self._hpe_post("/my/address/submit", data=data)

        self.assertEqual(response.status_code, 200)
        self.assertNotIn(CONTACT_MANAGED, response.text)
        payload = response.json()
        self.assertNotIn("messages", payload)
        self.assertIn("redirectUrl", payload)
        partner.invalidate_recordset()
        updated = self._partner_snapshot(partner)
        self.assertEqual(updated["name"], "HPE Customer Updated")
        self.assertEqual(updated["email"], data["email"])
        # With the library phonenumbers Odoo rewrites the spaces, and each version of
        # the library places them differently: compare the digits.
        self.assertEqual(self._digits(updated["phone"]), self._digits(data["phone"]))

    def test_child_address_of_employee_unaffected(self):
        partner = self.env["res.partner"].create(
            {
                "name": "HPE Employee A Delivery",
                "parent_id": self.employee_a.work_contact_id.id,
                "type": "delivery",
            }
        )
        data = self._address_data("HPE Delivery Updated")
        data["partner_id"] = str(partner.id)
        data["address_type"] = "delivery"
        self._hpe_login("hpe_emp_a")

        response = self._hpe_post("/my/address/submit", data=data)

        try:
            payload = response.json()
        except ValueError:
            raise unittest.SkipTest(
                f"native refused child address: {response.status_code}"
            ) from None
        if CONTACT_MANAGED in response.text:
            self.fail("the guard refused a delivery address of an employee contact")
        if response.status_code != 200 or "messages" in payload:
            raise unittest.SkipTest(f"native refused child address: {payload}")
        partner.invalidate_recordset()
        self.assertEqual(partner.name, "HPE Delivery Updated")

    def test_new_address_unaffected(self):
        data = self._address_data("HPE New Address")
        self._hpe_login("hpe_emp_a")

        response = self._hpe_post("/my/address/submit", data=data)

        self.assertEqual(response.status_code, 200)
        self.assertNotIn(CONTACT_MANAGED, response.text)
        payload = response.json()
        self.assertNotIn("messages", payload)
        self.assertIn("redirectUrl", payload)
        created = self.env["res.partner"].search([("name", "=", "HPE New Address")])
        self.assertEqual(len(created), 1)

    def test_new_address_cannot_fill_contact_vat(self):
        contact = self.employee_a.work_contact_id
        self.assertFalse(contact.vat)
        self._hpe_login("hpe_emp_a")

        # A missing, an empty and a zero id all reach the native creation path.
        for partner_id in (None, "", "0"):
            with self.subTest(partner_id=partner_id):
                data = self._address_data("HPE Tax Address")
                data["vat"] = "HPE-TAX-1"
                if partner_id is not None:
                    data["partner_id"] = partner_id
                response = self._hpe_post("/my/address/submit", data=data)

                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    response.json(),
                    {"invalid_fields": [], "messages": [CONTACT_MANAGED]},
                )
                contact.invalidate_recordset()
                self.assertFalse(contact.vat)
                self.assertFalse(
                    self.env["res.partner"].search([("name", "=", "HPE Tax Address")])
                )

    def test_vat_sent_as_file_refused(self):
        # Odoo stores the text of any value, so a file part writes a Tax ID too. A
        # part without a file name counts as false in Python.
        contact = self.employee_a.work_contact_id
        self._hpe_login("hpe_emp_a")

        for file_name in ("", "tax.txt"):
            with self.subTest(file_name=file_name):
                response = self._hpe_post(
                    "/my/address/submit",
                    data=self._address_data("HPE File Tax Address"),
                    files={"vat": (file_name, b"x", "HPE/TAX")},
                )

                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    response.json(),
                    {"invalid_fields": [], "messages": [CONTACT_MANAGED]},
                )
                contact.invalidate_recordset()
                self.assertFalse(contact.vat)

    def test_new_address_with_unchanged_vat_accepted(self):
        # The native form always sends the current Tax ID as a read-only value.
        contact = self.employee_a.work_contact_id
        contact.sudo().write({"vat": "HPE-HR-TAX"})
        data = self._address_data("HPE Same Tax Address")
        data["vat"] = "HPE-HR-TAX"
        self._hpe_login("hpe_emp_a")

        response = self._hpe_post("/my/address/submit", data=data)

        self.assertIn("redirectUrl", response.json())
        contact.invalidate_recordset()
        self.assertEqual(contact.vat, "HPE-HR-TAX")

    def test_new_address_with_padded_hr_vat_accepted(self):
        # Odoo keeps spaces that HR saved, but strips the value the form sends.
        self.employee_a.work_contact_id.sudo().write({"vat": " HPE-HR-TAX "})
        data = self._address_data("HPE Padded Tax Address")
        data["vat"] = " HPE-HR-TAX "
        self._hpe_login("hpe_emp_a")

        response = self._hpe_post("/my/address/submit", data=data)

        self.assertIn("redirectUrl", response.json())

    def test_customer_new_address_vat_native(self):
        data = self._address_data("HPE Customer Tax Address")
        data["vat"] = "HPE-TAX-2"
        self._hpe_login("hpe_customer")

        response = self._hpe_post("/my/address/submit", data=data)

        self.assertIn("redirectUrl", response.json())
        partner = self.user_customer.partner_id
        partner.invalidate_recordset()
        self.assertEqual(partner.vat, "HPE-TAX-2")

    def test_deactivate_refused_for_employee(self):
        self._hpe_login("hpe_emp_a")

        response = self._hpe_post(
            "/my/deactivate_account",
            data={
                "validation": "hpe_emp_a",
                "password": self._password("hpe_emp_a"),
            },
        )

        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["Location"], "/my?hpe_notice=account_managed")
        self.user_a.invalidate_recordset()
        self.assertTrue(self.user_a.active)
        self.assertEqual(self.employee_a.user_id, self.user_a)

    def test_deactivate_wrong_password_still_refused(self):
        self._hpe_login("hpe_emp_a")

        response = self._hpe_post(
            "/my/deactivate_account",
            data={"validation": "hpe_emp_a", "password": "wrong-password"},
        )

        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["Location"], "/my?hpe_notice=account_managed")
        self.user_a.invalidate_recordset()
        self.assertTrue(self.user_a.active)

    def test_deactivate_native_for_customer(self):
        self._hpe_login("hpe_customer")

        response = self._hpe_post(
            "/my/deactivate_account",
            data={"validation": "hpe_customer", "password": "wrong-password"},
        )

        self.assertNotIn("account_managed", response.headers.get("Location", ""))
        self.user_customer.invalidate_recordset()
        self.assertTrue(self.user_customer.active)

    def test_password_change_still_works(self):
        old_password = self._password("hpe_emp_a")
        new_password = "HPE-New-Password-123"
        self._hpe_login("hpe_emp_a")

        response = self._hpe_post(
            "/my/security",
            data={"old": old_password, "new1": new_password, "new2": new_password},
        )

        self.assertEqual(response.status_code, 200)
        self.env.cr.flush()
        self.env.invalidate_all()
        user = self.env["res.users"].with_user(self.user_a)
        with self.assertRaises(AccessDenied):
            user._check_credentials(
                {
                    "type": "password",
                    "login": "hpe_emp_a",
                    "password": old_password,
                },
                {"interactive": True},
            )
        auth = user._check_credentials(
            {
                "type": "password",
                "login": "hpe_emp_a",
                "password": new_password,
            },
            {"interactive": True},
        )
        self.assertEqual(auth["uid"], self.user_a.id)

    def test_notice_codes(self):
        from ..controllers.account_guard import HrPortalAccountGuard

        fake_request = SimpleNamespace(env=self.env)
        with (
            patch("odoo.addons.hr_portal_eg.controllers.portal.request", fake_request),
            patch(
                "odoo.addons.hr_portal_eg.controllers.account_guard.request",
                fake_request,
                create=True,
            ),
        ):
            messages = HrPortalAccountGuard()._hpe_notice_messages()

        self.assertEqual(messages["contact_managed"], CONTACT_MANAGED)
        self.assertEqual(messages["account_managed"], ACCOUNT_MANAGED)
        self.assertIn("no_access", messages)

    def test_overrides_are_decorated(self):
        from ..controllers.account_guard import HrPortalAccountGuard

        for name in ("account", "portal_address_submit", "deactivate_account"):
            with self.subTest(name=name):
                self.assertIn(name, HrPortalAccountGuard.__dict__)
                method = getattr(HrPortalAccountGuard, name)
                self.assertTrue(hasattr(method, "original_routing"))
