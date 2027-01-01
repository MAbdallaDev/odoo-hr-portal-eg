/**
 * Runs static/src/interactions/attendance_weeks.js in Node with a stubbed page.
 *
 * usage: node attendance_weeks_runner.js <path of attendance_weeks.js>
 * stdin: {weeks, direction, steps}; a step is "older", "newer" or [x, y], a swipe.
 * stdout: after every step the visible weeks, titles and the two aria-disabled.
 * Called by test_weeks_script.py, which holds the scenarios and the assertions.
 */
const fs = require("fs");

const source = fs.readFileSync(process.argv[2], "utf8");
const scenario = JSON.parse(fs.readFileSync(0, "utf8"));

const node = (hidden) => ({
  hidden,
  classList: {
    toggle(name, force) {
      if (name === "d-none") {
        this.owner.hidden = force;
      }
    },
  },
});
const nodes = () =>
  Array.from({length: scenario.weeks}, (_, i) => {
    const item = node(i > 0);
    item.classList.owner = item;
    return item;
  });
const button = (step) => ({
  dataset: {step},
  attributes: {},
  setAttribute(name, value) {
    this.attributes[name] = value;
  },
});
const page = {
  ".o_hpe_week": nodes(),
  ".o_hpe_week_title": nodes(),
  ".o_hpe_week_move": [button("1"), button("-1")],
};

class Interaction {
  constructor(el) {
    this.el = el;
  }
}
const seen = {registered: [], states: []};
const registry = {
  category: (category) => ({
    add: (key, value) => seen.registered.push([category, key, value.name]),
  }),
};
const code = source.replace(/^import .*$/gm, "").replace(/^export /gm, "");
const Weeks = new Function(
  "Interaction",
  "registry",
  "getComputedStyle",
  `${code}; return HpeAttendanceWeeks;`
)(Interaction, registry, () => ({direction: scenario.direction}));

const weeks = new Weeks({querySelectorAll: (selector) => page[selector]});
weeks.setup();
const visible = (selector) =>
  page[selector].flatMap((item, i) => (item.hidden ? [] : [i]));
for (const step of scenario.steps) {
  if (Array.isArray(step)) {
    const [x, y] = step;
    weeks.onTouchStart({touches: [{clientX: 200, clientY: 200}]});
    weeks.onTouchEnd({changedTouches: [{clientX: 200 + x, clientY: 200 + y}]});
  } else {
    const [older, newer] = page[".o_hpe_week_move"];
    weeks.onMove({currentTarget: step === "older" ? older : newer});
  }
  seen.states.push([
    visible(".o_hpe_week"),
    visible(".o_hpe_week_title"),
    page[".o_hpe_week_move"].map((item) => item.attributes["aria-disabled"]),
  ]);
}
console.log(JSON.stringify(seen));
