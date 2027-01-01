/**
 * Runs static/src/interactions/attendance_punch.js in Node with a stubbed browser.
 *
 * usage: node attendance_punch_runner.js <path of attendance_punch.js>
 * stdin: one scenario as JSON; stdout: what the script did, as JSON.
 * Called by test_punch_script.py, which holds the scenarios and the assertions.
 */
const fs = require("fs");

const source = fs.readFileSync(process.argv[2], "utf8");
const scenario = JSON.parse(fs.readFileSync(0, "utf8"));
const seen = {
  before_click: 0,
  dialogs: 0,
  dynamic_content: {},
  focused: 0,
  geolocation: [],
  locked: [],
  registered: [],
  reloads: 0,
  requests: [],
  results: [],
};

class Interaction {
  constructor(el) {
    this.el = el;
  }
  locked(fn, useLoadingAnimation = false) {
    seen.locked.push([fn.name, useLoadingAnimation]);
    return fn.bind(this);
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

const result = {
  textContent: "",
  set className(value) {
    seen.results.push({text: this.textContent, classes: value});
  },
};

// The browser closes a dialog by itself: a button of its form sets returnValue,
// Escape leaves it as it was. scenario.answer: "check_out", "cancel" or "escape".
const dialog = {
  returnValue: "check_out",
  addEventListener(name, listener) {
    this.listener = name === "close" ? listener : undefined;
  },
  showModal() {
    seen.dialogs += 1;
    seen.position_before_answer = seen.geolocation.length;
    if (scenario.answer !== "escape") {
      this.returnValue = scenario.answer;
    }
    this.listener();
  },
};

const section = {
  querySelector(selector) {
    if (selector === ".o_hpe_confirm") {
      return scenario.answer ? dialog : null;
    }
    const message = selector.match(/^\.o_hpe_msg\[data-key="(\w+)"\]$/);
    if (message) {
      return {textContent: ` <${message[1]}> `};
    }
    return selector === ".o_hpe_result" ? result : null;
  },
};

const geolocation = {
  getCurrentPosition(resolve, reject, options) {
    seen.geolocation.push(options);
    if (scenario.position_error === undefined) {
      resolve(scenario.position);
    } else {
      reject({code: scenario.position_error});
    }
  },
};

class FormData {
  constructor() {
    this.fields = {};
  }
  append(name, value) {
    this.fields[name] = String(value);
  }
}

async function fetch(url, {body, ...options}) {
  seen.requests.push({url, options, fields: body.fields});
  if (scenario.network_error) {
    throw new TypeError("Failed to fetch");
  }
  return {json: async () => JSON.parse(scenario.response)};
}

const browser = {
  Interaction,
  registry,
  FormData,
  fetch,
  navigator: scenario.unsupported ? {} : {geolocation},
  odoo: {csrf_token: scenario.csrf_token},
  window: {
    isSecureContext: !scenario.insecure,
    location: {
      reload: () => {
        seen.reloads += 1;
      },
    },
  },
};

// The two imports are given as parameters; nothing else of the file is changed.
const code = source.replace(/^import .*;$/gm, "").replace(/^export class/m, "class");
const Punch = new Function(
  ...Object.keys(browser),
  `${code}\nreturn HpeAttendancePunch;`
)(...Object.values(browser));

async function main() {
  const punch = new Punch(section);
  seen.selector = Punch.selector;
  // Odoo's order when the page opens; nothing may read the position here.
  punch.setup();
  await punch.willStart();
  punch.start();
  for (const [selector, directives] of Object.entries(punch.dynamicContent)) {
    seen.dynamic_content[selector] = Object.keys(directives);
  }
  seen.before_click = seen.geolocation.length;
  await punch.dynamicContent[".o_hpe_punch"]["t-on-click"]({
    currentTarget: {
      dataset: {action: scenario.action},
      focus: () => {
        seen.focused += 1;
      },
    },
  });
  process.stdout.write(JSON.stringify(seen));
}

main().catch((error) => {
  process.stderr.write(String(error && error.stack));
  process.exitCode = 1;
});
