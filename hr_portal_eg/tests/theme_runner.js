/**
 * Runs the inline script of the layout and static/src/interactions/theme_toggle.js
 * in Node with a stubbed browser.
 *
 * usage: node theme_runner.js <path of theme_toggle.js>
 * stdin: one scenario as JSON; stdout: what the page showed after each step, as JSON.
 * Called by test_theme_script.py, which holds the scenarios and the assertions.
 */
const fs = require("fs");

const source = fs.readFileSync(process.argv[2], "utf8");
const scenario = JSON.parse(fs.readFileSync(0, "utf8"));

const storage = {...(scenario.storage || {})};
const attributes = {};
const listeners = {};

const refuse = () => {
  if (scenario.blocked) {
    throw new Error("SecurityError");
  }
};

const element = (classes) => {
  const names = new Set(classes);
  return {
    names,
    classList: {
      remove: (name) => names.delete(name),
      toggle: (name, force) => (force ? names.add(name) : names.delete(name)),
    },
  };
};

const icon = element(["fa", "fa-moon-o"]);
const button = element(["o_hpe_theme_toggle", "d-none"]);
button.attributes = {"aria-pressed": "false"};
button.setAttribute = (name, value) => (button.attributes[name] = value);
button.querySelector = () => icon;

const device = {
  matches: Boolean(scenario.device_dark),
  addEventListener: (name, fn) => (listeners[`device:${name}`] = fn),
};

const window = {
  localStorage: {
    getItem: (key) => {
      refuse();
      return key in storage ? storage[key] : null;
    },
    setItem: (key, value) => {
      refuse();
      storage[key] = String(value);
    },
  },
  matchMedia: () => device,
  addEventListener: (name, fn) => (listeners[name] = fn),
};

const document = {
  documentElement: {
    getAttribute: (name) => (name in attributes ? attributes[name] : null),
    setAttribute: (name, value) => (attributes[name] = String(value)),
  },
};

class Interaction {
  constructor(el) {
    this.el = el;
  }
  addListener(target, name, fn) {
    target.addEventListener(name, fn.bind(this));
  }
}

const registered = [];
const registry = {
  category: (category) => ({
    add: (key, value) => registered.push([category, key, value.name]),
  }),
};

const state = () => ({
  theme: document.documentElement.getAttribute("data-hpe-theme"),
  stored: storage.hpe_theme === undefined ? null : storage.hpe_theme,
  pressed: button.attributes["aria-pressed"],
  icons: [...icon.names].filter((name) => name.startsWith("fa-")),
  hidden: button.names.has("d-none"),
});

// The inline script of the layout: it runs while the page is read, before any asset.
new Function("window", "document", scenario.boot)(window, document);
const booted = document.documentElement.getAttribute("data-hpe-theme");

const code = source.replace(/^import .*;$/gm, "").replace(/^export class/m, "class");
const Toggle = new Function(
  "Interaction",
  "registry",
  "window",
  "document",
  `${code}\nreturn HpeThemeToggle;`
)(Interaction, registry, window, document);

const toggle = new Toggle(button);
toggle.setup();
toggle.start();
const states = [state()];
for (const step of scenario.steps || []) {
  if (step === "press") {
    toggle.dynamicContent._root["t-on-click"].call(toggle);
  } else {
    device.matches = step === "device:dark";
    listeners["device:change"]();
  }
  states.push(state());
}

process.stdout.write(
  JSON.stringify({selector: Toggle.selector, registered, booted, states})
);
