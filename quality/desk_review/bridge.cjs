"use strict";
// A pipe for the Python test. It never opens a socket or writes a file.
const fs = require("node:fs");
const D = require("../../docs/desk/audit.js");
const row = JSON.parse(fs.readFileSync(0, "utf8"));
if (row.version === 1 && Object.hasOwn(row, "outcomes")) throw new Error("Unexpected labels");
if (row.version === 2 && !row.outcomes) throw new Error("Missing labels");
D.check(row.exercise, row.outcomes);
const events = {};
for (const method of Object.keys(row.exercise.plans)) {
  events[method] = D.compare(row.exercise, method);
}
process.stdout.write(JSON.stringify(events));
