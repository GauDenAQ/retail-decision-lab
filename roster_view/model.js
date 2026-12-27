"use strict";
function average(rows, day = -1) {
  if (!Number.isInteger(day) || day < -1 || day >= 20) throw new RangeError("day");
  return rows.map(cases => day >= 0 ? cases[day] : cases[0].map((cells, j) =>
    cells.map((_, k) => cases.reduce((sum, sample) => sum + sample[j][k], 0) / 20)));
}

// Weights are rational. Compare the integer numerators before rounding for display.
function ranking(rows, numerator, denominator) {
  if (![numerator,denominator].every(Number.isSafeInteger) || numerator < 0 ||
      numerator > denominator || denominator < 1 || denominator > 1000000)
    throw new RangeError("weight");
  const scores = [0,1,2].map(j =>
    rows.reduce((sum, cases, i) => sum + cases.reduce((n, day) => n + day[j][0], 0)
      * (i === 0 ? 4*numerator : denominator-numerator), 0));
  const peak = Math.max(...scores);
  return scores.map((n, j) => ({j, best:n === peak, value:n / (80*denominator),
    gap:(peak-n) / (80*denominator)}));
}

if (typeof module !== "undefined") module.exports = {average,ranking};
