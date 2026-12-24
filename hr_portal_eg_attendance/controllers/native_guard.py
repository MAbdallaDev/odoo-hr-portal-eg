from odoo.http import request, route

from odoo.addons.hr_attendance.controllers.main import HrAttendance


class HrPortalAttendanceNativeGuard(HrAttendance):
    """The native systray routes record and read without any location check.

    They are open to every logged-in user, so a portal employee could use them to
    go around the geofence (FR-014). They stay native for internal users
    (gap G-L1-040).
    """

    def _hpe_refuse_portal_user(self):
        if not request.env.user._is_internal():
            raise request.not_found()

    @route()
    def systray_attendance(self, latitude=False, longitude=False):
        self._hpe_refuse_portal_user()
        return super().systray_attendance(latitude=latitude, longitude=longitude)

    @route()
    def user_attendance_data(self):
        self._hpe_refuse_portal_user()
        return super().user_attendance_data()
