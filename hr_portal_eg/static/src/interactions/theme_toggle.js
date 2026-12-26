import {Interaction} from "@web/public/interaction";
import {registry} from "@web/core/registry";

const STORAGE_KEY = "hpe_theme";
const ATTRIBUTE = "data-hpe-theme";

/**
 * The dark mode button of the header. The inline script of the layout applies the
 * stored choice before the page is drawn; here the choice is shown and changed.
 * Until a choice is stored, the page follows the device (hpe_theme.scss).
 */
export class HpeThemeToggle extends Interaction {
  static selector = ".o_hpe_theme_toggle";
  dynamicContent = {
    _root: {"t-on-click": this.onClick},
  };

  setup() {
    this.device = window.matchMedia("(prefers-color-scheme: dark)");
  }

  start() {
    this.addListener(this.device, "change", this.show);
    this.el.classList.remove("d-none");
    this.show();
  }

  isDark() {
    const choice = document.documentElement.getAttribute(ATTRIBUTE);
    return choice ? choice === "dark" : this.device.matches;
  }

  show() {
    const dark = this.isDark();
    this.el.setAttribute("aria-pressed", String(dark));
    // A shape, not a colour, tells the two states apart.
    const icon = this.el.querySelector("i");
    icon.classList.toggle("fa-sun-o", dark);
    icon.classList.toggle("fa-moon-o", !dark);
  }

  onClick() {
    const choice = this.isDark() ? "light" : "dark";
    document.documentElement.setAttribute(ATTRIBUTE, choice);
    try {
      window.localStorage.setItem(STORAGE_KEY, choice);
    } catch {
      // The browser keeps nothing: the choice holds for this page.
    }
    this.show();
  }
}

registry
  .category("public.interactions")
  .add("hr_portal_eg.theme_toggle", HpeThemeToggle);
