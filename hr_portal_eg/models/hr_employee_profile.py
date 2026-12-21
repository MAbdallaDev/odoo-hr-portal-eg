# pylint: disable=consider-merging-classes-inherited
from odoo import models


class HrEmployee(models.Model):
    _inherit = "hr.employee"
