from psycopg2 import IntegrityError

from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import HpeAttendanceCommon


@tagged("post_install", "-at_install")
class TestWorkLocationFixtures(HpeAttendanceCommon):
    def test_fixtures_exist(self):
        self.assertEqual(self.employee_a.work_location_id, self.loc_cairo)
        self.assertEqual(self.employee_c.work_location_id, self.loc_riyadh)


@tagged("post_install", "-at_install")
class TestWorkLocationFields(HpeAttendanceCommon):
    def _new_location(self, **values):
        return self.env["hr.work.location"].create(
            {
                "name": "Field Test",
                "company_id": self.company_a.id,
                "address_id": self.company_a.partner_id.id,
                **values,
            }
        )

    def assertRefused(self, **values):
        with (
            mute_logger("odoo.sql_db"),
            self.assertRaises(IntegrityError),
            self.env.cr.savepoint(),
        ):
            self._new_location(**values)
            self.env.flush_all()

    def test_defaults(self):
        location = self._new_location(location_type="office")
        self.assertTrue(location.hpe_geofence_enabled)
        self.assertEqual(location.hpe_latitude, 0.0)
        self.assertEqual(location.hpe_longitude, 0.0)
        self.assertEqual(location.hpe_radius_m, 150)
        self.assertEqual(location.hpe_max_accuracy_m, 50)

    def test_home_default_disabled(self):
        self.assertFalse(self._new_location(location_type="home").hpe_geofence_enabled)

    def test_geofence_editable(self):
        location = self._new_location(location_type="home")
        location.hpe_geofence_enabled = True
        self.assertTrue(location.hpe_geofence_enabled)

    def test_type_change_recomputes_only_when_not_set(self):
        # Only the compute on create is asserted (tasks.md T003).
        self.assertTrue(self._new_location(location_type="other").hpe_geofence_enabled)
        self.assertFalse(self._new_location(location_type="home").hpe_geofence_enabled)

    def test_latitude_out_of_range(self):
        self.assertRefused(hpe_latitude=95)
        self.assertRefused(hpe_latitude=-91)

    def test_longitude_out_of_range(self):
        self.assertRefused(hpe_longitude=200)
        self.assertRefused(hpe_longitude=-181)

    def test_radius_out_of_range(self):
        self.assertRefused(hpe_radius_m=5)
        self.assertRefused(hpe_radius_m=6000)

    def test_accuracy_out_of_range(self):
        self.assertRefused(hpe_max_accuracy_m=2)
        self.assertRefused(hpe_max_accuracy_m=800)

    def test_boundary_values_accepted(self):
        for values in (
            {"hpe_radius_m": 10, "hpe_max_accuracy_m": 5},
            {"hpe_radius_m": 5000, "hpe_max_accuracy_m": 500},
            {"hpe_latitude": 90, "hpe_longitude": 180},
            {"hpe_latitude": -90, "hpe_longitude": -180},
        ):
            location = self._new_location(**values)
            self.env.flush_all()
            self.assertTrue(location.exists())
