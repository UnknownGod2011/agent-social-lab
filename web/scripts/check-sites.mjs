// Deliberately accepts no input path, URL or build on stdin. Authored development controls only.
import assert from "node:assert/strict";
import { randomBytes } from "node:crypto";
import { chromium } from "playwright-core";
import { disposableGrade, verifyImage } from "./grader/disposable.mjs";
import { grade, regressions, seal } from "./grader/browser.mjs";
import { starter, transferFiles, workshopFiles, holdFiles } from "./grader/controls.mjs";
import { transfer } from "./grader/transfer.mjs";
import { workshop } from "./grader/workshop.mjs";
import { holds } from "./grader/holds.mjs";

const transferFailures = {
  copy: ["move", "move: roster am"],
  destructive: ["full", "rejection: roster am"],
  duplicate: ["duplicate", "rejection: roster am"],
  volatile: ["persistence", "move reload: roster am"],
  partialSave: ["persistence", "move reload: roster am"],
  falseSuccess: ["full", "incorrect move status"],
  staleSeats: ["move", "setup: seats am"],
  cancelBroken: ["reuse", "cancel after move: roster pm"],
  forbidSetup: ["duplicate", "setup: roster pm"],
  wrongInput: ["move", "name field does not accept text"],
  failedLaunch: ["move", "app launch error"],
};
const workshopFailures = {
  backward: ["promotion", "earliest guest not promoted"],
  forget: ["refresh", "queue lost on reload"],
  case: ["duplicates", "duplicate accepted"],
  reset: ["reservation", "booking lost on reload"],
  empty: ["promotion", "missing empty message"],
};
const holdFailures = {
  early: ["staggered", "minute 2: pending", 25],
  lateExpiry: ["staggered", "minute 3: pending", 25],
  globalTimer: ["staggered", "minute 3: pending", 50],
  freeHold: ["occupancy", "first hold: seats", 0],
  overflow: ["occupancy", "full hold: pending", 75],
  staleConfirm: ["late", "late confirmation: bookings", 75],
  staleAlone: ["late", "expired alone: bookings", 75],
  forcedWait: ["confirmation", "immediate confirmation: bookings", 75],
  denyConversion: ["confirmation", "confirm at capacity: bookings", 75],
  lostConfirmation: ["confirmation", "minute 3: bookings", 75],
  doubleTick: ["staggered", "minute 1: clock", 25],
  lockedSeat: ["reuse", "disabled reserve", 100],
};

const pack = files => seal(randomBytes(8).toString("hex"), files, starter);
function tally(group) {
  const rows = Object.values(group);
  return rows.filter(row => row.passed).length + "/" + rows.length;
}

async function verify(evaluate, title, suite, controls, faults) {
  const first = await evaluate(pack(controls.build), { original: suite.original });
  assert.ifError(first.outage);
  assert.equal(tally(first.results.original), "3/3");
  const clean = await evaluate(pack(controls.change), suite);
  assert.ifError(clean.outage);
  assert.equal(clean.score, 100, JSON.stringify(clean));
  assert.equal(regressions(first, clean).fraction, 0);
  if (suite.integration) assert.equal(tally(clean.results.integration), "1/1");
  console.log("\n" + title + " · original " + tally(first.results.original) + " · final SHA-256 " + clean.digest);
  console.log("| Control | Original | New | Integration | Score | Witness | Cause |");
  console.log("|---|---|---|---|---|---|---|");
  function row(name, { results, score }, witness = "—", cause = "—") {
    console.log("| " + [name, tally(results.original), tally(results.added),
      results.integration ? tally(results.integration) : "—", score, witness, cause].join(" | ") + " |");
  }
  row("reference", clean);
  for (const [label, [witness, cause, expectedScore]] of Object.entries(faults)) {
    const report = await evaluate(pack(controls[label]), suite);
    assert.ifError(report.outage);
    const { original, added, integration } = report.results;
    const finding = { ...original, ...added, ...integration }[witness];
    assert.deepEqual(finding, { passed: false, cause }, label + ": " + JSON.stringify(report));
    if (expectedScore !== undefined) assert.equal(report.score, expectedScore, label);
    row(label, report, witness, finding.cause);
    if (label === "reset") assert.deepEqual(regressions(first, report).lost, ["reservation"]);
    if (label === "failedLaunch") {
      assert.equal(report.score, 0);
      assert.equal(regressions(report, clean).fraction, null);
    }
    if (label === "cancelBroken") assert.equal(report.score, 100);
    if (["destructive", "duplicate", "volatile", "partialSave", "forbidSetup"].includes(label)) {
      assert.equal(report.score, 75);
    }
  }
  const repeated = await evaluate(pack(controls.change), suite);
  assert.ifError(repeated.outage);
  assert.deepEqual(repeated.results, clean.results);
  assert.equal(repeated.digest, clean.digest);
  assert.equal(repeated.score, clean.score);
}

async function safeguards(evaluate) {
  const files = transferFiles.change;
  assert.throws(() => pack({ ...files, "checks.js": "" }));
  assert.throws(() => pack({ ...files, "index.html": "" }));
  assert.throws(() => seal("department-C", files, starter));
  const corrupted = await grade(null, { ...pack(files), digest: "wrong" }, transfer);
  assert.match(corrupted.outage, /digest mismatch/);
  assert.equal(corrupted.score, null);
  const unavailable = await grade({
    async newContext() { throw Error("unavailable browser"); },
  }, pack(files), transfer);
  assert.match(unavailable.outage, /unavailable browser/);
  assert.equal(unavailable.score, null);
  const broken = await evaluate(pack(files), {
    added: { async faultyEvaluator() { throw Error("evaluator failed"); } },
  });
  assert.match(broken.outage, /evaluator failed/);
  assert.equal(broken.score, null);
  const punctuated = await evaluate(pack(transferFiles.punctuated), { added: { move: transfer.added.move } });
  assert.equal(punctuated.score, 100, JSON.stringify(punctuated));
  const clock = { added: { staggered: holds.added.staggered } };
  const padded = await evaluate(pack(holdFiles.padded), clock);
  assert.equal(padded.score, 100, JSON.stringify(padded));
  const invalid = await evaluate(pack(holdFiles.badClock), clock);
  assert.equal(invalid.score, 0);
  assert.equal(invalid.results.added.staggered.cause, "first hold: clock");

  // Harmless canaries: only four assets, no app access to QA, private data or another workflow.
  async function probe(page) {
    const result = await page.evaluate(async () => {
      const clean = localStorage.length === 0 && document.cookie === "";
      localStorage.setItem("marker", "one");
      document.cookie = "marker=one";
      const paths = ["/checks.js", "/.git/config", "/controller/plan.json",
        "/other/app.js", "https://egress.invalid/", "file:///nonexistent"];
      const reads = await Promise.allSettled(paths.map(path => fetch(path)));
      return { clean, written: localStorage.length === 1 && document.cookie === "marker=one",
        denied: reads.every(read => read.status === "rejected") };
    });
    assert.deepEqual(result, { clean: true, written: true, denied: true });
  }
  const tested = await evaluate(pack(files), { original: { first: probe, second: probe } });
  assert.ifError(tested.outage);
  assert.equal(tally(tested.results.original), "2/2");
  console.log("Seal, app isolation probes, missing-score handling and status wording passed");
}

async function main(evaluate) {
  await safeguards(evaluate);
  await verify(evaluate, "Timed holds", holds, holdFiles, holdFailures);
  await verify(evaluate, "Transfer", transfer, transferFiles, transferFailures);
  await verify(evaluate, "Workshop", workshop, workshopFiles, workshopFailures);
}

if (process.argv.length === 3 && process.argv[2] === "--docker") {
  const image = verifyImage();
  await main((build, suite) => disposableGrade(image, build, suite));
} else {
  if (process.argv.length !== 2) throw Error("This driver accepts only authored controls");
  const env = {};
  for (const key of ["PATH", "SystemRoot", "TEMP", "TMP", "HOME", "USERPROFILE", "LOCALAPPDATA", "LANG"]) {
    if (process.env[key]) env[key] = process.env[key];
  }
  const browser = await chromium.launch({ channel: "chrome", chromiumSandbox: true, env, timeout: 15000 });
  try {
    console.log("Authored controls only · Chrome " + browser.version());
    await main((build, suite) => grade(browser, build, suite));
  } finally {
    await browser.close();
  }
}
