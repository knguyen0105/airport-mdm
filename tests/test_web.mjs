/* Console rendering tests.
 *
 * web/app.js is plain script-scope JavaScript, so running it inside a `vm`
 * context puts every top-level function on that context and lets each view be
 * called directly. The DOM below is the smallest shim that satisfies what the
 * app actually uses, and the API responses are real payloads captured from a
 * running server, so a change to a server payload shape breaks these tests
 * rather than silently breaking the console.
 *
 * Run with:  node tests/test_web.mjs
 */

import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const APP = fs.readFileSync(path.join(ROOT, 'web', 'app.js'), 'utf8')
  // `const` bindings live in the script scope rather than on the vm context,
  // so the script is asked to hand the ones under test back out.
  + '\n;globalThis.__exports = { state, store, $ };\n';
const RAW_FIXTURES = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'tests', 'fixtures', 'api.json'), 'utf8'));

/** Query parameter order and defaulted values must not decide a fixture hit. */
function normalizeRoute(route) {
  const [pathPart, queryPart] = route.split('?');
  const params = [...new URLSearchParams(queryPart || '')]
    .filter(([key, value]) => value !== '' && !(key === 'offset' && value === '0'))
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([key, value]) => `${key}=${value}`);
  return pathPart + (params.length ? '?' + params.join('&') : '');
}

const FIXTURES = RAW_FIXTURES;
const FIXTURE_INDEX = new Map(
  Object.entries(RAW_FIXTURES).map(([route, body]) => [normalizeRoute(route), body]));

/* ----------------------------------------------------------- minimal DOM */

class FakeNode {
  constructor(tag) {
    this.tagName = String(tag).toUpperCase();
    this.children = [];
    this.attributes = {};
    this.listeners = {};
    this.className = '';
    this.dataset = {};
    this.style = {};
    this.value = '';
    this.hidden = false;
    this.disabled = false;
    this.parentNode = null;
    this._text = null;
    this.classList = {
      toggle: (name, force) => {
        const set = new Set(this.className.split(' ').filter(Boolean));
        const on = force === undefined ? !set.has(name) : force;
        if (on) set.add(name); else set.delete(name);
        this.className = [...set].join(' ');
        return on;
      },
      add: (name) => this.classList.toggle(name, true),
      remove: (name) => this.classList.toggle(name, false),
      contains: (name) => this.className.split(' ').includes(name),
    };
  }

  appendChild(child) { child.parentNode = this; this.children.push(child); return child; }
  replaceChildren(...kids) { this.children = []; kids.forEach((k) => this.appendChild(k)); }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  getAttribute(name) { return name in this.attributes ? this.attributes[name] : null; }
  removeAttribute(name) { delete this.attributes[name]; }
  addEventListener(type, fn) { (this.listeners[type] ||= []).push(fn); }
  removeEventListener() { /* nothing observes removal in these tests */ }
  select() { /* input.select() */ }
  focus() { /* focus is not observable here */ }
  scrollIntoView() { /* not observable */ }
  closest() { return null; }
  querySelector() { return null; }
  querySelectorAll() { return []; }

  fire(type, event = {}) {
    (this.listeners[type] || []).forEach((fn) => fn({
      preventDefault() {}, stopPropagation() {}, target: this, currentTarget: this, ...event,
    }));
  }

  get textContent() {
    if (this._text !== null) return this._text;
    return this.children.map((c) => c.textContent).join('');
  }

  set textContent(value) { this._text = String(value); this.children = []; }

  /** Depth-first walk, used by the assertions below. */
  * walk() {
    yield this;
    for (const child of this.children) yield* child.walk();
  }

  find(predicate) {
    for (const node of this.walk()) if (predicate(node)) return node;
    return null;
  }

  findAll(predicate) {
    return [...this.walk()].filter(predicate);
  }

  byTag(tag) { return this.findAll((n) => n.tagName === tag.toUpperCase()); }
  byClass(name) {
    return this.findAll((n) => n.className && n.className.split(' ').includes(name));
  }
}

class FakeText extends FakeNode {
  constructor(text) { super('#text'); this._text = String(text); }
}

function makeDocument() {
  const registry = new Map();
  const documentElement = new FakeNode('html');
  const doc = {
    documentElement,
    activeElement: new FakeNode('body'),
    createElement: (tag) => new FakeNode(tag),
    createTextNode: (text) => new FakeText(text),
    addEventListener() {},
    querySelector: (sel) => registry.get(sel) || null,
    querySelectorAll: () => [],
    register(sel, node) { registry.set(sel, node); return node; },
  };
  for (const id of ['#main', '#sidebar', '#nav-entities', '#nav-quality', '#nav-cr',
    '#search', '#search-results', '#search-hint', '#business-date', '#reset-date',
    '#theme-toggle', '#nav-toggle', '#toasts', '#modal', '#modal-backdrop']) {
    doc.register(id, new FakeNode('div'));
  }
  doc.querySelector('#modal-backdrop').hidden = true;
  return doc;
}

/* --------------------------------------------------------------- harness */

function loadApp() {
  const document = makeDocument();
  const calls = [];
  const context = {
    document,
    console,
    setTimeout,
    clearTimeout,
    URLSearchParams,
    Node: FakeNode,
    location: { hash: '#/overview' },
    navigator: { platform: 'TestPlatform' },
    localStorage: {
      store: new Map(),
      getItem(key) { return this.store.has(key) ? this.store.get(key) : null; },
      setItem(key, value) { this.store.set(key, value); },
    },
    window: { matchMedia: () => ({ matches: false }), addEventListener() {} },
    fetch: async (url) => {
      const route = normalizeRoute(url.replace(/^\/api/, ''));
      calls.push(route);
      if (!FIXTURE_INDEX.has(route)) {
        return { ok: false, status: 404, statusText: 'Not Found',
          json: async () => ({ error: `no fixture for ${route}` }) };
      }
      return { ok: true, status: 200, json: async () => FIXTURE_INDEX.get(route) };
    },
  };
  context.globalThis = context;
  vm.createContext(context);
  vm.runInContext(APP, context, { filename: 'app.js' });
  Object.assign(context, context.__exports);
  return { app: context, document, calls };
}

/** boot() is async and fires on load; wait for the model fetch to settle. */
async function ready(harness) {
  for (let i = 0; i < 40 && !harness.app.state.model; i += 1) {
    await new Promise((resolve) => setTimeout(resolve, 5));
  }
  assert.ok(harness.app.state.model, 'the model should load during boot');
  return harness;
}

const STAND_ID = Object.keys(FIXTURES)
  .find((key) => key.startsWith('/entities/aircraft_stand/'))
  .split('/').pop();

/* ----------------------------------------------------------------- tests */

test('boot loads the model and builds the entity navigation', async () => {
  const harness = await ready(loadApp());
  const nav = harness.document.querySelector('#nav-entities');
  const links = nav.byTag('a');
  assert.equal(links.length, harness.app.state.model.entities.length);
  assert.ok(links.some((a) => a.getAttribute('href') === '#/e/aircraft_stand'));
  // Every subject area gets a heading.
  assert.equal(nav.byTag('h2').length, harness.app.state.model.subject_areas.length);
});

test('overview renders the totals and one card per subject area', async () => {
  const harness = await ready(loadApp());
  const page = await harness.app.viewOverview();
  const text = page.textContent;
  const totals = FIXTURES['/overview'].totals;

  assert.match(text, /Reference data overview/);
  assert.ok(page.byClass('stat').length >= 6, 'six headline figures');
  assert.match(text, new RegExp(String(totals.entities)));
  assert.match(text, new RegExp(totals.records.toLocaleString()));
  assert.equal(page.byClass('card').length, FIXTURES['/overview'].subject_areas.length);
  // The gate banner states the outcome rather than leaving it implied.
  assert.match(text, totals.errors ? /blocks? publication/ : /passes the quality gate/);
});

test('entity list renders a sortable header and one row per record', async () => {
  const harness = await ready(loadApp());
  const params = new URLSearchParams('sort=designator&dir=asc');
  harness.app.state.pageSize = 5;
  const page = await harness.app.viewEntity('aircraft_stand', params);
  const data = FIXTURES['/entities/aircraft_stand?limit=5&sort=designator&dir=asc'];

  const bodyRows = page.byTag('tbody')[0].byTag('tr');
  assert.equal(bodyRows.length, data.records.length);
  assert.ok(bodyRows.every((row) => row.className.includes('clickable')),
    'rows navigate to the record');

  const headers = page.byTag('th');
  assert.ok(headers.length > 0);
  const sorted = headers.find((th) => th.getAttribute('aria-sort') === 'ascending');
  assert.ok(sorted, 'the sorted column is announced to assistive technology');
  assert.match(sorted.textContent, /Designator/);

  // Governance posture and pagination are both visible without interaction.
  assert.match(page.textContent, /GOVERNED/);
  assert.match(page.textContent, /Showing 1–5 of 38/);
});

test('list cells resolve references to labels, never identifiers', async () => {
  const harness = await ready(loadApp());
  harness.app.state.pageSize = 5;
  const page = await harness.app.viewEntity(
    'aircraft_stand', new URLSearchParams('sort=designator&dir=asc'));
  const text = page.textContent;
  assert.match(text, /VVNB \/ APRON_T1/, 'the apron shows as its natural key path');
  assert.ok(!/[0-9a-f]{8}-[0-9a-f]{4}-/.test(text), 'no UUID leaks into the table');

  const link = page.byTag('a').find((a) => (a.getAttribute('href') || '').startsWith('#/e/apron/'));
  assert.ok(link, 'a reference is a link through to its target record');
});

test('record page renders every tab and the governance panel', async () => {
  const harness = await ready(loadApp());
  const page = await harness.app.viewRecord('aircraft_stand', STAND_ID);
  const detail = FIXTURES[`/entities/aircraft_stand/${STAND_ID}`];

  const tabs = page.byClass('tabs')[0].byTag('button');
  assert.deepEqual(tabs.map((b) => b.dataset.tab),
    ['attributes', 'versions', 'quality', 'references', 'crosswalk', 'audit']);
  assert.equal(tabs[0].getAttribute('aria-selected'), 'true');

  // Attributes open by default, showing the business term and its definition.
  const terms = page.byClass('deflist')[0].byTag('dt');
  assert.equal(terms.length, detail.columns.length);
  assert.match(terms[0].textContent, new RegExp(detail.columns[0].label));
  assert.match(terms[0].textContent, new RegExp(detail.columns[0].definition.slice(0, 24)
    .replace(/[.*+?^${}()|[\]\\]/g, '\\$&')));

  assert.match(page.textContent, /Governance/);
  assert.match(page.textContent, /Accountable steward/);
  assert.match(page.textContent, /Business validity/);
});

test('switching to the version history tab shows the bitemporal window', async () => {
  const harness = await ready(loadApp());
  const page = await harness.app.viewRecord('aircraft_stand', STAND_ID);
  const versionsTab = page.byClass('tabs')[0].byTag('button')
    .find((b) => b.dataset.tab === 'versions');
  versionsTab.fire('click');

  assert.equal(versionsTab.getAttribute('aria-selected'), 'true');
  const timeline = page.byClass('timeline')[0];
  assert.ok(timeline, 'the timeline replaces the attribute list');
  assert.equal(timeline.byClass('tl').length,
    FIXTURES[`/entities/aircraft_stand/${STAND_ID}`].versions.length);
  assert.match(timeline.textContent, /recorded 20/);
  assert.match(timeline.textContent, /live/);
});

test('quality view surfaces the gate outcome, scorecard and findings', async () => {
  const harness = await ready(loadApp());
  const page = await harness.app.viewQuality(new URLSearchParams());
  const data = FIXTURES['/quality'];

  assert.match(page.textContent, data.passed ? /gate passing/ : /gate blocked/);
  const scoreRows = page.byTag('tbody')[0].byTag('tr');
  assert.equal(scoreRows.length, data.scorecard.length);
  assert.equal(page.byClass('finding').length, Math.min(400, data.findings.length));
});

test('quality findings can be filtered down to one severity', async () => {
  const harness = await ready(loadApp());
  const page = await harness.app.viewQuality(new URLSearchParams('severity=WARNING'));
  const expected = FIXTURES['/quality'].findings.filter((f) => f.severity === 'WARNING');
  assert.equal(page.byClass('finding').length, expected.length);
  assert.ok(!page.byClass('finding').some((node) => /\bERROR\b/.test(node.textContent)));
});

test('glossary lists every term and narrows on search', async () => {
  const harness = await ready(loadApp());
  const all = await harness.app.viewGlossary(new URLSearchParams());
  const total = FIXTURES['/glossary'].terms.length;
  assert.equal(all.byClass('term').length, Math.min(600, total));

  const filtered = await harness.app.viewGlossary(new URLSearchParams('q=runway'));
  const hits = filtered.byClass('term').length;
  assert.ok(hits > 0 && hits < total, 'search narrows the list without emptying it');
  assert.match(filtered.textContent, /runway/i);
});

test('change request table offers a decision only while a request is open', async () => {
  const harness = await ready(loadApp());
  const page = await harness.app.viewChangeRequests();
  const requests = FIXTURES['/change-requests'].change_requests;
  const rows = page.byTag('tbody')[0].byTag('tr');
  assert.equal(rows.length, requests.length);

  const approveButtons = page.byTag('button').filter((b) => b.textContent === 'Approve');
  assert.equal(approveButtons.length,
    requests.filter((cr) => cr.state === 'SUBMITTED').length);
});

test('audit view lists journal entries newest first', async () => {
  const harness = await ready(loadApp());
  const page = await harness.app.viewAudit();
  const events = FIXTURES['/audit?limit=300'].events;
  assert.equal(page.byTag('tbody')[0].byTag('tr').length, events.length);
  assert.match(page.textContent, /Append-only/);
});

test('model view lists the entities and the standards register', async () => {
  const harness = await ready(loadApp());
  const page = await harness.app.viewModel();
  const model = FIXTURES['/model'];
  const tables = page.byTag('tbody');
  assert.equal(tables[0].byTag('tr').length, model.entities.length);
  assert.equal(tables[1].byTag('tr').length, model.standards.length);
});

test('values render by type, and a missing value is explicit', async () => {
  const { app } = loadApp();
  const bool = { name: 'x', boolean: true };
  assert.equal(app.formatValue(bool, 1).textContent, 'Yes');
  assert.equal(app.formatValue(bool, 0).textContent, 'No');
  assert.equal(app.formatValue({ name: 'x' }, null).textContent, '—');
  assert.equal(app.formatValue({ name: 'x' }, '').textContent, '—');
  assert.equal(
    app.formatValue({ name: 'w', numeric: true, uom: 'MTR' }, 35.8).textContent, '35.8 m');
  assert.equal(
    app.formatValue({ name: 'n', numeric: true }, 1234).textContent, '1,234');
});

test('markup in a stored value renders as text, not as markup', async () => {
  const { app } = loadApp();
  const node = app.formatValue({ name: 'name' }, '<img src=x onerror=alert(1)>');
  assert.equal(node.tagName, '#TEXT');
  assert.equal(node.textContent, '<img src=x onerror=alert(1)>');
});

test('list state round-trips through the URL hash', async () => {
  const { app } = loadApp();
  app.location.hash = '#/e/aircraft_stand?q=B0&sort=designator&dir=desc&page=3';
  const route = app.parseHash();
  assert.equal(route.path.join('/'), 'e/aircraft_stand');
  assert.equal(route.params.get('q'), 'B0');
  assert.equal(route.params.get('page'), '3');

  app.setParams({ page: null, dir: 'asc' });
  assert.equal(app.location.hash, '#/e/aircraft_stand?q=B0&sort=designator&dir=asc');
});

test('relative time reports the right unit', async () => {
  const { app } = loadApp();
  const ago = (seconds) => app.relativeTime(new Date(Date.now() - seconds * 1000).toISOString());
  assert.equal(ago(10), 'just now');
  assert.equal(ago(120), '2 minutes ago');
  assert.equal(ago(3600 * 5), '5 hours ago');
  assert.equal(ago(86400 * 3), '3 days ago');
  assert.equal(ago(86400 * 400), '1 year ago');
  assert.equal(app.relativeTime(null), '—');
});

test('a failed request produces a retryable error state, not a blank page', async () => {
  const harness = await ready(loadApp());
  await assert.rejects(() => harness.app.viewEntity('does_not_exist', new URLSearchParams()));
  const node = harness.app.errorState(new Error('no fixture'));
  assert.match(node.className, /error-state/);
  assert.match(node.textContent, /Could not load this view/);
  assert.match(node.textContent, /Try again/);
});
