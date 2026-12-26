from odoo.http import request, route
from odoo.service import security

from odoo.addons.web.controllers.home import Home
from odoo.addons.web.controllers.utils import is_user_internal

from .portal import HPE_NOTICE_PARAM, HPE_URL_PREFIX


class HpeHome(Home):
    """Send a portal employee to the right first page after every kind of login.

    It extends the class of `web`, not the one of `portal`, so that it runs before the
    classes of `portal` and `website`, which send every portal user to /my.
    """

    def _hpe_landing(self, uid):
        """Return the first page of a portal employee, or None: Odoo decides."""
        if is_user_internal(uid):
            return None
        # The request has no user yet while the second factor is open.
        env = request.env(user=uid)
        # Then its company is the one of the website, which may not be the user's.
        companies = env.context.get("allowed_company_ids") or []
        if not set(companies) <= set(env.user._get_company_ids()):
            own = env.user.company_id.ids
            env = env(context={**env.context, "allowed_company_ids": own})
        employees = env["hr.employee"]
        if employees._hpe_get_portal_employee():
            return HPE_URL_PREFIX
        if employees._hpe_user_is_employee():
            return f"/my?{HPE_NOTICE_PARAM}=no_access"
        return None

    def _hpe_session_landing(self):
        """Return the landing page of the open session, or None."""
        uid = request.session.uid
        if uid and security.check_session(request.session, request.env, request):
            return self._hpe_landing(uid)
        return None

    def _login_redirect(self, uid, redirect=None):
        if not redirect:
            redirect = self._hpe_landing(uid)
        return super()._login_redirect(uid, redirect=redirect)

    @route()
    def index(self, *args, **kw):
        landing = self._hpe_session_landing()
        if landing:
            return request.redirect(landing)
        return super().index(*args, **kw)

    @route()
    def web_client(self, s_action=None, **kw):
        landing = self._hpe_session_landing()
        if landing:
            return request.redirect(landing)
        return super().web_client(s_action, **kw)
