from psycopg2 import IntegrityError

from odoo.exceptions import AccessError, UserError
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

    def test_officer_writes_arabic_name(self):
        location = self.loc_cairo.with_user(self.user_officer)
        location.write({"hpe_name_ar": "المقر الرئيسي بالقاهرة"})
        self.assertEqual(self.loc_cairo.hpe_name_ar, "المقر الرئيسي بالقاهرة")


@tagged("post_install", "-at_install")
class TestWorkLocationMethods(HpeAttendanceCommon):
    def test_is_usable_disabled_geofence(self):
        self.assertEqual(self.loc_home.hpe_latitude, 0.0)
        self.assertTrue(self.loc_home._hpe_is_usable())

    def test_is_usable_unconfigured(self):
        self.loc_alex.write({"hpe_latitude": 0.0, "hpe_longitude": 0.0})
        self.assertFalse(self.loc_alex._hpe_is_usable())

    def test_is_usable_configured(self):
        self.assertTrue(self.loc_cairo._hpe_is_usable())

    def test_open_map_action(self):
        action = self.loc_cairo.action_hpe_open_map()
        self.assertEqual(action["type"], "ir.actions.act_url")
        self.assertEqual(action["target"], "new")
        self.assertIn("mlat=30.0712000", action["url"])
        self.assertIn("mlon=31.0175000", action["url"])
        self.assertTrue(action["url"].startswith("https://www.openstreetmap.org/?"))
        self.assertTrue(action["url"].endswith("#map=17/30.0712000/31.0175000"))

    def test_open_map_without_coordinates_raises(self):
        with self.assertRaises(UserError):
            self.loc_home.action_hpe_open_map()


@tagged("post_install", "-at_install", "hpe_security")
class TestWorkLocationAccess(HpeAttendanceCommon):
    def test_officer_has_own_companies_only(self):
        locations = self.env["hr.work.location"].with_user(self.user_officer)
        companies = self.user_officer.company_ids
        self.assertNotIn(self.company_b, companies)
        found = locations.with_context(allowed_company_ids=companies.ids).search([])
        self.assertIn(self.loc_cairo, found)
        self.assertLessEqual(found.company_id, companies)
        other = self.loc_riyadh.with_user(self.user_officer)
        with self.assertRaises(AccessError):
            other.write({"hpe_radius_m": 151})
        with self.assertRaises(AccessError):
            other.read(["name"])
        self.loc_cairo.with_user(self.user_officer).hpe_radius_m = 151
        self.assertEqual(self.loc_cairo.hpe_radius_m, 151)

    def test_coordinates_are_for_hr_only(self):
        fields = ["hpe_latitude", "hpe_longitude"]
        plain = self.loc_cairo.with_user(self.user_internal_plain)
        self.assertEqual(plain.read(["name"])[0]["name"], "Cairo HQ Test")
        for name in fields:
            with self.subTest(field=name):
                with self.assertRaises(AccessError):
                    plain.read([name])
                # Nor by guessing the value with a search
                with self.assertRaises(AccessError):
                    plain.search([(name, ">", 0)])
        [values] = self.loc_cairo.with_user(self.user_officer).read(fields)
        self.assertTrue(values["hpe_latitude"] and values["hpe_longitude"])


@tagged("post_install", "-at_install")
class TestWorkLocationViews(HpeAttendanceCommon):
    def test_form_view_has_geofence_fields(self):
        arch = self.env["hr.work.location"].get_view(view_type="form")["arch"]
        for name in (
            "hpe_geofence_enabled",
            "hpe_latitude",
            "hpe_longitude",
            "hpe_radius_m",
            "hpe_max_accuracy_m",
            "action_hpe_open_map",
        ):
            self.assertIn(f'name="{name}"', arch)

    def test_list_view_has_geofence_column(self):
        arch = self.env["hr.work.location"].get_view(view_type="list")["arch"]
        self.assertIn('name="hpe_geofence_enabled"', arch)
        self.assertIn('name="hpe_radius_m"', arch)

    def test_menu_visible_to_officer_only(self):
        menu = self.env.ref("hr_portal_eg_attendance.menu_hpe_work_locations")
        menus = self.env["ir.ui.menu"]
        self.assertIn(menu.id, menus.with_user(self.user_officer)._visible_menu_ids())
        self.assertNotIn(
            menu.id, menus.with_user(self.user_internal_plain)._visible_menu_ids()
        )
        self.assertEqual(menu.action, self.env.ref("hr.hr_work_location_action"))


@tagged("post_install", "-at_install")
class TestBackendViewsLoad(HpeAttendanceCommon):
    def _arch(self, model, user, view_type="form"):
        return self.env[model].with_user(user).get_view(view_type=view_type)["arch"]

    def test_employee_form_contains_field(self):
        arch = self._arch("hr.employee", self.user_officer)
        self.assertIn('name="hpe_extra_work_location_ids"', arch)

    def test_attendance_form_contains_hpe_fields(self):
        admin = self.env.ref("base.user_admin")
        arch = self._arch("hr.attendance", admin)
        for name in (
            "hpe_in_work_location_id",
            "hpe_in_distance_m",
            "hpe_in_accuracy_m",
            "hpe_out_work_location_id",
            "hpe_out_distance_m",
            "hpe_out_accuracy_m",
        ):
            self.assertIn(f'name="{name}"', arch)
        list_arch = self._arch("hr.attendance", admin, "list")
        self.assertIn('name="hpe_in_work_location_id"', list_arch)
        self.assertIn('name="hpe_in_distance_m"', list_arch)

    def test_settings_view_contains_block(self):
        arch = self._arch("res.config.settings", self.env.ref("base.user_admin"))
        self.assertIn('name="hpe_attendance_block"', arch)
        self.assertIn('name="hpe_location_retention_days"', arch)
