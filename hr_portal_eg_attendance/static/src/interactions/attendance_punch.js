import {Interaction} from "@web/public/interaction";
import {registry} from "@web/core/registry";

const TIMEOUT_MS = 15000;

export class HpeAttendancePunch extends Interaction {
  static selector = ".o_hpe_attendance";
  dynamicContent = {
    ".o_hpe_punch": {"t-on-click": this.locked(this.onPunch, true)},
  };

  msg(key) {
    const node = this.el.querySelector(`.o_hpe_msg[data-key="${key}"]`);
    return node ? node.textContent.trim() : "";
  }

  async onPunch(ev) {
    const action = ev.currentTarget.dataset.action;
    if (!window.isSecureContext) {
      return this.showResult(this.msg("insecure"), "danger");
    }
    if (!navigator.geolocation) {
      return this.showResult(this.msg("unsupported"), "danger");
    }
    this.showResult(this.msg("sending"), "info");
    let position;
    try {
      position = await this.waitFor(this.readPosition());
    } catch (error) {
      const keys = {1: "denied", 2: "unavailable", 3: "timeout"};
      return this.showResult(
        this.msg(keys[error && error.code] || "unavailable"),
        "danger"
      );
    }
    const body = new FormData();
    body.append("csrf_token", odoo.csrf_token);
    body.append("action", action);
    body.append("latitude", position.coords.latitude);
    body.append("longitude", position.coords.longitude);
    body.append("accuracy", position.coords.accuracy);
    body.append("position_ts", Math.round(position.timestamp));
    let result;
    try {
      const response = await this.waitFor(
        fetch("/my/ess/attendance/check", {
          method: "POST",
          body,
          credentials: "same-origin",
        })
      );
      result = await this.waitFor(response.json());
    } catch {
      return this.showResult(this.msg("network"), "danger");
    }
    this.showResult(result.message, result.ok ? "success" : "danger");
    if (result.ok) {
      window.location.reload();
    }
  }

  readPosition() {
    return new Promise((resolve, reject) => {
      navigator.geolocation.getCurrentPosition(resolve, reject, {
        enableHighAccuracy: true,
        timeout: TIMEOUT_MS,
        maximumAge: 0,
      });
    });
  }

  showResult(text, tone) {
    const el = this.el.querySelector(".o_hpe_result");
    el.textContent = text;
    el.className = `alert alert-${tone} o_hpe_result`;
  }
}

registry
  .category("public.interactions")
  .add("hr_portal_eg_attendance.punch", HpeAttendancePunch);
