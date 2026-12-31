import {Interaction} from "@web/public/interaction";
import {registry} from "@web/core/registry";

const PREVIEW_URL = "/my/ess/time-off/preview";
const DEBOUNCE_MS = 300;
const FULL_FIELDS = ["request_date_from", "request_date_to"];
const HALF_FIELDS = ["half_day_date", "half_day_period"];
const AUTHORIZATION_FIELDS = [
  "form",
  "request_date_from",
  "request_hour_from",
  "request_hour_to",
];

/**
 * Shows only what the chosen type needs and previews the duration.
 * A help only: the server checks everything again when the form is sent.
 */
export class HpeTimeOffPreview extends Interaction {
  static selector = ".o_hpe_time_off_form";
  dynamicContent = {
    "select, input[type=date], input[type=radio]": {"t-on-change": this.onChange},
  };

  setup() {
    this.turn = 0;
    this.refreshLater = this.debounced(this.refresh, DEBOUNCE_MS);
  }

  start() {
    this.applyChoices();
    this.refresh();
  }

  onChange() {
    this.applyChoices();
    // The shown duration, and an answer still on its way, belong to the old choice.
    this.turn += 1;
    this.showDuration("");
    this.refreshLater();
  }

  field(name) {
    return this.el.elements.namedItem(name);
  }

  applyChoices() {
    if (this.field("holiday_status_id")) {
      this.applyType();
    } else {
      this.applyEndTimes();
    }
  }

  applyType() {
    const type = this.field("holiday_status_id").selectedOptions[0];
    const {unit, support, balance, firstDay} = (type && type.dataset) || {};
    const show = (selector, visible) =>
      this.el.querySelector(selector).classList.toggle("d-none", !visible);
    show(".o_hpe_length", unit === "half_day");
    if (unit !== "half_day") {
      // The style sheet shows the dates of the checked length.
      this.field("leave_length").value = "full";
    }
    // A date nobody can see must not stop the form with a message of the browser.
    const isHalf = this.field("leave_length").value === "half";
    const start = this.field("request_date_from");
    const end = this.field("request_date_to");
    this.field("half_day_date").disabled = !isHalf;
    start.disabled = isHalf;
    end.disabled = isHalf;
    // The first open day depends on the type; the end is not before the start.
    const first = firstDay || this.el.dataset.firstDay;
    this.field("half_day_date").min = first;
    start.min = first;
    end.min = start.value > first ? start.value : first;
    show(".o_hpe_balance", balance);
    this.el.querySelector(".o_hpe_balance output").textContent = balance || "";
    show(".o_hpe_support", support === "1");
    this.field("attachment").required = support === "1";
  }

  applyEndTimes() {
    const {minHours, maxHours} = this.el.dataset;
    const start = this.field("request_hour_from").value;
    const end = this.field("request_hour_to");
    for (const option of end.options) {
      const length = Number(option.value) - Number(start);
      const allowed =
        !start ||
        !option.value ||
        (length >= Number(minHours) && length <= Number(maxHours));
      option.hidden = !allowed;
      option.disabled = !allowed;
      if (!allowed && option.selected) {
        end.value = "";
      }
    }
  }

  previewFields() {
    if (!this.field("holiday_status_id")) {
      return AUTHORIZATION_FIELDS;
    }
    const isHalf = this.field("leave_length").value === "half";
    return [
      "holiday_status_id",
      "leave_length",
      ...(isHalf ? HALF_FIELDS : FULL_FIELDS),
    ];
  }

  async refresh() {
    this.turn += 1;
    const turn = this.turn;
    const body = new FormData();
    body.append("csrf_token", odoo.csrf_token);
    for (const name of this.previewFields()) {
      const value = this.field(name).value;
      if (!value) {
        // Still being filled in: an error text now would only disturb.
        return;
      }
      body.append(name, value);
    }
    const {text, balance} = await this.waitFor(this.readPreview(body));
    if (turn === this.turn) {
      this.showDuration(text);
      if (balance !== undefined) {
        // The balance on the first day of the request, not today's; "" for an
        // authorization in a month without a quota.
        this.el.querySelector("output").textContent = balance;
      }
    }
  }

  async readPreview(body) {
    try {
      const response = await fetch(PREVIEW_URL, {
        method: "POST",
        body,
        credentials: "same-origin",
        redirect: "manual",
      });
      // Without a session Odoo redirects to the login page; the token of an older
      // session is a bad request.
      if (response.type === "opaqueredirect" || response.status === 400) {
        const expired = this.el.querySelector('.o_hpe_msg[data-key="expired"]');
        return {text: expired.textContent};
      }
      const result = await response.json();
      return {
        text: result.ok ? result.display : result.message,
        balance: result.balance,
      };
    } catch {
      return {text: ""};
    }
  }

  showDuration(text) {
    this.el.querySelector(".o_hpe_duration").textContent = text;
  }
}

registry
  .category("public.interactions")
  .add("hr_portal_eg_leave.time_off_preview", HpeTimeOffPreview);
