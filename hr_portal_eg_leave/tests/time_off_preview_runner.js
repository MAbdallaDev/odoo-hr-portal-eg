/**
 * Runs static/src/interactions/time_off_preview.js in Node with a stubbed browser.
 *
 * usage: node time_off_preview_runner.js <path of time_off_preview.js>
 * stdin: one scenario as JSON; stdout: what the script did, as JSON.
 * Called by test_preview_script.py, which holds the scenarios and the assertions and
 * reads the form from the page the server renders.
 *
 * Steps of a scenario: {set: {name: value}} changes fields and lets the debounce pass
 * (or not, with wait: false), {answer: index} lets a held back request answer.
 */
const fs = require("fs");

const source = fs.readFileSync(process.argv[2], "utf8");
const scenario = JSON.parse(fs.readFileSync(0, "utf8"));
const seen = {
  debounced: [],
  dynamic_content: {},
  registered: [],
  requests: [],
  states: [],
};
const pending = [];
const held = [];

class Interaction {
  constructor(el) {
    this.el = el;
  }
  debounced(fn, delay) {
    seen.debounced.push([fn.name, delay]);
    return () => {
      // A new call replaces the one that still waits.
      pending.length = 0;
      pending.push(() => fn.call(this));
    };
  }
  waitFor(promise) {
    return promise;
  }
  setup() {}
  async willStart() {}
  start() {}
}

const registry = {
  category: (category) => ({
    add: (key, value) => seen.registered.push([category, key, value.name]),
  }),
};

class Node {
  constructor({classes = "", text = ""} = {}) {
    this.classes = new Set(classes.split(" "));
    this.textContent = text;
    this.classList = {
      toggle: (name, force) => this.classes[force ? "add" : "delete"](name),
    };
  }
  set innerHTML(value) {
    throw new Error(`innerHTML used: ${value}`);
  }
}

class Select {
  constructor({options}) {
    this.options = options.map((option) => ({
      hidden: false,
      disabled: false,
      ...option,
    }));
    if (!this.options.some((option) => option.selected)) {
      this.options[0].selected = true;
    }
  }
  get selectedOptions() {
    return this.options.filter((option) => option.selected);
  }
  get value() {
    return this.selectedOptions[0].value;
  }
  set value(value) {
    for (const option of this.options) {
      option.selected = option.value === value;
    }
  }
}

const fields = {};
for (const [name, field] of Object.entries(scenario.form.fields)) {
  fields[name] = field.options ? new Select(field) : {...field};
}
const nodes = {};
for (const [selector, node] of Object.entries(scenario.form.nodes)) {
  nodes[selector] = new Node(node);
}
// Two names of the one <output> of the form.
if (nodes[".o_hpe_balance output"]) {
  nodes.output = nodes[".o_hpe_balance output"];
}
const form = {
  dataset: scenario.form.dataset,
  elements: {namedItem: (name) => fields[name] || null},
  querySelector(selector) {
    if (!(selector in nodes)) {
      throw new Error(`Not in the page: ${selector}`);
    }
    return nodes[selector];
  },
};

class FormData {
  constructor(...args) {
    if (args.length) {
      throw new Error("The whole form must not be read.");
    }
    this.fields = {};
  }
  append(name, value) {
    this.fields[name] = String(value);
  }
}

function answer(index) {
  const responses = scenario.responses;
  const response = responses[Math.min(index, responses.length - 1)];
  if (response.network_error) {
    throw new TypeError("Failed to fetch");
  }
  return {
    type: response.type || "basic",
    status: response.status === undefined ? 200 : response.status,
    json: async () => JSON.parse(response.body),
  };
}

async function fetch(url, {body, ...options}) {
  const index = seen.requests.length;
  seen.requests.push({url, options, fields: body.fields});
  if (scenario.hold) {
    await new Promise((resolve) => {
      held[index] = resolve;
    });
  }
  return answer(index);
}

const browser = {
  Interaction,
  registry,
  FormData,
  fetch,
  odoo: {csrf_token: scenario.csrf_token},
};

// The two imports are given as parameters; nothing else of the file is changed.
const code = source.replace(/^import .*;$/gm, "").replace(/^export class/m, "class");
const Preview = new Function(
  ...Object.keys(browser),
  `${code}\nreturn HpeTimeOffPreview;`
)(...Object.values(browser));

const settle = () => new Promise((resolve) => setImmediate(resolve));

function snapshot() {
  const state = {
    visible: {},
    text: {},
    values: {},
    required: [],
    end_times: [],
    disabled: [],
  };
  for (const [selector, node] of Object.entries(nodes)) {
    state.visible[selector] = !node.classes.has("d-none");
    state.text[selector] = node.textContent;
  }
  for (const [name, field] of Object.entries(fields)) {
    state.values[name] = field.value;
    if (field.required) {
      state.required.push(name);
    }
    if (field.disabled) {
      state.disabled.push(name);
    }
  }
  if (fields.request_hour_to) {
    state.end_times = fields.request_hour_to.options
      .filter((option) => option.value && !option.hidden && !option.disabled)
      .map((option) => option.value);
  }
  state.first_days = ["request_date_from", "request_date_to", "half_day_date"]
    .filter((name) => fields[name])
    .map((name) => fields[name].min);
  seen.states.push(state);
}

async function main() {
  const preview = new Preview(form);
  seen.selector = Preview.selector;
  // Odoo's order when the page opens.
  preview.setup();
  await preview.willStart();
  preview.start();
  await settle();
  snapshot();
  const [[selector, directives]] = Object.entries(preview.dynamicContent);
  seen.dynamic_content[selector] = Object.keys(directives);
  for (const step of scenario.steps) {
    if (step.set) {
      for (const [name, value] of Object.entries(step.set)) {
        fields[name].value = value;
      }
      directives["t-on-change"].call(preview, {});
      if (step.wait !== false) {
        pending.splice(0).forEach((run) => run());
      }
    } else {
      held[step.answer]();
    }
    await settle();
    snapshot();
  }
  process.stdout.write(JSON.stringify(seen));
}

main().catch((error) => {
  process.stderr.write(String(error && error.stack));
  process.exitCode = 1;
});
