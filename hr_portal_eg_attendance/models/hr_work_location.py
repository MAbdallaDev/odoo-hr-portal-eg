from odoo import api, fields, models


class HrWorkLocation(models.Model):
    _inherit = "hr.work.location"

    hpe_geofence_enabled = fields.Boolean(
        string="Geofence",
        compute="_compute_hpe_geofence_enabled",
        store=True,
        readonly=False,
        precompute=True,
    )
    hpe_latitude = fields.Float(string="Latitude", digits=(10, 7), default=0.0)
    hpe_longitude = fields.Float(string="Longitude", digits=(10, 7), default=0.0)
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
