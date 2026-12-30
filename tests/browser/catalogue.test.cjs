// Exercise the generated site in installed Chrome. All requests stay inside the test.
const assert = require('node:assert/strict');
const path = require('node:path');
const {before, after, test} = require('node:test');
const {chromium} = require('playwright-core');
const fragments = require('../../data/fragments.json');
const mpo = require('../../data/mpo.json');
const picks = require('../../data/discoveries.json');
const updates = require('../../data/catalogue-updates.json');

const base = 'https://catalogue.test/';
const reports = [...fragments, ...mpo.matches]
  .filter(r => r.status === 'identified' && r.confidence === 'high' && !r.known_from)
  .sort((a, b) => b.identified_on.localeCompare(a.identified_on) || a.order - b.order);
const published = reports.filter(r => !r.passage_of);
const passages = reports.filter(r => r.passage_of);
const ids = published.map(r => r.id);
const holding = r => r.institution || mpo.institution;
const stockholm = published.filter(r => holding(r) === mpo.institution);
let browser;
before(async () => { browser = await chromium.launch({channel: 'chrome'}); });
after(async () => { await browser?.close(); });

async function catalogue(t) {
  const page = await browser.newPage({viewport: {width: 1280, height: 850}});
  page.setDefaultTimeout(5000);
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  t.after(async () => {
    await page.context().close();
    assert.deepEqual(errors, []);
  });
  // Context routing also intercepts the first navigation in a newly opened tab.
  await page.context().route('**/*', route => {
    const request = route.request();
    const url = new URL(request.url());
    if (request.resourceType() === 'image') {
      const w = url.pathname.includes('/600,/') ? 600 : 240;
      return route.fulfill({contentType: 'image/svg+xml',
        body: `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${w * 1.5}"/>`});
    }
    if (request.resourceType() !== 'document') return route.abort();
    if (url.origin !== new URL(base).origin) {
      return route.fulfill({contentType: 'text/html', body: 'External record'});
    }
    const file = path.basename(url.pathname) || 'index.html';
    return route.fulfill({path: path.join(__dirname, '../../docs', file)});
  });
  await page.goto(base);
  return page;
}

const rowIds = page => page.locator('tr[data-id]:visible').evaluateAll(rows => rows.map(r => r.dataset.id));
const params = page => new URL(page.url()).searchParams;
const view = (page, name) => page.locator(`button[data-view="${name}"]`).click();

test('browse by work and holding, expand by keyboard, reload and go back', async t => {
  const page = await catalogue(t);
  assert.deepEqual(await rowIds(page), ids);
  assert.equal(await page.locator('#views [aria-pressed=true]').textContent(), 'Date identified');
  assert.ok(await page.locator('#clear').isDisabled());
  const works = await page.locator('tr[data-work]').evaluateAll(rows => rows.map(r => r.dataset.work));
  await view(page, 'work');
  const group = page.locator('.group button').first();
  const title = await group.locator('b').textContent();
  const members = ids.filter((_, i) => works[i] === title);
  assert.ok(members.length > 1);
  await group.locator('img').hover();
  await page.locator('.enlargement img').waitFor();
  await page.keyboard.press('Escape');
  await group.press('Enter');
  assert.equal(await group.getAttribute('aria-expanded'), 'true');
  assert.equal(params(page).get('open'), title);
  const expanded = () => page.locator('tr.member:visible').evaluateAll(rows => rows.map(r => r.dataset.id));
  assert.deepEqual(await expanded(), members);
  await page.reload();
  assert.deepEqual(await expanded(), members);
  const detail = page.locator('tr.member:visible details').first();
  await detail.locator('summary').press('Enter');
  assert.ok(await detail.locator('.cat').isVisible());

  await view(page, 'holding');
  assert.equal(await page.locator('.group').count(), new Set(published.map(holding)).size);
  assert.equal(params(page).get('open'), null);
  await page.locator('.group button').filter({has: page.getByText(mpo.institution, {exact: true})}).click();
  assert.deepEqual(await rowIds(page), stockholm.map(r => r.id));
  await page.goBack();
  assert.deepEqual(await rowIds(page), []);
  await page.goBack();
  assert.deepEqual(await expanded(), members);
});

test('filter, sort, share, restore and reset a catalogue view', async t => {
  const page = await catalogue(t);
  await page.selectOption('#holding', mpo.institution);
  const counts = () => page.locator('#kind button').evaluateAll(buttons =>
    Object.fromEntries(buttons.map(b => [b.dataset.kind, Number(b.querySelector('span').textContent)])));
  const initial = await counts();
  assert.equal(initial[''], stockholm.length);
  const kind = stockholm.find(r => r.id.startsWith('MPO-')).kind;
  const matches = stockholm.filter(r => r.kind === kind);
  assert.equal(initial[kind], matches.length);
  const subset = matches.filter(r => r.id.startsWith('MPO-'));
  await page.locator(`#kind [data-kind="${kind}"]`).click();
  assert.deepEqual(await counts(), initial);
  await page.fill('#q', 'MPO');
  await page.locator('th[data-sort-key=fragment] button').click();
  const sorted = await rowIds(page);
  assert.deepEqual(new Set(sorted), new Set(subset.map(r => r.id)));
  const shelves = await page.locator('tr[data-id] .shelf').evaluateAll(links =>
    links.map(a => a.textContent.toLowerCase()));
  assert.deepEqual(shelves, [...shelves].sort());
  const saved = page.url();
  assert.equal(params(page).get('sort'), 'fragment');
  await page.evaluate(() => Object.defineProperty(navigator, 'clipboard', {
    value: {writeText: async value => { window.copied = value; }}
  }));
  await page.click('#copy');
  assert.equal(await page.evaluate(() => window.copied), saved);
  await page.reload();
  assert.deepEqual(await rowIds(page), sorted);
  assert.equal(await page.inputValue('#q'), 'MPO');
  await page.evaluate(() => Object.defineProperty(navigator, 'clipboard', {value: undefined}));
  const prompt = page.waitForEvent('dialog');
  const click = page.click('#copy');
  const dialog = await prompt;
  const fallback = dialog.defaultValue();
  await dialog.dismiss();
  await click;
  assert.equal(fallback, saved);
  await page.fill('#q', 'MPO 0' + subset[0].mpo);
  assert.deepEqual(await rowIds(page), [subset[0].id]);
  await page.locator(`#kind button:not([data-kind=""]):not([data-kind="${kind}"])`).first().click();
  assert.ok(await page.isVisible('#no-results'));
  await page.click('#clear');
  assert.deepEqual(await rowIds(page), ids);
  assert.equal(params(page).size, 0);
  await page.selectOption('#catalogue-status', 'updated');
  const updated = ids.filter(id => id in updates);
  assert.deepEqual(await rowIds(page), updated);
  await view(page, 'holding');
  assert.equal(await page.locator('tr[data-id]').count(), updated.length);
  await view(page, 'date');
  assert.deepEqual(await rowIds(page), updated);
});

test('preview follows mouse and keyboard, with thumbnail fallback on failure', async t => {
  const page = await catalogue(t);
  const thumbs = page.locator('td.thumb img[src*="/240,/"]');
  const popup = page.locator('.enlargement img');
  const thumb = thumbs.first();
  await thumb.scrollIntoViewIfNeeded();
  await thumb.evaluate(img => img.decode());
  await thumb.hover();
  await page.waitForFunction(() => document.querySelector('.enlargement img')?.naturalWidth === 600);
  const box = await popup.boundingBox();
  assert.ok(box.x >= 0 && box.y >= 0 && box.x + box.width <= 1280 && box.y + box.height <= 850);
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2, {steps: 4});
  assert.ok(await popup.isVisible());
  await page.keyboard.press('Escape');
  await popup.waitFor({state: 'detached'});

  const second = thumbs.nth(1);
  await second.scrollIntoViewIfNeeded();
  await second.evaluate(img => img.decode());
  const large = await second.evaluate(img => img.src.replace('/240,/', '/600,/'));
  await page.route(large, route => route.abort());
  const failed = page.waitForEvent('requestfailed', request => request.url() === large);
  await second.hover();
  await failed;
  assert.equal(await popup.evaluate(img => img.naturalWidth), 240);
  await page.mouse.move(1, 1);
  await popup.waitFor({state: 'detached'});

  const row = page.locator('tr[data-id]').first();
  await row.locator('summary').press('Shift+Tab');
  await popup.waitFor();
  const preview = await popup.boundingBox();
  const link = await row.locator('.report').boundingBox();
  assert.ok(preview.y + preview.height < link.y || preview.y > link.y + link.height);
  await page.keyboard.press('Tab');
  await popup.waitFor({state: 'detached'});
  await thumb.hover();
  await popup.waitFor();
  await page.mouse.wheel(0, 150);
  await popup.waitFor({state: 'detached'});
});

test('selected discoveries, mobile layout, report pages and external source tabs', async t => {
  const page = await catalogue(t);
  const cards = page.locator('a.discovery');
  const featured = Object.keys(picks).filter(id => ids.includes(id)).slice(0, 3);
  assert.deepEqual(await cards.evaluateAll(list => list.map(a => a.getAttribute('href'))),
    featured.map(id => id + '.html'));
  for (const mode of ['date', 'work', 'holding']) {
    await view(page, mode);
    for (const width of [320, 390, 760, 768, 1280]) {
      await page.setViewportSize({width, height: 850});
      const overflow = await page.locator('#catalogue .scroll').evaluate(el =>
        Math.max(document.documentElement.scrollWidth - innerWidth, el.scrollWidth - el.clientWidth));
      assert.ok(overflow <= 1, `${mode} at ${width}px overflows by ${overflow}px`);
    }
  }
  await page.click('#clear');
  await page.emulateMedia({media: 'print'});
  assert.ok(await page.locator('a.report').evaluateAll(links =>
    links.every(a => getComputedStyle(a).webkitLineClamp === 'none' || getComputedStyle(a).overflow !== 'hidden')));
  await page.emulateMedia({media: 'screen'});
  for (const prefix of ['MPO-', 'F-']) {
    const source = page.locator(`tr[data-id^="${prefix}"] a.source`).first();
    const href = await source.getAttribute('href');
    const original = page.url();
    const next = page.waitForEvent('popup');
    await source.click();
    const tab = await next;
    await tab.waitForLoadState('domcontentloaded');
    assert.equal(tab.url(), new URL(href).href);
    assert.ok(await tab.evaluate(() => window.opener === null));
    assert.equal(page.url(), original);
    await tab.close();
  }
  await page.setViewportSize({width: 390, height: 844});
  for (const id of featured) {
    await page.locator(`.discovery[href="${id}.html"]`).click();
    assert.equal(page.url(), base + id + '.html');
    await page.goBack();
  }
  await page.locator('td.thumb a').first().click();
  assert.equal(page.url(), base + ids[0] + '.html');
});

test('passage identifications have a separate searchable catalogue and report links', async t => {
  const page = await catalogue(t);
  const sample = passages[0];
  assert.equal(await page.locator('p.lede').evaluate(p => parseInt(p.textContent)), ids.length);
  await page.fill('#q', sample.id);
  assert.deepEqual(await rowIds(page), []);
  await page.locator('a[href="passages.html"]').click();
  assert.deepEqual(await rowIds(page), passages.map(r => r.id));
  assert.equal(await page.locator('#kind button span').first().textContent(), String(passages.length));
  assert.equal(await page.locator('.discovery').count(), 0);
  await view(page, 'work');
  await page.locator('.group button').filter({hasText: sample.passage_of}).click();
  assert.deepEqual(await rowIds(page), passages.filter(r => r.passage_of === sample.passage_of).map(r => r.id));
  await page.setViewportSize({width: 390, height: 844});
  await page.click('#clear');
  await page.fill('#q', sample.id);
  assert.deepEqual(await rowIds(page), [sample.id]);
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await page.locator('a.report:visible').click();
  assert.equal(page.url(), base + sample.id + '.html');
  assert.ok(await page.getByText('Passage identified', {exact: false}).first().isVisible());
  await page.locator('nav a[href="passages.html"]').click();
  await page.locator('nav a[href="index.html"]').click();
  assert.deepEqual(await rowIds(page), ids);
});
