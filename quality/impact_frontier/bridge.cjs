"use strict";
// Native evaluator from the static app. Independent subprocesses so labels
// cannot be consulted during the pre-submission pass.
const fs = require("node:fs");
const solver = require("../../docs/impact/solver.js");
const input = JSON.parse(fs.readFileSync(0, "utf8"));
if (input.pass === "plan") {
  if ("truth" in input) throw new Error("labels supplied to proposal");
  process.stdout.write(JSON.stringify(input.budgets.map(b => solver.solveAll(input.case, b))));
} else if (input.pass === "score") {
  const results = {};
  for (const method of solver.methods) {
    results[method] = solver.score(input.case, input.truth, input.plans[method]);
  }
  process.stdout.write(JSON.stringify(results));
} else {
  throw new Error("bad phase");
}
