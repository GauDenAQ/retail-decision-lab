"use strict";

// Execute only the repository's calculator and render functions. No DOM, fetch or browser.
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");
const folder = path.resolve(__dirname, "../../docs/stress");
const load = name => fs.readFileSync(path.join(folder, name), "utf8");
const app = new vm.Script(load("data.js") + "\n" + load("app.js") + "\n" +
  "({view, menu, extraPanel, serviceResult, serviceChoice, feeResult, data: RESEARCH})");
const api = app.runInNewContext(Object.create(null), {timeout: 3000});
const pages = {}, prices = {}, threshold = {};
for (const [study, menu] of Object.entries(api.menu)) {
  pages[study] = {};
  for (const [code, label] of Object.entries(menu[5])) {
    pages[study][code] = {
      label,
      html: api.view(study, code),
      extra: api.extraPanel(study, code)
    };
  }
}
for (const policy of ["fixed", "full"]) {
  prices[policy] = {};
  for (const bp of [0, 25, 100, 250, 500]) {
    prices[policy][bp] = api.feeResult(policy, String(bp));
  }
}
for (const [scene, info] of Object.entries(api.data.studies.P13.scenes)) {
  threshold[scene] = [];
  for (let target = 850; target <= 1000; ++target) {
    threshold[scene].push({
      method: api.serviceChoice(info.posthoc_frontier, target),
      html: api.serviceResult(scene, target),
    });
  }
}
process.stdout.write(JSON.stringify({pages, prices, threshold}));
