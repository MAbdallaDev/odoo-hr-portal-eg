/**
 * Runs the inline script of the layout and static/src/interactions/theme_choice.js
 * in Node with a stubbed browser.
 *
 * usage: node theme_runner.js <path of theme_choice.js>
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
  return {names, classList: {remove: (name) => names.delete(name)}};
};

const buttons = ["light", "dark", "auto"].map((choice) => {
  const button = {dataset: {hpeChoice: choice}, attributes: {}};
  button.setAttribute = (name, value) => (button.attributes[name] = value);
  return button;
});
const group = element(["o_hpe_appearance", "d-none"]);
group.querySelectorAll = () => buttons;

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
    removeItem: (key) => {
      refuse();
      delete storage[key];
    },
  },
  addEventListener: (name, fn) => (listeners[name] = fn),
};

const document = {
  documentElement: {
    getAttribute: (name) => (name in attributes ? attributes[name] : null),
    setAttribute: (name, value) => (attributes[name] = String(value)),
    removeAttribute: (name) => delete attributes[name],
  },
};

class Interaction {
  constructor(el) {
    this.el = el;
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
  checked: buttons
    .filter((button) => button.attributes["aria-checked"] === "true")
    .map((button) => button.dataset.hpeChoice),
  hidden: group.names.has("d-none"),
});

// The inline script of the layout: it runs while the page is read, before any asset.
new Function("window", "document", scenario.boot)(window, document);
const booted = document.documentElement.getAttribute("data-hpe-theme");

const code = source.replace(/^import .*;$/gm, "").replace(/^export class/m, "class");
const Choice = new Function(
  "Interaction",
  "registry",
  "window",
  "document",
  `${code}\nreturn HpeThemeChoice;`
)(Interaction, registry, window, document);

const choice = new Choice(group);
choice.start();
const states = [state()];
const handler = choice.dynamicContent["[data-hpe-choice]"]["t-on-click"];
for (const step of scenario.steps || []) {
  if (step === "forgotten") {
    delete storage.hpe_theme;
  } else if (step === "pageshow") {
    listeners.pageshow();
  } else {
    handler.call(choice, {
      currentTarget: buttons.find((button) => button.dataset.hpeChoice === step),
    });
  }
  states.push(state());
}

process.stdout.write(
  JSON.stringify({selector: Choice.selector, registered, booted, states})
);
