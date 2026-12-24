"""Demo data of the attendance addon, and the dashboard of every persona.

Runs only where demo data is loaded: `make demo-test`, or `make demo-ci` in Docker.
"""

from datetime import timedelta
from unittest import SkipTest

from lxml import html

from odoo import fields
from odoo.tests import TransactionCase, tagged
from odoo.tests.common import loaded_demo_data

from odoo.addons.hr_portal_eg.tests.common import HpeHttpCommon

LOGINS = (
    "mona",
    "youssef",
    "mostafa",
    "karim",
    "hala",
    "omar",
    "ahmed",
    "sara.customer",
)


@tagged("post_install", "-at_install")
class TestAttendanceDemo(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if not loaded_demo_data(cls.env):
            raise SkipTest("Demo data is not loaded")

    def _location(self, name):
        return self.env.ref(f"hr_portal_eg.hpe_work_location_{name}")

    def _employee(self, name):
        return self.env.ref(f"hr_portal_eg.hpe_employee_{name}")

    def test_geofences(self):
        for name, latitude, longitude, radius in (
            ("cairo_hq", 30.0712, 31.0175, 150),
            ("alexandria", 31.2001, 29.9187, 200),
            ("riyadh", 24.7136, 46.6753, 150),
        ):
            with self.subTest(location=name):
                location = self._location(name)
                self.assertTrue(location.hpe_geofence_enabled)
                self.assertAlmostEqual(location.hpe_latitude, latitude, places=4)
                self.assertAlmostEqual(location.hpe_longitude, longitude, places=4)
                self.assertEqual(location.hpe_radius_m, radius)
        self.assertFalse(self._location("home").hpe_geofence_enabled)

    def test_closed_attendances(self):
        week_ago = fields.Datetime.now() - timedelta(days=8)
        for name, count in (("mona", 3), ("youssef", 3), ("ahmed", 0)):
            with self.subTest(employee=name):
                attendances = self.env["hr.attendance"].search(
                    [("employee_id", "=", self._employee(name).id)]
                )
                self.assertEqual(len(attendances), count)
                for attendance in attendances:
                    self.assertTrue(attendance.check_out)
                    self.assertGreater(attendance.check_in, week_ago)
                    self.assertEqual(attendance.in_mode, "hpe_portal")

    def test_allowed_locations(self):
        for name, location in (("mona", "cairo_hq"), ("ahmed", "riyadh")):
            with self.subTest(employee=name):
                self.assertEqual(
                    self._employee(name)._hpe_allowed_work_locations(),
                    self._location(location),
                )

    def test_hala_is_attendance_officer(self):
        hala = self.env.ref("hr_portal_eg.hpe_user_hala")
        self.assertTrue(hala.has_group("hr_attendance.group_hr_attendance_user"))


@tagged("post_install", "-at_install")
class TestPersonaDashboards(HpeHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if not loaded_demo_data(cls.env):
            raise SkipTest("Demo data is not loaded")
        if cls.env["ir.module.module"]._get("hr_portal_eg_leave").state != "installed":
            raise SkipTest("needs hr_portal_eg_leave")

    def test_cards_of_each_persona(self):
        for login, values in (
            ("mona", ["17 days", "1", "Not checked in"]),
            ("youssef", ["21 days", "0", "Not checked in"]),
            ("ahmed", ["21 days", "0", "Not checked in"]),
        ):
            with self.subTest(login=login):
                self.authenticate(login, "demo")
                response = self.url_open("/my/ess", allow_redirects=False)
                self.assertEqual(response.status_code, 200)
                page = html.fromstring(response.text)
                self.assertEqual(
                    [
                        " ".join(value.text_content().split())
                        for value in page.find_class("o_hpe_card_value")
                    ],
                    values,
                )
                self.assertEqual(len(page.find_class("o_hpe_tile")), 5)

    def test_no_access_personas(self):
        for login in ("sara.customer", "omar"):
            with self.subTest(login=login):
                self.authenticate(login, "demo")
                response = self.url_open("/my/ess", allow_redirects=False)
                self.assertEqual(response.status_code, 303)
                self.assertEqual(
                    response.headers["Location"], "/my?hpe_notice=no_access"
                )
                home = self.url_open("/my", allow_redirects=False)
                self.assertEqual(home.status_code, 200)
                self.assertNotIn("portal_hpe_category", home.text)

    def test_every_login_works(self):
        for login in LOGINS:
            with self.subTest(login=login):
                session = self.authenticate(login, "demo")
                user = self.env["res.users"].search([("login", "=", login)])
                self.assertEqual(session.uid, user.id)
                response = self.url_open("/my", allow_redirects=False)
                self.assertEqual(response.status_code, 200)
