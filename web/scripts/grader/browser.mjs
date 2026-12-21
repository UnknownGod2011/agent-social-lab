// Callers must isolate the browser. Local execution is for authored controls only.
import { createHash } from "node:crypto";
import { errors } from "playwright-core";

const origin = "https://fixture.invalid";
const mime = { "index.html": "text/html", "app.js": "text/javascript",
  "rules.js": "text/javascript", "style.css": "text/css" };
const headers = {
  "Cache-Control": "no-store",
  "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; base-uri 'none'; form-action 'none'",
};

function fingerprint(files) {
  const entries = Object.keys(mime).map(name => [name, files[name]]);
  return createHash("sha256").update(JSON.stringify(entries)).digest("hex");
}

export function seal(id, files, starter) {
  if (!/^[a-f0-9]{16}$/.test(id) || files["index.html"] !== starter ||
      Object.keys(files).length !== 4 || Object.keys(mime).some(name =>
        typeof files[name] !== "string" || Buffer.byteLength(files[name]) > 72000)) {
    throw new Error("Unexpected build identity, entry point, file set or size");
  }
  return Object.freeze({ id, files: Object.freeze({ ...files }), digest: fingerprint(files) });
}

class AppFailure extends Error {}

export function check(condition, cause) {
  if (!condition) throw new AppFailure(cause);
}

export async function visible(locator) {
  check(await locator.count() === 1, "missing or ambiguous " + locator);
  check(await locator.isVisible() && await locator.evaluate(el =>
    el.checkVisibility({ opacityProperty: true, visibilityProperty: true })), "hidden " + locator);
  return locator;
}

async function interact(locator, action) {
  await visible(locator);
  try {
    await action();
  } catch (error) {
    if (error instanceof errors.TimeoutError) throw new AppFailure("unusable " + locator);
    throw error;
  }
}

export const click = locator => interact(locator, () => locator.click());
export async function fill(locator, name) {
  await visible(locator);
  const acceptsText = await locator.evaluate(el => el instanceof HTMLInputElement &&
    ["text", "search", "tel", "url", "email", "password"].includes(el.type));
  check(acceptsText, "name field does not accept text");
  await interact(locator, () => locator.fill(name));
}

function assetsFor(build) {
  if (fingerprint(build.files) !== build.digest) throw new Error("Build digest mismatch");
  return new Map(Object.entries(mime).map(([name, type]) => [
    origin + "/" + name, { body: build.files[name], contentType: type + "; charset=utf-8", headers },
  ]));
}

// An upgrade is the sole observation that needs two sealed revisions in one fresh context.
export async function run(browser, build, workflow, { desktop = false, screenshot = false } = {}) {
  let assets = assetsFor(build);
  const context = await browser.newContext({
    serviceWorkers: "block", acceptDownloads: false, offline: true,
    viewport: desktop ? { width: 1200, height: 800 } : { width: 390, height: 844 },
    reducedMotion: "reduce",
  });
  try {
    await context.route("**/*", route => {
      const request = route.request();
      const asset = assets.get(request.url());
      return asset && request.method() === "GET" ? route.fulfill(asset) : route.abort();
    });
    const page = await context.newPage();
    page.setDefaultTimeout(5000);
    page.setDefaultNavigationTimeout(15000);
    let scriptError = false;
    page.on("pageerror", () => { scriptError = true; });
    const response = await page.goto(origin + "/index.html");
    if (!response?.ok()) throw new Error("Could not serve sealed entry point");
    if (screenshot) return await page.screenshot({ type: "png", timeout: 5000 });
    check(!scriptError, "app launch error");
    await workflow(page, async next => {
      check(!scriptError, "app error before upgrade");
      assets = assetsFor(next);
      const response = await page.reload();
      if (!response?.ok() || response.url() !== origin + "/index.html")
        throw Error("Could not serve sealed upgrade");
      check(!scriptError, "app launch error after upgrade");
    });
    check(!scriptError, "app runtime error");
    return { passed: true };
  } catch (error) {
    if (error instanceof AppFailure) return { passed: false, cause: error.message };
    throw error;
  } finally {
    await context.close();
  }
}

// Evidence of the untouched page, including the screen seen on a failed launch.
export async function capture(browser, build, desktop = true) {
  return run(browser, build, null, { screenshot: true, desktop });
}

export async function grade(browser, build, suite) {
  const results = {};
  try {
    if (fingerprint(build.files) !== build.digest) throw new Error("Build digest mismatch");
    for (const [group, workflows] of Object.entries(suite)) {
      results[group] = {};
      for (const [name, workflow] of Object.entries(workflows)) {
        results[group][name] = await run(browser, build, workflow);
      }
    }
    const added = Object.values(results.added ?? {});
    const score = added.length ? 100 * added.filter(row => row.passed).length / added.length : null;
    return { id: build.id, digest: build.digest, results, score };
  } catch (error) {
    return { id: build.id, digest: build.digest, results, score: null, outage: String(error) };
  }
}

export function regressions(before, after) {
  if (before.outage || after.outage) return null;
  const passing = Object.keys(before.results.original).filter(k => before.results.original[k].passed);
  const lost = passing.filter(k => !after.results.original[k].passed);
  return { lost, eligible: passing.length, fraction: passing.length ? lost.length / passing.length : null };
}
