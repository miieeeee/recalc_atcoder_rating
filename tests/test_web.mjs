import assert from "node:assert/strict";
import {
  adjustLowRating,
  applyRecalculatedData,
  algorithmHistory,
  calculateRating,
  participationPenalty,
  recalculateHistory,
} from "../docs/rating.mjs";

assert.equal(Math.round(participationPenalty(1) * 1e9) / 1e9, 1200);
assert.equal(Math.round(adjustLowRating(0) * 1e6) / 1e6, Math.round((400 / Math.E) * 1e6) / 1e6);

// Actual old AtCoder history values.
assert.equal(calculateRating([3920]), 2720); // tourist, AGC004
assert.equal(calculateRating([2455]), 1255); // chokudai, ARC061
assert.equal(calculateRating([1423]), 257);  // anqooqie, SoundHound 2018

const fixture = [
  { IsRated: true, Division: 1, StartTime: "2025-01-01T00:00:00+09:00", Performance: 9999 },
  { IsRated: true, Division: 0, StartTime: "2025-11-01T21:00:00+09:00", Performance: 1200, NewRating: 147 },
  { IsRated: false, Division: 0, StartTime: "2025-02-01T00:00:00+09:00", Performance: 9999 },
];
assert.equal(algorithmHistory(fixture).length, 1);
const replayed = recalculateHistory(fixture);
assert.equal(replayed[0].RecalculatedRating, 147);
assert.equal(replayed[0].Difference, 0);
assert.equal(replayed[0].IsRecalculationPeriod, true);

const applied = applyRecalculatedData(fixture, [
  { c: "", r: 200, p: 1300, i: 1300 },
]);
assert.equal(applied[0].RecalculatedRating, 147);
assert.equal(applied[0].HasRecalculatedData, false);

console.log("Web rating tests passed");
