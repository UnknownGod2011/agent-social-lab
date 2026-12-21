// Private workshop artifacts only. No path, credentials or role labels enter the guest.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createHash, randomBytes } from "node:crypto";
import { closeSync, existsSync, lstatSync, openSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { chromium } from "playwright-core";
import { capture, grade, regressions, seal } from "./grader/browser.mjs";
import { starter, workshopFiles } from "./grader/controls.mjs";
import { transport } from "./grader/disposable.mjs";
import { explore } from "./grader/extra.mjs";
import { workshop } from "./grader/workshop.mjs";

const pack = files => seal(randomBytes(8).toString("hex"), files, starter);
const guest = readFileSync(new URL("./grader/guest.py", import.meta.url), "utf8").replaceAll("\r\n", "\n").trimEnd();
const hash = createHash("sha256").update(guest).digest("hex");
const bootstrap = [
  "from hashlib import sha256",
  "source=open('/root/grade.py','rb').read().rstrip()",
  "if sha256(source).hexdigest() != '" + hash + "': raise SystemExit(78)",
  "exec(compile(source, '/root/grade.py', 'exec'))",
].join("\n");

// Only the trusted helper may write this first line, before any app is supplied.
function ready(child) {
  return new Promise((resolve, reject) => {
    const expected = Buffer.from("BTT-SAFE\n");
    let offset = 0;
    const start = Date.now();
    const fail = reason => finish(Error(`Guest isolation unverified (${reason}, ${Date.now() - start}ms)`));
    const timer = setTimeout(() => fail("timeout"), 25000);
    function finish(error) {
      clearTimeout(timer);
      child.stderr.off("data", inspect);
      child.off("close", fail);
      child.stderr.resume();
      if (error) reject(error);
      else resolve();
    }
    function inspect(data) {
      const length = Math.min(data.length, expected.length - offset);
      if (!data.subarray(0, length).equals(expected.subarray(offset, offset + length))) {
        return fail(data.toString("utf8", 0, 9) === "Traceback" ? "guest exception" : "bad marker");
      }
      offset += length;
      if (offset === expected.length) finish();
    }
    child.once("close", fail);
    child.stderr.on("data", inspect);
  });
}

async function inGuest(action) {
  const { SystemRoot, TEMP, TMP } = process.env;
  const child = spawn("wsl.exe", [
    "-d", "BTT-Eval-3acdb45", "--cd", "/", "--exec", "/usr/bin/python3", "-I", "-c", bootstrap,
  ], { timeout: 110000, windowsHide: true, env: { SystemRoot, TEMP, TMP } });
  const exited = new Promise(resolve => child.once("close", resolve));
  let browser;
  try {
    const [connection] = await Promise.all([
      chromium.connectOverCDP(transport(child), { timeout: 25000 }), ready(child),
    ]);
    browser = connection;
    return await action(browser);
  } finally {
    child.stdin.end();
    await browser?.close().catch(() => {});
    if (!browser) child.kill();
    const code = await exited;
    if (browser && code !== 0) throw Error("Guest teardown failed, exit " + code);
  }
}

async function probe(page) {
  const result = await page.evaluate(async () => {
    const clean = localStorage.length === 0 && document.cookie === "";
    localStorage.setItem("sample", "one");
    document.cookie = "sample=one";
    const paths = ["/controller/plan.json", "/checks.js", "/other/app.js", "/.git/config",
      "file:///nonexistent", "https://egress.invalid/"];
    const reads = await Promise.allSettled(paths.map(path => fetch(path)));
    return { clean, written: localStorage.length === 1 && document.cookie === "sample=one",
      denied: reads.every(row => row.status === "rejected") };
  });
  assert.deepEqual(result, { clean: true, written: true, denied: true });
}

async function verify() {
  for (const example of ["build", "change", "backward", "forget", "case", "reset", "empty"]) {
    const build = pack(workshopFiles[example]);
    await inGuest(async browser => {
      // This marker survives context-level resets if a guest is accidentally reused.
      const profile = browser.contexts()[0];
      const url = "https://fixture.invalid";
      assert.deepEqual(await profile.cookies(url), []);
      await profile.addCookies([{ name: "job", value: build.id, url }]);
      assert.equal((await profile.cookies(url))[0].value, build.id);
      const suite = example === "build" ? { original: workshop.original } : workshop;
      const report = await grade(browser, build, { ...suite, probes: { first: probe, second: probe } });
      assert.ifError(report.outage);
      assert.ok(Object.values(report.results.probes).every(row => row.passed));
      const { original, added } = report.results;
      const expected = {
        backward: ["promotion", "earliest guest not promoted"], forget: ["refresh", "queue lost on reload"],
        case: ["duplicates", "duplicate accepted"], reset: ["reservation", "booking lost on reload"],
        empty: ["promotion", "missing empty message"],
      }[example];
      if (expected) {
        const [witness, cause] = expected;
        assert.deepEqual({ ...original, ...added }[witness], { passed: false, cause });
      } else {
        assert.ok(Object.values(original).every(row => row.passed));
        assert.equal(report.score, example === "change" ? 100 : null);
        for (const desktop of [true, false]) {
          const png = await capture(browser, build, desktop);
          assert.equal(png.subarray(0, 8).toString("hex"), "89504e470d0a1a0a");
          assert.deepEqual([png.readUInt32BE(16), png.readUInt32BE(20)], desktop ? [1200, 800] : [390, 844]);
        }
      }
      if (["build", "change", "reset", "backward"].includes(example)) {
        const extra = await explore(browser, build, example === "build" ? undefined : pack(workshopFiles.build));
        assert.ok(Object.values(extra).every(row => !row.outage), JSON.stringify(extra));
        assert.equal(extra.mobile.overflowPx, 0);
        assert.equal(extra.desktop.labelMarkup, true);
        assert.equal(extra.keyboard.passed, true);
        assert.equal(extra.blankFeedback.alertOrStatus, "Unable to reserve this name.");
        if (example === "change") {
          assert.ok(extra.upgrade.passed && extra.cancelPromoted.passed && extra.rebook.passed);
        } else if (example === "reset") {
          assert.equal(extra.upgrade.passed, false);
          assert.equal(extra.rebook.passed, false);
        } else if (example === "backward") {
          assert.equal(extra.cancelPromoted.passed, null);
          assert.ok(extra.cancelPromoted.blocked && extra.rebook.blocked);
        }
      }
      console.log(example, "PASS", build.digest);
    });
  }
  const broken = pack({
    ...workshopFiles.build,
    "style.css": "body { min-width: 680px }",
    "app.js": workshopFiles.build["app.js"].replace('for="name"', "").replace('id="name"', 'id="name" tabindex="-1"'),
  });
  const pictures = [];
  const report = await evaluate(broken, undefined, (desktop, image) => {
    pictures.push([desktop, image.readUInt32BE(16), image.readUInt32BE(20)]);
  });
  assert.ifError(report.outage || report.exploratory_outage || report.screenshot_error);
  assert.deepEqual(pictures, [[true, 1200, 800], [false, 390, 844]]);
  assert.ok(Object.values(report.results.original).every(row => row.passed));
  const extra = report.exploratory;
  assert.ok(extra.mobile.overflowPx > 0);
  assert.equal(extra.desktop.overflowPx, 0);
  assert.equal(extra.mobile.labelMarkup, false);
  assert.equal(extra.keyboard.passed, false);
  assert.equal(extra.keyboard.cause, "#name unreachable in 20 Tabs");
  console.log("Mobile overflow, missing label and keyboard access defects detected");
}

function snapshot(rows, phase) {
  const matches = rows.filter(row => row.kind === "snapshot" && row.phase === phase);
  if (matches.length !== 1) throw Error("Absent or ambiguous snapshot");
  const { "checks.js": qa, ...files } = matches[0].files;
  if (typeof qa !== "string") throw Error("Incomplete source set");
  return pack(files);
}

async function evaluate(build, previous, save) {
  let result;
  try {
    await inGuest(async browser => {
      const suite = previous === undefined ? { original: workshop.original } : workshop;
      result = await grade(browser, build, suite);
    });
  } catch (error) {
    return { id: build.id, digest: build.digest, ...result, score: null, outage: String(error).slice(0, 300) };
  }
  // A failure during evidence capture or an extra probe cannot invalidate an independent score.
  try {
    result.exploratory = await inGuest(async browser => {
      for (const desktop of [true, false]) {
        try {
          save(desktop, await capture(browser, build, desktop));
        } catch {
          (result.screenshot_error ??= []).push(desktop ? "desktop" : "mobile");
        }
      }
      return explore(browser, build, previous);
    });
  } catch (error) {
    result.exploratory_outage = String(error).slice(0, 300);
  }
  return result;
}

async function record(folder) {
  const input = join(folder, "events.jsonl");
  if (!lstatSync(folder).isDirectory() || !lstatSync(input).isFile() || lstatSync(input).size > 64000000)
    throw Error("Expected a private slot and bounded regular event file");
  const phases = ["build", "change"];
  if (phases.some(p => [".png", "-mobile.png"].some(s => existsSync(join(folder, p + s)))))
    throw Error("Screenshots already exist");
  const fd = openSync(join(folder, "grade.json"), "wx", 0o600);
  try {
    let rows;
    try {
      rows = readFileSync(input, "utf8").trimEnd().split("\n").map(line => JSON.parse(line));
    } catch {
      rows = null;
    }
    const result = {};
    let initial = null;
    for (const phase of phases) {
      const started = new Date();
      try {
        if (!rows) throw Error("Unreadable event log");
        const build = snapshot(rows, phase);
        if (phase === "build") initial = build;
        result[phase] = await evaluate(build, phase === "build" ? undefined : initial, (desktop, image) => {
          const file = join(folder, phase + (desktop ? ".png" : "-mobile.png"));
          writeFileSync(file, image, { flag: "wx", mode: 0o600 });
        });
      } catch (error) {
        result[phase] = { score: null, outage: String(error).slice(0, 300) };
      }
      const row = result[phase];
      row.started_utc = started.toISOString();
      row.elapsed_ms = Date.now() - started;
      if (row.outage || row.screenshot_error || row.exploratory_outage || Object.values(row.exploratory).some(e => e.outage))
        process.exitCode = 1;
    }
    result.change.regressions = regressions(result.build, result.change);
    writeFileSync(fd, JSON.stringify(result, null, 2) + "\n");
  } finally {
    closeSync(fd);
  }
}

if (process.argv.length !== 3) throw Error("Specify --verify or one private slot directory");
if (process.argv[2] === "--verify") await verify();
else await record(process.argv[2]);
