from odoo import api, fields, models
from odoo.exceptions import UserError


class HrWorkLocation(models.Model):
    _inherit = "hr.work.location"

    hpe_geofence_enabled = fields.Boolean(
        string="Geofence",
        compute="_compute_hpe_geofence_enabled",
        store=True,
        readonly=False,
        precompute=True,
    )
    # Every internal user can read work locations; where they are is for HR only
    hpe_latitude = fields.Float(
        string="Latitude", digits=(10, 7), default=0.0, groups="hr.group_hr_user"
    )
    hpe_longitude = fields.Float(
        string="Longitude", digits=(10, 7), default=0.0, groups="hr.group_hr_user"
    )
    hpe_radius_m = fields.Integer(string="Allowed radius (m)", default=150)
    hpe_max_accuracy_m = fields.Integer(
        string="Maximum accuracy (m)",
        default=50,
        help="The position accuracy reported by the phone must be at most this value.",
    )

    _hpe_latitude_range = models.Constraint(
        "CHECK(hpe_latitude BETWEEN -90 AND 90)",
        "The latitude must be between -90 and 90.",
    )
    _hpe_longitude_range = models.Constraint(
        "CHECK(hpe_longitude BETWEEN -180 AND 180)",
        "The longitude must be between -180 and 180.",
    )
    _hpe_radius_range = models.Constraint(
        "CHECK(hpe_radius_m BETWEEN 10 AND 5000)",
        "The allowed radius must be between 10 and 5000 metres.",
    )
    _hpe_max_accuracy_range = models.Constraint(
        "CHECK(hpe_max_accuracy_m BETWEEN 5 AND 500)",
        "The maximum accuracy must be between 5 and 500 metres.",
    )

    @api.depends("location_type")
    def _compute_hpe_geofence_enabled(self):
        for location in self:
            location.hpe_geofence_enabled = location.location_type != "home"

    def _hpe_is_usable(self):
        """True when the geofence is off, or on with a configured centre."""
        self.ensure_one()
        if not self.hpe_geofence_enabled:
            return True
        return (self.hpe_latitude, self.hpe_longitude) != (0.0, 0.0)

    def action_hpe_open_map(self):
        self.ensure_one()
        if (self.hpe_latitude, self.hpe_longitude) == (0.0, 0.0):
            raise UserError(self.env._("Set the latitude and longitude first."))
        lat = f"{self.hpe_latitude:.7f}"
        lon = f"{self.hpe_longitude:.7f}"
        return {
            "type": "ir.actions.act_url",
            "url": (
                f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}"
                f"#map=17/{lat}/{lon}"
            ),
            "target": "new",
        }
