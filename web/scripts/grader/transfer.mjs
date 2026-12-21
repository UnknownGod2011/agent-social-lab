import { check, click, fill, visible } from "./browser.mjs";

async function book(page, session, name) {
  const section = page.locator("#" + session);
  await fill(section.locator("input.name"), name);
  await click(section.locator("button.book"));
}

async function action(page, session, name, control) {
  const guest = page.locator("span.guest").and(page.getByText(name, { exact: true }));
  const row = page.locator("#" + session + " ul.roster > li").filter({ has: guest });
  await click(row.locator("button." + control));
}

async function expectState(page, step, am, pm, counters = true) {
  for (const [id, names] of Object.entries({ am, pm })) {
    const section = await visible(page.locator("#" + id));
    const list = section.locator("ul.roster");
    check(await list.count() === 1, step + ": missing roster " + id);
    const rows = await list.locator(":scope > li").all();
    const guests = [];
    for (const row of rows) {
      const guest = await visible(row.locator("span.guest"));
      guests.push(await guest.innerText());
    }
    check(JSON.stringify(guests.sort()) === JSON.stringify([...names].sort()), step + ": roster " + id);
    if (counters) {
      const remaining = await visible(section.locator(".seats"));
      check(await remaining.innerText() === String(2 - names.length), step + ": seats " + id);
    }
  }
}

async function attempt(page, from, name, result, step, am, pm) {
  const status = page.locator("#status");
  const previous = await status.count() === 1 ? await status.innerText() : "";
  await action(page, from, name, "move");
  await expectState(page, step, am, pm);
  await visible(status);
  const text = (await status.innerText()).trim();
  const prefix = new RegExp("^" + result + "\\b.*[\\p{L}\\p{N}]", "isu");
  check(text !== previous && prefix.test(text), "incorrect move status");
}

async function reservation(page) {
  await expectState(page, "fresh", [], [], false);
  await book(page, "am", "Kai");
  await book(page, "pm", "Zara");
  await expectState(page, "booking", ["Kai"], ["Zara"], false);
  await page.reload();
  await expectState(page, "booking reload", ["Kai"], ["Zara"], false);
}

async function capacity(page) {
  for (const session of ["am", "pm"]) {
    for (const name of ["Eli", "Bo", "Rin"]) await book(page, session, name + session);
  }
  await expectState(page, "capacity", ["Eliam", "Boam"], ["Elipm", "Bopm"], false);
}

async function cancellation(page) {
  await book(page, "pm", "Uma");
  await book(page, "pm", "Kit");
  await expectState(page, "before cancel", [], ["Uma", "Kit"], false);
  await action(page, "pm", "Uma", "cancel");
  await expectState(page, "cancel", [], ["Kit"], false);
  await page.reload();
  await expectState(page, "cancel reload", [], ["Kit"], false);
}

async function move(page) {
  await book(page, "am", "Rae");
  await book(page, "am", "Jo");
  await book(page, "pm", "Lee");
  await expectState(page, "setup", ["Rae", "Jo"], ["Lee"]);
  await attempt(page, "am", "Jo", "Moved", "move", ["Rae"], ["Lee", "Jo"]);
}

async function rejection(page, full) {
  const destination = full ? ["Tina", "Jo"] : ["Ash"];
  await book(page, "am", "Ash");
  for (const name of destination) await book(page, "pm", name);
  await expectState(page, "setup", ["Ash"], destination);
  await attempt(page, "am", "Ash", "Rejected", "rejection", ["Ash"], destination);
  await page.reload();
  await expectState(page, "rejection reload", ["Ash"], destination);
}

async function persistence(page) {
  await book(page, "am", "Min");
  await book(page, "pm", "Zed");
  await book(page, "pm", "Dara");
  await expectState(page, "setup", ["Min"], ["Zed", "Dara"]);
  await attempt(page, "pm", "Dara", "Moved", "before reload", ["Min", "Dara"], ["Zed"]);
  await page.reload();
  await expectState(page, "move reload", ["Min", "Dara"], ["Zed"]);
}

async function reuse(page) {
  await book(page, "am", "Asha");
  await book(page, "pm", "Max");
  await expectState(page, "setup", ["Asha"], ["Max"]);
  await attempt(page, "am", "Asha", "Moved", "before reuse", [], ["Max", "Asha"]);
  await action(page, "pm", "Asha", "cancel");
  await expectState(page, "cancel after move", [], ["Max"]);
  await book(page, "pm", "Luz");
  await expectState(page, "rebook", [], ["Max", "Luz"]);
  await page.reload();
  await expectState(page, "reuse reload", [], ["Max", "Luz"]);
}

export const transfer = {
  original: { reservation, capacity, cancellation },
  added: { move, full: page => rejection(page, true), duplicate: page => rejection(page, false), persistence },
  integration: { reuse },
};
