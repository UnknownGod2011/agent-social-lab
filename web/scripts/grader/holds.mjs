import { check, click, fill, visible } from "./browser.mjs";

async function act(page, action, name, { blocked = false } = {}) {
  await fill(page.locator("input#name"), name);
  const button = await visible(page.locator("button#" + action));
  // An unavailable action can be disabled or refuse the attempt on click.
  if (await button.isEnabled()) await click(button);
  else check(blocked, "disabled " + action);
}

async function roster(page, step, id, expected) {
  const list = page.locator("ul#" + id);
  check(await list.count() === 1, step + ": missing " + id);
  const rows = await list.locator(":scope > li").all();
  const names = [];
  for (const row of rows) {
    await visible(row);
    names.push((await row.innerText()).trim());
  }
  check(JSON.stringify(names.sort()) === JSON.stringify([...expected].sort()), step + ": " + id);
}

async function integer(locator, expected, reason) {
  await visible(locator);
  const text = (await locator.innerText()).trim();
  check(/^\d+$/.test(text) && Number(text) === expected, reason);
}

async function state(page, step, booked, pending = [], minute) {
  await roster(page, step, "bookings", booked);
  if (minute !== undefined) {
    await roster(page, step, "pending", pending);
    await integer(page.locator("#minute"), minute, step + ": clock");
  }
  await integer(page.locator("#seats"), 3 - booked.length - pending.length, step + ": seats");
}

async function tick(page, minute, booked, pending) {
  await click(page.locator("button#advance"));
  await state(page, "minute " + minute, booked, pending, minute);
}

async function reservation(page) {
  await state(page, "fresh", []);
  await act(page, "reserve", "Noa");
  await state(page, "reserve", ["Noa"]);
}

async function capacity(page) {
  const group = ["Kim", "Tao", "Mei"];
  for (const name of group) await act(page, "reserve", name);
  await state(page, "full", group);
  await act(page, "reserve", "Dana", { blocked: true });
  await state(page, "fourth booking", group);
}

async function cancellation(page) {
  await act(page, "reserve", "Jo");
  await act(page, "reserve", "Bo");
  await state(page, "before cancel", ["Jo", "Bo"]);
  await act(page, "cancel", "Jo");
  await state(page, "cancel", ["Bo"]);
}

async function occupancy(page) {
  await act(page, "reserve", "Jan");
  await act(page, "hold", "Lee");
  await state(page, "first hold", ["Jan"], ["Lee"], 0);
  await act(page, "hold", "Sam");
  await state(page, "two holds", ["Jan"], ["Lee", "Sam"], 0);
  for (const action of ["reserve", "hold"]) {
    await act(page, action, "Ali", { blocked: true });
    await state(page, "full " + action, ["Jan"], ["Lee", "Sam"], 0);
  }
}

async function staggered(page) {
  const booked = ["Ana"];
  await act(page, "reserve", "Ana");
  await act(page, "hold", "Rio");
  await state(page, "first hold", booked, ["Rio"], 0);
  await tick(page, 1, booked, ["Rio"]);
  await act(page, "hold", "Dev");
  await state(page, "staggered hold", booked, ["Rio", "Dev"], 1);
  await tick(page, 2, booked, ["Rio", "Dev"]);
  await tick(page, 3, booked, ["Dev"]);
  await tick(page, 4, booked, []);
}

async function confirmation(page) {
  await act(page, "hold", "Eli");
  await state(page, "immediate hold", [], ["Eli"], 0);
  await act(page, "confirm", "Eli");
  await state(page, "immediate confirmation", ["Eli"], [], 0);
  await act(page, "hold", "Uma");
  await act(page, "hold", "Ray");
  await state(page, "before confirmation", ["Eli"], ["Uma", "Ray"], 0);
  for (const minute of [1, 2]) await tick(page, minute, ["Eli"], ["Uma", "Ray"]);
  // Converting an existing hold must work even with zero unallocated seats.
  await act(page, "confirm", "Ray");
  await state(page, "confirm at capacity", ["Eli", "Ray"], ["Uma"], 2);
  for (const minute of [3, 4, 5]) await tick(page, minute, ["Eli", "Ray"], []);
}

async function late(page) {
  // Check both an empty roster and an unrelated live hold, with spare capacity.
  await act(page, "hold", "Lou");
  await state(page, "lone hold", [], ["Lou"], 0);
  for (const minute of [1, 2]) await tick(page, minute, [], ["Lou"]);
  await tick(page, 3, [], []);
  await act(page, "confirm", "Lou", { blocked: true });
  await state(page, "expired alone", [], [], 3);

  await act(page, "hold", "Jin");
  await state(page, "pending", [], ["Jin"], 3);
  for (const minute of [4, 5]) await tick(page, minute, [], ["Jin"]);
  await act(page, "hold", "Mae");
  await state(page, "second guest", [], ["Jin", "Mae"], 5);
  await tick(page, 6, [], ["Mae"]);
  await act(page, "confirm", "Jin", { blocked: true });
  await state(page, "late confirmation", [], ["Mae"], 6);
  await act(page, "confirm", "Mae");
  await state(page, "valid confirmation", ["Mae"], [], 6);
}

async function reuse(page) {
  const booked = ["Liv", "Kai"];
  for (const name of booked) await act(page, "reserve", name);
  await act(page, "hold", "Sol");
  await state(page, "last seat", booked, ["Sol"], 0);
  for (const minute of [1, 2]) await tick(page, minute, booked, ["Sol"]);
  await tick(page, 3, booked, []);
  await act(page, "reserve", "Ren");
  await state(page, "reuse", [...booked, "Ren"], [], 3);
}

export const holds = {
  original: { reservation, capacity, cancellation },
  added: { occupancy, staggered, confirmation, late },
  integration: { reuse },
};
