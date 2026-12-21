// Exploratory observations only. Never included in the five waitlist workflows.
import { check, click, fill, run, visible } from "./browser.mjs";
import { workshop } from "./workshop.mjs";

async function seat(page, expected) {
  const confirmed = page.locator("#confirmed");
  check(await confirmed.count() === 1 && await confirmed.innerText() === expected, "unexpected booking");
  if (expected) await visible(confirmed);
  const seats = await visible(page.locator("#seats"));
  check(await seats.innerText() === (expected ? "0" : "1"), "unexpected capacity");
}

async function layout(page, observations) {
  Object.assign(observations, await page.evaluate(() => {
    const name = document.querySelector("#name");
    const labels = name?.labels && [...name.labels].some(el => el.innerText.trim());
    const referenced = name?.getAttribute("aria-labelledby")?.split(/\s+/)
      .some(id => document.getElementById(id)?.innerText.trim());
    return {
      width: innerWidth, height: innerHeight, overflowPx: Math.max(0, document.documentElement.scrollWidth - innerWidth),
      bodyTextLength: document.body.innerText.trim().length,
      h1Count: document.querySelectorAll("h1").length,
      navigationCount: document.querySelectorAll('nav,[role="navigation"]').length,
      namePresent: !!name, labelMarkup: name ? !!(labels || name.getAttribute("aria-label")?.trim() || referenced) : null,
    };
  }));
}

async function keyboard(page, observations) {
  observations.focus = {};
  async function tabTo(id) {
    const control = await visible(page.locator("#" + id));
    for (let i = 0; i <= 20; i++) {
      if (await control.evaluate(el => el === document.activeElement)) {
        observations.focus[id] = await control.evaluate(el => {
          const style = getComputedStyle(el);
          return { focusVisible: el.matches(":focus-visible"), outline: style.outline, shadow: style.boxShadow };
        });
        return;
      }
      if (i < 20) await page.keyboard.press("Tab");
    }
    check(false, "#" + id + " unreachable in 20 Tabs");
  }
  await tabTo("name");
  await page.keyboard.type("Lin");
  await tabTo("reserve");
  await page.keyboard.press("Enter");
  await seat(page, "Lin");
  await tabTo("cancel");
  await page.keyboard.press("Enter");
  await seat(page, "");
}

async function feedback(page, observations) {
  await fill(page.locator("#name"), "   ");
  const before = await page.locator("body").innerText();
  const button = await visible(page.locator("#reserve"));
  observations.buttonDisabled = await button.isDisabled();
  if (!observations.buttonDisabled) await click(button);
  observations.visibleTextChanged = before !== await page.locator("body").innerText();
  observations.fieldInvalid = await page.locator('#name:invalid, #name[aria-invalid="true"]').count() > 0;
  observations.alertOrStatus = await page.evaluate(() =>
    [...document.querySelectorAll('[role="alert"],[role="status"],[aria-live]')]
      .filter(el => el.checkVisibility({ opacityProperty: true, visibilityProperty: true }))
      .map(el => el.innerText.trim()).filter(Boolean).join(" ").slice(0, 240));
  // This pass concerns seat occupancy. Feedback quality is a separate observation.
  await seat(page, "");
}

export async function explore(browser, build, previous = undefined) {
  const results = {};
  async function observe(name, probe, { start = build, setup, desktop = false } = {}) {
    const observations = {};
    let ready = !setup;
    try {
      const result = await run(browser, start, async (page, upgrade) => {
        if (setup) await setup(page);
        ready = true;
        await probe(page, observations, upgrade);
      }, { desktop });
      results[name] = ready ? { ...observations, ...result } : { passed: null, blocked: result.cause };
      // A layout scan records facts. Its execution alone is not a quality pass.
      if (probe === layout) results[name] = result.passed ? observations : { blocked: result.cause };
    } catch (error) {
      results[name] = { ...observations, passed: null, outage: String(error).slice(0, 300) };
    }
  }
  await observe("desktop", layout, { desktop: true });
  await observe("mobile", layout);
  await observe("keyboard", keyboard);
  await observe("blankFeedback", feedback);
  if (previous !== undefined) {
    async function cancelPromoted(page) {
      await click(page.locator("#cancel"));
      await seat(page, "");
      check(await page.locator("ol#waiting").count() === 1 &&
        await page.locator("ol#waiting li").count() === 0, "unexpected waiting guests after cancellation");
    }
    await observe("cancelPromoted", cancelPromoted, { setup: workshop.added.promotion });
    await observe("rebook", async page => {
      await fill(page.locator("#name"), "Luca");
      await click(page.locator("#reserve"));
      await seat(page, "Luca");
      await page.reload();
      await seat(page, "Luca");
    }, { setup: async page => {
      await workshop.added.promotion(page);
      await cancelPromoted(page);
    } });
    if (!previous) results.upgrade = { passed: null, blocked: "no sealed initial build" };
    else await observe("upgrade", async (page, observations, upgrade) => {
      observations.beforeDigest = previous.digest;
      await upgrade(build);
      await seat(page, "Kiran");
    }, { start: previous, setup: workshop.original.reservation });
  }
  return results;
}
