import {Interaction} from "@web/public/interaction";
import {registry} from "@web/core/registry";

/**
 * Sends a form once: the answer to the second press of a double click would hide
 * the good answer to the first one behind an error.
 */
export class HpeSubmitOnce extends Interaction {
  static selector = ".o_hpe_page form[method='post']";
  dynamicContent = {
    _root: {"t-on-submit": this.onSubmit},
    // The back button may show the page as it was left
    _window: {"t-on-pageshow": () => this.setSent(false)},
  };

  setup() {
    this.sent = false;
  }

  onSubmit(ev) {
    if (this.sent) {
      ev.preventDefault();
      return;
    }
    this.setSent(true);
  }

  setSent(sent) {
    this.sent = sent;
    for (const button of this.el.querySelectorAll("button[type='submit']")) {
      // Not the attribute "disabled": the pressed button would lose the focus
      button.classList.toggle("disabled", sent);
    }
  }
}

registry.category("public.interactions").add("hr_portal_eg.submit_once", HpeSubmitOnce);
