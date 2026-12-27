import test from "node:test";
import assert from "node:assert";
import { analyse, percentage, buildSessions } from "../js/attendance.js";

const c = (attended, conducted, scheduled) => ({ attended, conducted, scheduled });
test("levels", () => {
  assert.equal(analyse(c(7, 12, 16)).level, "danger");
  assert.match(analyse(c(28, 38, 49)).message, /next 2 classes/);
  assert.equal(analyse(c(32, 39, 48)).level, "warning");
  assert.equal(analyse(c(22, 22, 32)).level, "safe");
});
test("register matches totals", () => {
  assert.equal(buildSessions(c(7, 12, 16), [3, 6, 9]).filter((s) => s.present).length, 7);
  assert.equal(percentage(10, 12), 83);
});
