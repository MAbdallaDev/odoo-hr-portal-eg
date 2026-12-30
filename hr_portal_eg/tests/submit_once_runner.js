/**
 * Runs static/src/interactions/submit_once.js in Node with a stubbed form.
 *
 * usage: node submit_once_runner.js <path of submit_once.js>
 * stdin: a list of "submit" and "pageshow"
 * stdout: after every step [was the form sent, is the button disabled]
 * Called by test_submit_once.py.
 */
const fs = require("fs");

const source = fs.readFileSync(process.argv[2], "utf8");
const steps = JSON.parse(fs.readFileSync(0, "utf8"));

let disabled = false;
const button = {
  classList: {
    toggle(name, force) {
      if (name === "disabled") {
        disabled = force;
      }
    },
  },
};
class Interaction {
  constructor(el) {
    this.el = el;
  }
}
const registry = {category: () => ({add: () => null})};
const code = source.replace(/^import .*$/gm, "").replace(/^export /gm, "");
const SubmitOnce = new Function(
  "Interaction",
  "registry",
  `${code}; return HpeSubmitOnce;`
)(Interaction, registry);

const form = new SubmitOnce({querySelectorAll: () => [button]});
form.setup();
const seen = steps.map((step) => {
  let sent = step === "submit";
  if (step === "submit") {
    form.dynamicContent._root["t-on-submit"].call(form, {
      preventDefault() {
        sent = false;
      },
    });
  } else {
    form.dynamicContent._window["t-on-pageshow"]();
  }
  return [sent, disabled];
});
console.log(JSON.stringify(seen));
