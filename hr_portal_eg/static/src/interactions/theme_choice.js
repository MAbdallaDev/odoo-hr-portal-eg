import {Interaction} from "@web/public/interaction";
import {registry} from "@web/core/registry";

const STORAGE_KEY = "hpe_theme";
const ATTRIBUTE = "data-hpe-theme";

/**
 * Light, Dark or Auto in the menu of the account. The inline script of the layout
 * applies the stored choice before the page is drawn; here the choice is shown and
 * changed. Auto is no stored choice: the page follows the device (hpe_theme.scss).
 */
export class HpeThemeChoice extends Interaction {
  static selector = ".o_hpe_appearance";
  dynamicContent = {
    "[data-hpe-choice]": {"t-on-click": this.onClick},
  };

  start() {
    this.el.classList.remove("d-none");
    this.show();
  }

  show() {
    const chosen = document.documentElement.getAttribute(ATTRIBUTE) || "auto";
    for (const button of this.el.querySelectorAll("[data-hpe-choice]")) {
      button.setAttribute("aria-checked", String(button.dataset.hpeChoice === chosen));
    }
  }

  onClick(ev) {
    const choice = ev.currentTarget.dataset.hpeChoice;
    const auto = choice === "auto";
    if (auto) {
      document.documentElement.removeAttribute(ATTRIBUTE);
    } else {
      document.documentElement.setAttribute(ATTRIBUTE, choice);
    }
    try {
      if (auto) {
        window.localStorage.removeItem(STORAGE_KEY);
      } else {
        window.localStorage.setItem(STORAGE_KEY, choice);
      }
    } catch {
      // The browser keeps nothing: the choice holds for this page.
    }
    this.show();
  }
}

registry
  .category("public.interactions")
  .add("hr_portal_eg.theme_choice", HpeThemeChoice);
