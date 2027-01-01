from odoo.tests import BaseCase, tagged

from odoo.addons.hr_portal_eg_attendance.tools.geo import haversine_m

from .common import ALEXANDRIA, CAIRO


@tagged("post_install", "-at_install")
class TestHaversine(BaseCase):
    def test_same_point_is_zero(self):
        self.assertEqual(haversine_m(*CAIRO, *CAIRO), 0.0)

    def test_known_distance(self):
        # Cairo HQ to Alexandria Branch of the demo data: about 163.7 km.
        distance = haversine_m(*CAIRO, *ALEXANDRIA)
        self.assertAlmostEqual(distance, 163_700, delta=163_700 * 0.005)

    def test_one_degree_latitude(self):
        self.assertAlmostEqual(haversine_m(0.0, 0.0, 1.0, 0.0), 111_195, delta=50)

    def test_symmetric(self):
        self.assertEqual(
            haversine_m(*CAIRO, *ALEXANDRIA), haversine_m(*ALEXANDRIA, *CAIRO)
        )

    def test_antimeridian(self):
        self.assertAlmostEqual(haversine_m(0.0, 179.9999, 0.0, -179.9999), 22, delta=1)
