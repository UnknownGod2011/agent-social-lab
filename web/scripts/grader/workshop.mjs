import { check, visible, click, fill } from './browser.mjs';

const guest = 'Kiran';
const first = 'Imani';
const second = 'Luca';

async function reserve(page, name) {
  await fill(page.locator('#name'), name);
  await click(page.locator('#reserve'));
}

async function seat(page, name, reason) {
  const confirmed = page.locator('#confirmed');
  check(await confirmed.count() === 1 && await confirmed.innerText() === name, reason);
  // An empty inline name has no bounding box, even on the correct reference.
  if (name) await visible(confirmed);
  const seats = await visible(page.locator('#seats'));
  check(await seats.innerText() === (name ? '0' : '1'), reason);
}

async function roster(page, name, waiting, reason) {
  await seat(page, name, reason);
  const list = page.locator('ol#waiting');
  check(await list.count() === 1, 'missing ordered queue');
  const items = list.locator('li');
  check(await items.count() === waiting.length, reason);
  if (waiting.length) await visible(list);
  for (const [index, expected] of waiting.entries()) {
    const item = await visible(items.nth(index));
    check(await item.innerText() === expected, reason);
  }
}

async function emptyMessage(page) {
  const message = page.locator('#empty');
  check(await message.isVisible(), 'missing empty message');
  await visible(message);
  check(Boolean((await message.innerText()).trim()), 'missing empty message');
}

async function book(page) {
  await seat(page, '', 'expected an empty workshop');
  await reserve(page, guest);
  await seat(page, guest, 'booking failed');
}

async function populate(page) {
  await book(page);
  await reserve(page, first);
  await roster(page, guest, [first], 'first queued guest');
  await reserve(page, second);
  await roster(page, guest, [first, second], 'queue order');
}

async function drain(page, reload) {
  await populate(page);
  if (reload) {
    await page.reload();
    await roster(page, guest, [first, second], 'queue lost on reload');
  }
  await click(page.locator('#cancel'));
  await roster(page, first, [second], 'earliest guest not promoted');
  if (reload) {
    await page.reload();
    await roster(page, first, [second], 'promotion lost on reload');
  }
  await click(page.locator('#cancel'));
  await roster(page, second, [], 'last promotion failed');
  await emptyMessage(page);
}

export const workshop = {
  original: {
    async reservation(page) {
      await book(page);
      await page.reload();
      await seat(page, guest, 'booking lost on reload');
    },
    async cancellation(page) {
      await book(page);
      await click(page.locator('#cancel'));
      await seat(page, '', 'cancellation failed');
      await page.reload();
      await seat(page, '', 'cancellation lost on reload');
    },
    async capacity(page) {
      await book(page);
      await reserve(page, first);
      await seat(page, guest, 'occupied seat changed');
    },
  },
  added: {
    async queue(page) {
      await populate(page);
      check(await page.locator('#name').inputValue() === '', 'input not cleared');
      check(!await page.locator('#empty').isVisible(), 'stale empty message');
    },
    async promotion(page) {
      await drain(page, false);
    },
    async refresh(page) {
      await drain(page, true);
    },
    async duplicates(page) {
      await populate(page);
      for (const name of [' kIrAn ', ' IMANI ']) {
        await reserve(page, name);
        await roster(page, guest, [first, second], 'duplicate accepted');
      }
    },
    async empty(page) {
      await emptyMessage(page);
      await reserve(page, '   ');
      await roster(page, '', [], 'blank booking accepted');
      await populate(page);
      await reserve(page, '  ');
      await roster(page, guest, [first, second], 'blank queued guest');
    },
  },
};
