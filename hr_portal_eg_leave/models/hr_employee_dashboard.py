# pylint: disable=consider-merging-classes-inherited
import logging

import psycopg2

from odoo import models

_logger = logging.getLogger(__name__)


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    def _hpe_dashboard_cards(self):
        cards = super()._hpe_dashboard_cards()
        for name in ("_hpe_leave_balance_card", "_hpe_pending_requests_card"):
            try:
                card = getattr(self, name)()
            except psycopg2.Error:
                # The transaction is aborted: Odoo has to retry or fail the request.
                raise
            except Exception:
                # deliberate: a card must never break the portal
                _logger.exception(
                    "Dashboard card %s failed for employee %s", name, self.id
                )
                continue
            if card:
                cards.append(card)
        return cards

    def _hpe_leave_balance_card(self):
        """Return the annual leave card dict, or None when the company has no usable
        type."""
        balance = self._hpe_annual_leave_balance()
        if balance is None:
            return None
        # "+ 0.0" turns -0.0 into 0.0: it would be shown as "-0".
        remaining = round(balance["remaining"], 2) + 0.0
        if remaining > 0:
            tone = "neutral"
        elif remaining == 0:
            tone = "warning"
        else:
            tone = "danger"
        unit = "hour" if balance["unit"] == "hours" else "day"
        return {
            "key": "leave_balance",
            "sequence": 10,
            "title": self.env._("Annual leave balance"),
            "value": self._hpe_amount_text(remaining, unit),
            "subtitle": self.env._("Available"),
            "url": "/my/ess/time-off",
            "tone": tone,
        }

    def _hpe_pending_requests_card(self):
        """Return the pending requests card dict."""
        count = self._hpe_pending_leave_count()
        return {
            "key": "pending_requests",
            "sequence": 20,
            "title": self.env._("Pending requests"),
            "value": str(count),
            "subtitle": self.env._("Waiting for approval"),
            "url": "/my/ess/time-off",
            "tone": "warning" if count else "neutral",
        }
