import {Interaction} from "@web/public/interaction";
import {registry} from "@web/core/registry";

const SWIPE_PX = 50;

/** Shows one week of the history: two buttons, or a swipe to the side. */
export class HpeAttendanceWeeks extends Interaction {
  static selector = ".o_hpe_weeks";
  dynamicContent = {
    _root: {
      "t-on-touchstart": this.onTouchStart,
      "t-on-touchend": this.onTouchEnd,
    },
    ".o_hpe_week_move": {"t-on-click": this.onMove},
  };

  setup() {
    // 0 is this week; a higher number is an older week
    this.index = 0;
    // Not "start": that is a method of Interaction
    this.touch = null;
  }

  onMove(ev) {
    this.move(Number(ev.currentTarget.dataset.step));
  }

  move(step) {
    const weeks = this.el.querySelectorAll(".o_hpe_week");
    const titles = this.el.querySelectorAll(".o_hpe_week_title");
    const index = this.index + step;
    if (index < 0 || index >= weeks.length) {
      return;
    }
    this.index = index;
    for (const nodes of [weeks, titles]) {
      nodes.forEach((node, i) => node.classList.toggle("d-none", i !== index));
    }
    // Not "disabled": the pressed button would lose the focus
    for (const button of this.el.querySelectorAll(".o_hpe_week_move")) {
      const target = index + Number(button.dataset.step);
      button.setAttribute(
        "aria-disabled",
        String(target < 0 || target >= weeks.length)
      );
    }
  }

  onTouchStart(ev) {
    const touch = ev.touches.length === 1 && ev.touches[0];
    this.touch = touch ? {x: touch.clientX, y: touch.clientY} : null;
  }

  onTouchEnd(ev) {
    if (!this.touch) {
      return;
    }
    const touch = ev.changedTouches[0];
    const x = touch.clientX - this.touch.x;
    const y = touch.clientY - this.touch.y;
    this.touch = null;
    if (Math.abs(x) < SWIPE_PX || Math.abs(x) < 2 * Math.abs(y)) {
      return;
    }
    // The older week lies where the reading begins
    const rtl = getComputedStyle(this.el).direction === "rtl";
    this.move(x > 0 === rtl ? -1 : 1);
  }
}

registry
  .category("public.interactions")
  .add("hr_portal_eg_attendance.attendance_weeks", HpeAttendanceWeeks);
