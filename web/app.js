/* Airport MDM console.
 *
 * No build step and no framework: the whole app is one file of plain DOM
 * construction. Nodes are built with an `h()` helper rather than innerHTML, so
 * a stored value that happens to contain markup renders as text.
 *
 * Routes are hash based and list state (search, sort, page) lives in the hash
 * too, so any view a user is looking at can be bookmarked or pasted to a
 * colleague and comes back the same.
 */
'use strict';

/* ------------------------------------------------------------------ utils */

function h(tag, props, ...kids) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(props || {})) {
    if (value === null || value === undefined || value === false) continue;
    if (key === 'class') el.className = value;
    else if (key === 'dataset') Object.assign(el.dataset, value);
    else if (key.startsWith('on') && typeof value === 'function') {
      el.addEventListener(key.slice(2).toLowerCase(), value);
    } else el.setAttribute(key, value === true ? '' : String(value));
  }
  append(el, kids);
  return el;
}

function append(parent, kids) {
  for (const kid of kids.flat(Infinity)) {
    if (kid === null || kid === undefined || kid === false || kid === '') continue;
    parent.appendChild(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  }
}

const $ = (sel) => document.querySelector(sel);

function debounce(fn, ms) {
  let timer;
  return (...args) => { clearTimeout(timer); timer = setTimeout(() => fn(...args), ms); };
}

function plural(n, one, many) {
  return `${Number(n).toLocaleString()} ${n === 1 ? one : many}`;
}

function relativeTime(iso) {
  if (!iso) return '—';
  const then = new Date(String(iso).replace(' ', 'T'));
  if (Number.isNaN(then.getTime())) return String(iso);
  const seconds = (Date.now() - then.getTime()) / 1000;
  if (seconds < 45) return 'just now';
  const steps = [[60, 'minute'], [3600, 'hour'], [86400, 'day'],
    [2592000, 'month'], [31536000, 'year']];
  for (let i = steps.length - 1; i >= 0; i -= 1) {
    const [size, name] = steps[i];
    if (seconds >= size) {
      return `${plural(Math.floor(seconds / size), name, name + 's')} ago`;
    }
  }
  return 'just now';
}

function stamp(iso) {
  return iso ? String(iso).slice(0, 19).replace('T', ' ') : '—';
}

function todayISO() { return new Date().toISOString().slice(0, 10); }

/* ------------------------------------------------------------------ state */

const store = {
  get(key, fallback) {
    try {
      const raw = localStorage.getItem('mdm.' + key);
      return raw === null ? fallback : JSON.parse(raw);
    } catch { return fallback; }
  },
  set(key, value) {
    try { localStorage.setItem('mdm.' + key, JSON.stringify(value)); } catch { /* private mode */ }
  },
};

const state = {
  model: null,
  overview: null,
  businessDate: store.get('businessDate', '') || '',
  pageSize: store.get('pageSize', 50),
  actor: store.get('actor', ''),
  columns: store.get('columns', {}),
};

/* -------------------------------------------------------------------- api */

async function api(path, options) {
  const response = await fetch('/api' + path, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  let payload = null;
  try { payload = await response.json(); } catch { /* empty body */ }
  if (!response.ok) {
    throw new Error((payload && payload.error) || `${response.status} ${response.statusText}`);
  }
  return payload;
}

function withDate(path) {
  if (!state.businessDate) return path;
  return path + (path.includes('?') ? '&' : '?') + 'business_date=' + state.businessDate;
}

/* ---------------------------------------------------------------- toasts  */

function toast(message, kind = 'info') {
  const node = h('div', { class: `toast ${kind}`, role: 'status' }, message);
  $('#toasts').appendChild(node);
  setTimeout(() => node.remove(), 5200);
}

/* ----------------------------------------------------------------- modal  */

let lastFocused = null;

function openModal(build) {
  const modal = $('#modal');
  lastFocused = document.activeElement;
  modal.replaceChildren();
  append(modal, [build(closeModal)]);
  $('#modal-backdrop').hidden = false;
  const focusable = modal.querySelector('input, select, textarea, button');
  if (focusable) focusable.focus();
}

function closeModal() {
  $('#modal-backdrop').hidden = true;
  $('#modal').replaceChildren();
  if (lastFocused && lastFocused.focus) lastFocused.focus();
}

/* --------------------------------------------------------------- fragments */

function badge(text, kind = 'neutral', title) {
  return h('span', { class: `badge ${kind}`, title: title || undefined }, text);
}

const CHANGE_CONTROL_KIND = {
  GOVERNED: 'governed', STEWARDED: 'stewarded', SYNDICATED: 'syndicated',
};
const CHANGE_CONTROL_HELP = {
  GOVERNED: 'Requires an approved change request, decided by someone other than the requester',
  STEWARDED: 'Requires a named data steward, but no formal request',
  SYNDICATED: 'Replicated from an external standards body; never authored here',
};

function changeControlBadge(level) {
  return badge(level, CHANGE_CONTROL_KIND[level] || 'neutral', CHANGE_CONTROL_HELP[level]);
}

function lifecycleBadge(name) {
  const kind = { ACTIVE: 'ok', DEPRECATED: 'warning', RETIRED: 'error',
    DRAFT: 'neutral', PENDING_APPROVAL: 'warning' }[name] || 'neutral';
  return badge(name, kind);
}

function severityBadge(severity) {
  return badge(severity, { ERROR: 'error', WARNING: 'warning', INFO: 'info' }[severity] || 'neutral');
}

function crStateBadge(name) {
  const kind = { APPROVED: 'ok', APPLIED: 'ok', REJECTED: 'error',
    SUBMITTED: 'warning', DRAFT: 'neutral' }[name] || 'neutral';
  return badge(name, kind);
}

function meter(percent, kind) {
  const bar = h('i', { style: `width:${Math.max(0, Math.min(100, percent))}%` });
  return h('div', {
    class: `meter ${kind || ''}`, role: 'img', 'aria-label': `${percent} per cent complete`,
  }, bar);
}

function loading() {
  const spinner = h('div', { class: 'spinner', role: 'status', 'aria-label': 'Loading' });
  return h('div', { class: 'loading-state' }, spinner);
}

function emptyState(headline, detail) {
  return h('div', { class: 'empty-state' },
    h('strong', {}, headline),
    detail ? h('div', {}, detail) : null);
}

function errorState(error) {
  return h('div', { class: 'error-state' },
    h('strong', {}, 'Could not load this view'),
    h('div', {}, error.message),
    h('button', { class: 'btn', onClick: () => render() }, 'Try again'));
}

function crumbs(...items) {
  const nodes = [];
  items.forEach((item, index) => {
    if (index) nodes.push(h('span', { 'aria-hidden': 'true' }, '/'));
    nodes.push(item.href ? h('a', { href: item.href }, item.text) : h('span', {}, item.text));
  });
  return h('nav', { class: 'crumbs', 'aria-label': 'Breadcrumb' }, nodes);
}

/* One table pattern for the whole console.
 *
 * `headers` are strings, or objects carrying sort state and a click handler.
 * `rows` are arrays of cells, or `{ cells, onClick }` to make a row navigable.
 * A cell may be a ready-made <td> when it needs alignment or a class. */
function dataTable(headers, rows) {
  const headCells = headers.map((header) => {
    const spec = typeof header === 'string' ? { label: header } : header;
    const classes = [spec.numeric ? 'num' : '', spec.onClick ? 'sortable' : '', spec.class || '']
      .filter(Boolean).join(' ');
    return h('th', {
      scope: 'col',
      class: classes || undefined,
      title: spec.title,
      'aria-sort': spec.sort || (spec.onClick ? 'none' : undefined),
      onClick: spec.onClick,
    }, spec.label, spec.arrow ? h('span', { class: 'arrow' }, spec.arrow) : null);
  });

  const bodyRows = rows.map((row) => {
    const cells = Array.isArray(row) ? row : row.cells;
    const go = Array.isArray(row) ? null : row.onClick;
    const tr = h('tr', {
      class: go ? 'clickable' : undefined,
      tabindex: go ? '0' : undefined,
      onClick: go || undefined,
      onKeydown: go ? (event) => { if (event.key === 'Enter') go(); } : undefined,
    });
    append(tr, cells.map((cell) => (
      cell && cell.tagName === 'TD' ? cell : h('td', {}, cell)
    )));
    return tr;
  });

  const table = h('table', {},
    h('thead', {}, h('tr', {}, headCells)),
    h('tbody', {}, bodyRows));
  return h('div', { class: 'tablewrap' }, h('div', { class: 'tablescroll' }, table));
}

function td(className, ...kids) { return h('td', { class: className }, kids); }

function section(title, hint, ...body) {
  const heading = h('h2', {}, title, hint ? h('span', { class: 'hint' }, hint) : null);
  return h('section', { class: 'section' }, heading, body);
}

function stat(key, value, detail, tone) {
  return h('div', { class: 'stat' },
    h('div', { class: 'k' }, key),
    h('div', { class: 'v ' + (tone || '') }, String(value)),
    h('div', { class: 'd' }, detail));
}

function pageHead(title, subtitle, badges, actions) {
  return h('div', { class: 'pagehead' },
    h('div', {},
      h('h1', {}, title),
      subtitle ? h('p', { class: 'sub' }, subtitle) : null,
      badges && badges.length ? h('div', { class: 'badges' }, badges) : null),
    actions && actions.length ? h('div', { class: 'actions' }, actions) : null);
}

/* ------------------------------------------------------------ value cells */

const UOM_SYMBOLS = {
  MTR: 'm', KMT: 'km', FOT: 'ft', KGM: 'kg', TNE: 't', MTK: 'm²', MTQ: 'm³',
  LTR: 'l', HUR: 'h', MIN: 'min', SEC: 's', KNT: 'kn', DD: '°', CEL: '°C',
};

function refHref(column, record) {
  if (!column.references) return null;
  const raw = record.values[column.name];
  if (raw === null || raw === undefined || raw === '') return null;
  if (column.datatype === 'ref') return `#/e/${column.references}/${encodeURIComponent(raw)}`;
  return `#/e/${column.references}?q=${encodeURIComponent(raw)}`;
}

function formatValue(column, value, refLabel, href) {
  if (value === null || value === undefined || value === '') {
    return h('span', { class: 'muted' }, '—');
  }
  if (column.boolean) return value ? badge('Yes', 'ok') : badge('No', 'neutral');
  if (href) return h('a', { href, class: 'mono' }, refLabel || String(value));
  if (column.numeric) {
    const num = Number(value);
    const text = Number.isInteger(num)
      ? num.toLocaleString()
      : num.toLocaleString(undefined, { maximumFractionDigits: 4 });
    const unit = column.uom ? ' ' + (UOM_SYMBOLS[column.uom] || column.uom) : '';
    return h('span', { class: 'mono' }, text + unit);
  }
  if (column.key || column.datatype === 'code' || column.datatype === 'ref') {
    return h('span', { class: 'mono' }, String(value));
  }
  return document.createTextNode(String(value));
}

function standardTitle(id) {
  const found = ((state.model && state.model.standards) || []).find((s) => s.id === id);
  return found ? `${found.title} (${found.authority})` : id;
}

function areaName(id) {
  const found = ((state.model && state.model.subject_areas) || []).find((a) => a.id === id);
  return found ? found.name : 'Data';
}

/* ---------------------------------------------------------------- routing */

function parseHash() {
  const raw = location.hash.replace(/^#/, '') || '/overview';
  const [pathPart, queryPart] = raw.split('?');
  return {
    path: pathPart.split('/').filter(Boolean).map(decodeURIComponent),
    params: new URLSearchParams(queryPart || ''),
  };
}

function setParams(changes) {
  const { path, params } = parseHash();
  for (const [key, value] of Object.entries(changes)) {
    if (value === null || value === undefined || value === '') params.delete(key);
    else params.set(key, String(value));
  }
  const query = params.toString();
  location.hash = '#/' + path.map(encodeURIComponent).join('/') + (query ? '?' + query : '');
}

async function render() {
  const main = $('#main');
  const route = parseHash();
  main.replaceChildren(loading());
  highlightNav(route);
  try {
    main.replaceChildren(await buildView(route));
    main.scrollTop = 0;
  } catch (error) {
    main.replaceChildren(errorState(error));
  }
}

function buildView(route) {
  const [head, ...rest] = route.path;
  if (head === 'e' && rest.length >= 2) return viewRecord(rest[0], rest.slice(1).join('/'));
  if (head === 'e' && rest.length === 1) return viewEntity(rest[0], route.params);
  if (head === 'quality') return viewQuality(route.params);
  if (head === 'change-requests') return viewChangeRequests();
  if (head === 'audit') return viewAudit();
  if (head === 'glossary') return viewGlossary(route.params);
  if (head === 'model') return viewModel();
  return viewOverview();
}

function highlightNav(route) {
  const current = '#/' + route.path.map(encodeURIComponent).join('/');
  document.querySelectorAll('.sidebar a.nav').forEach((link) => {
    const href = link.getAttribute('href');
    const active = href === current
      || (route.path[0] === 'e' && href === `#/e/${route.path[1]}`);
    if (active) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  });
}

function dateBanner() {
  if (!state.businessDate || state.businessDate === todayISO()) return null;
  return h('div', { class: 'banner' },
    h('div', {},
      h('strong', {}, 'Time travel is on. '),
      `Showing what was true on ${state.businessDate}, not today.`),
    h('button', { class: 'btn', onClick: () => setBusinessDate('') }, 'Back to today'));
}

/* --------------------------------------------------------------- overview */

async function viewOverview() {
  const data = await api('/overview');
  state.overview = data;
  refreshNavTallies(data);
  const totals = data.totals;
  const page = h('div', { class: 'page' });

  const gate = totals.errors > 0
    ? h('div', { class: 'banner warn' },
      h('div', {},
        h('strong', {}, `${plural(totals.errors, 'finding blocks', 'findings block')} publication. `),
        'A record with an error finding cannot reach ACTIVE.'),
      h('a', { class: 'btn', href: '#/quality?severity=ERROR' }, 'Review'))
    : h('div', { class: 'banner' },
      h('div', {},
        h('strong', {}, 'Every published record passes the quality gate. '),
        `${plural(totals.warnings, 'warning is', 'warnings are')} tracked for the stewards.`));

  append(page, [
    pageHead('Reference data overview',
      `${data.model.name} v${data.model.version}. Owned by ${data.model.owner}.`,
      null,
      [h('a', { class: 'btn', href: '#/quality' }, 'Quality report'),
        h('button', { class: 'btn primary', onClick: () => proposeChange() }, 'Propose a change')]),
    gate,
    h('div', { class: 'stats' },
      stat('Entities', totals.entities, `${totals.attributes} attributes`),
      stat('Published records', totals.records.toLocaleString(), 'across all entities'),
      stat('Completeness', totals.completeness_pct + '%', 'mean populated attributes'),
      stat('Errors', totals.errors, 'block publication', totals.errors ? 'bad' : 'good'),
      stat('Warnings', totals.warnings, 'tracked, not blocking', totals.warnings ? 'warn' : 'good'),
      stat('Open requests', totals.open_change_requests, 'awaiting a decision',
        totals.open_change_requests ? 'warn' : '')),
  ]);

  const cards = data.subject_areas.map((area) => {
    const rows = area.entities.map((entity) => ({
      onClick: () => { location.hash = `#/e/${entity.name}`; },
      cells: [
        entity.label,
        td('num mono', entity.records.toLocaleString()),
        td('', h('div', { style: 'width:64px' },
          meter(entity.completeness_pct, entity.completeness_pct >= 95 ? 'good' : 'warn'))),
        td('nowrap',
          entity.errors ? badge(entity.errors + ' err', 'error') : null,
          entity.warnings ? badge(entity.warnings + ' warn', 'warning') : null),
      ],
    }));
    return h('div', { class: 'card' },
      h('h3', {}, area.name),
      h('p', {}, area.definition),
      h('p', { class: 'muted', style: 'margin-top:8px;font-size:12px' },
        `${plural(area.entity_count, 'entity', 'entities')} · `
        + `${area.record_count.toLocaleString()} records · Steward: ${area.steward}`),
      h('div', { style: 'margin-top:10px' },
        dataTable(['Entity', { label: 'Records', numeric: true }, 'Complete', 'Findings'], rows)));
  });

  append(page, [section('Subject areas', 'Each area has one accountable steward',
    h('div', { class: 'cards' }, cards))]);

  const crRows = data.change_requests.map((cr) => [
    td('mono nowrap', cr.cr_id),
    td('wrap', cr.title),
    td('mono', cr.entity_name),
    crStateBadge(cr.state),
    td('nowrap muted', relativeTime(cr.requested_at)),
  ]);
  append(page, [section('Recent change requests', null,
    crRows.length
      ? dataTable(['Request', 'Title', 'Entity', 'State', 'Raised'], crRows)
      : emptyState('No change requests yet'))]);

  const activityRows = data.activity.map((event) => [
    td('nowrap muted', relativeTime(event.occurred_at)),
    badge(event.action, 'neutral'),
    td('mono', event.mdm_id
      ? h('a', { href: `#/e/${event.entity_name}/${event.mdm_id}` }, event.entity_name)
      : h('span', { class: 'muted' }, event.entity_name)),
    td('nowrap', event.actor),
    td('mono muted', event.change_request || '—'),
  ]);
  append(page, [section('Recent activity', null,
    activityRows.length
      ? dataTable(['When', 'Action', 'Entity', 'Actor', 'Request'], activityRows)
      : emptyState('Nothing has happened yet'))]);

  return page;
}

/* ----------------------------------------------------------- entity list */

async function viewEntity(entityName, params) {
  const page = params.get('page') ? Math.max(1, Number(params.get('page'))) : 1;
  const query = new URLSearchParams({
    limit: String(state.pageSize),
    offset: String((page - 1) * state.pageSize),
  });
  ['q', 'sort', 'dir'].forEach((key) => {
    if (params.get(key)) query.set(key, params.get(key));
  });
  if (state.businessDate) query.set('business_date', state.businessDate);

  const data = await api(`/entities/${encodeURIComponent(entityName)}?${query}`);
  const root = h('div', { class: 'page' });

  append(root, [
    crumbs({ text: 'Browse' }, { text: areaName(data.subject_area) }, { text: data.label }),
    pageHead(data.label, data.definition,
      [changeControlBadge(data.change_control),
        badge(data.entity_class, 'neutral'),
        data.standard ? badge(data.standard, 'info', standardTitle(data.standard)) : null,
        badge('key: ' + data.natural_key.join(' + '), 'neutral')],
      [h('a', { class: 'btn', href: '#/model' }, 'Model definition'),
        h('button', { class: 'btn', onClick: () => publishSnapshot(entityName) },
          'Publish snapshot'),
        h('button', { class: 'btn primary', onClick: () => proposeChange(entityName) },
          'Propose a change')]),
    dateBanner(),
  ]);

  const visible = visibleColumns(entityName, data.columns);

  const columnsPanel = h('div', { class: 'panel', hidden: true });
  append(columnsPanel, [
    h('h4', {}, 'Visible columns'),
    data.columns.map((column) => h('label', {},
      h('input', {
        type: 'checkbox',
        checked: visible.includes(column.name) || undefined,
        disabled: column.key || undefined,
        onChange: (event) => {
          const next = new Set(visibleColumns(entityName, data.columns));
          if (event.target.checked) next.add(column.name); else next.delete(column.name);
          state.columns[entityName] = data.columns
            .filter((c) => next.has(c.name)).map((c) => c.name);
          store.set('columns', state.columns);
          render();
        },
      }),
      h('span', {}, column.label))),
    h('button', {
      class: 'btn', style: 'margin-top:8px;width:100%',
      onClick: () => {
        delete state.columns[entityName];
        store.set('columns', state.columns);
        render();
      },
    }, 'Reset to default'),
  ]);

  const columnsButton = h('button', {
    class: 'btn', 'aria-expanded': 'false',
    onClick: (event) => {
      const open = columnsPanel.hidden;
      columnsPanel.hidden = !open;
      event.currentTarget.setAttribute('aria-expanded', String(open));
    },
  }, `Columns (${visible.length}/${data.columns.length})`);

  const pageSizeSelect = h('select', {
    'aria-label': 'Records per page',
    onChange: (event) => {
      state.pageSize = Number(event.target.value);
      store.set('pageSize', state.pageSize);
      setParams({ page: null });
      render();
    },
  }, [25, 50, 100, 200].map((size) => h('option', {
    value: size, selected: size === state.pageSize || undefined,
  }, `${size} per page`)));

  const searchInput = h('input', {
    type: 'search',
    value: params.get('q') || '',
    placeholder: `Filter ${data.label.toLowerCase()} records`,
    'aria-label': `Filter ${data.label} records`,
    onInput: debounce((event) => setParams({ q: event.target.value, page: null }), 280),
  });

  append(root, [h('div', { class: 'toolbar' },
    h('div', { class: 'grow' }, searchInput),
    h('div', { class: 'popover' }, columnsButton, columnsPanel),
    pageSizeSelect)]);

  if (!data.records.length) {
    append(root, [emptyState(
      params.get('q') ? 'No records match that filter' : 'No published records',
      params.get('q')
        ? 'Try a shorter term, or clear the filter.'
        : `Nothing is published for ${data.business_date}.`)]);
    return root;
  }

  const sortColumn = params.get('sort');
  const sortDir = params.get('dir') === 'desc' ? 'desc' : 'asc';
  const shown = data.columns.filter((c) => visible.includes(c.name));

  const headers = shown.map((column) => ({
    label: column.label,
    numeric: column.numeric,
    title: column.definition,
    sort: sortColumn === column.name
      ? (sortDir === 'asc' ? 'ascending' : 'descending') : 'none',
    arrow: sortColumn === column.name ? (sortDir === 'asc' ? '▲' : '▼') : null,
    onClick: () => setParams({
      sort: column.name,
      dir: sortColumn === column.name && sortDir === 'asc' ? 'desc' : 'asc',
      page: null,
    }),
  }));

  const rows = data.records.map((record) => ({
    onClick: () => { location.hash = `#/e/${entityName}/${record.mdm_id}`; },
    cells: shown.map((column) => td(
      (column.key ? 'key ' : '') + (column.numeric ? 'num' : ''),
      formatValue(column, record.values[column.name],
        record.refs[column.name], refHref(column, record)))),
  }));

  const from = data.offset + 1;
  const to = Math.min(data.offset + data.records.length, data.total);
  const lastPage = Math.max(1, Math.ceil(data.total / state.pageSize));

  const table = dataTable(headers, rows);
  append(table, [h('div', { class: 'tablefoot' },
    h('span', {},
      `Showing ${from.toLocaleString()}–${to.toLocaleString()} of ${data.total.toLocaleString()}`),
    h('div', { class: 'pager' },
      h('button', {
        class: 'btn', disabled: page <= 1 || undefined,
        onClick: () => setParams({ page: page - 1 }),
      }, '← Previous'),
      h('span', { class: 'mono' }, `${page} / ${lastPage}`),
      h('button', {
        class: 'btn', disabled: page >= lastPage || undefined,
        onClick: () => setParams({ page: page + 1 }),
      }, 'Next →')))]);
  append(root, [table]);
  return root;
}

function visibleColumns(entityName, columns) {
  const saved = state.columns[entityName];
  if (saved && saved.length) {
    const known = new Set(columns.map((c) => c.name));
    const kept = saved.filter((name) => known.has(name));
    if (kept.length) return kept;
  }
  const keys = columns.filter((c) => c.key).map((c) => c.name);
  const rest = columns.filter((c) => !c.key).map((c) => c.name).slice(0, 6);
  return keys.concat(rest);
}

/* ---------------------------------------------------------------- record  */

async function viewRecord(entityName, mdmId) {
  const data = await api(
    `/entities/${encodeURIComponent(entityName)}/${encodeURIComponent(mdmId)}`);
  const record = data.record;
  const root = h('div', { class: 'page' });
  const failing = data.findings.some((f) => f.severity === 'ERROR');

  append(root, [
    crumbs({ text: 'Browse' }, { text: areaName(data.subject_area) },
      { text: data.label, href: `#/e/${entityName}` }, { text: record.label }),
    pageHead(record.title || record.label, null,
      [lifecycleBadge(record.governance.lifecycle_state),
        badge('v' + record.governance.version_no, 'neutral'),
        changeControlBadge(data.change_control),
        failing ? badge('fails the quality gate', 'error') : null,
        record.governance.change_request
          ? badge(record.governance.change_request, 'info') : null],
      [h('button', {
        class: 'btn primary',
        onClick: () => proposeChange(entityName, record.label),
      }, 'Propose a change')]),
    h('p', { class: 'mono muted', style: 'margin-top:-4px' }, record.label),
  ]);

  const tabSpecs = [
    ['attributes', 'Attributes', data.columns.length],
    ['versions', 'Version history', data.versions.length],
    ['quality', 'Quality', data.findings.length],
    ['references', 'Referenced by', data.referenced_by.length],
    ['crosswalk', 'Crosswalk', data.crosswalk.length],
    ['audit', 'Audit', data.audit.length],
  ];
  const panel = h('div', {});
  const tabBar = h('div', { class: 'tabs', role: 'tablist' });

  function selectTab(key) {
    Array.from(tabBar.children).forEach((button) => {
      button.setAttribute('aria-selected', String(button.dataset.tab === key));
    });
    panel.replaceChildren(recordTab(key, data));
  }

  tabSpecs.forEach(([key, label, count]) => {
    append(tabBar, [h('button', {
      role: 'tab', dataset: { tab: key }, 'aria-selected': String(key === 'attributes'),
      onClick: () => selectTab(key),
    }, label, h('span', { class: 'count' }, String(count)))]);
  });

  append(root, [h('div', { class: 'split' },
    h('div', {}, tabBar, panel),
    h('div', {}, governancePanel(record, data)))]);
  selectTab('attributes');
  return root;
}

function recordTab(key, data) {
  const record = data.record;

  if (key === 'attributes') {
    const rows = data.columns.map((column) => {
      const value = record.values[column.name];
      const empty = value === null || value === undefined || value === '';
      const term = h('dt', {}, column.label);
      if (column.required) append(term, [h('span', { class: 'req', title: 'Mandatory' }, '*')]);
      append(term, [h('small', {}, column.definition)]);
      if (column.standard) append(term, [h('small', { class: 'mono' }, column.standard)]);
      const definition = h('dd', { class: empty ? 'empty' : '' },
        formatValue(column, value, record.refs[column.name], refHref(column, record)));
      return h('div', {}, term, definition);
    });
    return h('div', { class: 'tablewrap' }, h('div', { class: 'deflist' }, rows));
  }

  if (key === 'versions') {
    const names = data.columns.map((c) => c.name);
    const ordered = data.versions.slice().reverse();
    const entries = ordered.map((version, index) => {
      const previous = ordered[index + 1];
      const changed = previous
        ? names.filter((name) => version.values[name] !== previous.values[name])
        : [];
      const chips = changed.map((name) => {
        const column = data.columns.find((c) => c.name === name);
        return h('span', {
          class: 'chg',
          title: `${previous.values[name]} → ${version.values[name]}`,
        }, column ? column.label : name);
      });
      const window_ = `${version.valid_from} → `
        + (version.valid_to === '9999-12-31' ? '∞' : version.valid_to);
      const closed = version.recorded_to.startsWith('9999')
        ? '' : ` — closed ${stamp(version.recorded_to)}`;
      return h('div', { class: 'tl' + (version.is_current ? '' : ' superseded') },
        h('div', {},
          h('div', { class: 'v' }, 'v' + version.version_no),
          h('div', { class: 'meta' }, version.is_current ? 'live' : 'superseded')),
        h('div', {},
          h('div', {}, h('span', { class: 'mono' }, window_), ' ',
            lifecycleBadge(version.lifecycle_state)),
          h('div', { class: 'meta' },
            `recorded ${stamp(version.recorded_from)}${closed}`
            + ` · by ${version.created_by} · source ${version.source_system}`
            + (version.change_request ? ` · ${version.change_request}` : '')),
          chips.length
            ? h('div', { class: 'changes' }, chips)
            : (previous ? h('div', { class: 'meta' }, 'no attribute changed') : null)));
    });
    return h('div', { class: 'tablewrap' }, h('div', { class: 'timeline' }, entries));
  }

  if (key === 'quality') {
    if (!data.findings.length) {
      return emptyState('No findings',
        'This record satisfies every structural, referential and domain rule.');
    }
    const items = data.findings.map((finding) => h('div', { class: 'finding' },
      h('div', { class: 'top' }, severityBadge(finding.severity),
        h('span', { class: 'mono' }, finding.rule_id)),
      h('div', { class: 'msg' }, finding.message)));
    return h('div', { class: 'tablewrap' }, h('div', { class: 'findinglist' }, items));
  }

  if (key === 'references') {
    if (!data.referenced_by.length) {
      return emptyState('Nothing references this record',
        'It could be retired without leaving a dangling reference.');
    }
    const rows = data.referenced_by.map((ref) => [
      h('a', { href: `#/e/${ref.entity}` }, ref.label),
      td('', ref.attribute_label, ' ', h('span', { class: 'mono muted' }, ref.attribute)),
      td('num mono', ref.count.toLocaleString()),
    ]);
    return dataTable(['Entity', 'Through attribute', { label: 'Records', numeric: true }], rows);
  }

  if (key === 'crosswalk') {
    if (!data.crosswalk.length) {
      return emptyState('No source system mappings',
        'No contributing system has claimed a local key for this record.');
    }
    const rows = data.crosswalk.map((row) => [
      td('mono', row.source_system),
      td('mono', row.source_key),
      badge(row.match_method, 'neutral'),
      td('num mono', (row.confidence * 100).toFixed(0) + '%'),
    ]);
    return dataTable(['Source system', 'Local key', 'Match method',
      { label: 'Confidence', numeric: true }], rows);
  }

  if (!data.audit.length) return emptyState('No audit events');
  const rows = data.audit.map((event) => [
    td('nowrap mono', stamp(event.occurred_at)),
    badge(event.action, 'neutral'),
    td('mono', event.version_no ? 'v' + event.version_no : '—'),
    td('nowrap', event.actor),
    td('mono muted', event.change_request || '—'),
  ]);
  return dataTable(['When', 'Action', 'Version', 'Actor', 'Request'], rows);
}

function governancePanel(record, data) {
  const g = record.governance;
  const rows = [
    ['Identifier', h('span', { class: 'mono', style: 'font-size:11.5px' }, record.mdm_id)],
    ['Business validity', h('span', { class: 'mono' },
      `${g.valid_from} → ${g.valid_to === '9999-12-31' ? '∞' : g.valid_to}`)],
    ['Recorded', h('span', { class: 'mono' }, stamp(g.recorded_from))],
    ['Lifecycle', lifecycleBadge(g.lifecycle_state)],
    ['Version', h('span', { class: 'mono' }, 'v' + g.version_no)],
    ['Accountable steward', g.steward],
    ['Source system', h('span', { class: 'mono' }, g.source_system)],
    ['Change request', g.change_request
      ? h('a', { href: '#/change-requests', class: 'mono' }, g.change_request)
      : h('span', { class: 'muted' }, 'not required')],
    ['Created by', `${g.created_by} · ${relativeTime(g.created_at)}`],
  ];
  const list = h('div', { class: 'deflist', style: 'margin:0 -16px -14px' },
    rows.map(([key, value]) => h('div', { style: 'grid-template-columns:minmax(118px,1fr) 1fr' },
      h('dt', {}, key), h('dd', {}, value))));
  return h('div', { class: 'card' },
    h('h3', {}, 'Governance'),
    list,
    data.standard
      ? h('p', { style: 'margin-top:16px' }, h('strong', {}, 'Standard: '), standardTitle(data.standard))
      : null);
}

/* --------------------------------------------------------------- quality */

async function viewQuality(params) {
  const data = await api('/quality');
  const severity = params.get('severity') || '';
  const entityFilter = params.get('entity') || '';
  const root = h('div', { class: 'page' });
  const checked = data.scorecard.reduce((sum, row) => sum + row.records, 0);

  append(root, [
    crumbs({ text: 'Data quality' }),
    pageHead('Data quality',
      'Structural rules come from the attribute declarations, referential rules resolve each '
      + 'reference across the whole of the referring record’s validity window, and domain '
      + 'rules are declared per entity in the model. An error blocks publication.',
      [data.passed ? badge('gate passing', 'ok') : badge('gate blocked', 'error')]),
    h('div', { class: 'stats' },
      stat('Errors', data.counts.ERROR, 'block publication', data.counts.ERROR ? 'bad' : 'good'),
      stat('Warnings', data.counts.WARNING, 'reported to stewards',
        data.counts.WARNING ? 'warn' : 'good'),
      stat('Advisory', data.counts.INFO, 'completeness signals'),
      stat('Checked', checked.toLocaleString(), 'published records')),
  ]);

  const sortKey = params.get('scoresort') || 'label';
  const scoreDir = params.get('scoredir') === 'desc' ? -1 : 1;
  const scorecard = data.scorecard.slice().sort((a, b) => {
    const left = a[sortKey];
    const right = b[sortKey];
    if (typeof left === 'number') return (left - right) * scoreDir;
    return String(left).localeCompare(String(right)) * scoreDir;
  });

  const scoreSpecs = [
    ['label', 'Entity', false], ['change_control', 'Change control', false],
    ['records', 'Records', true], ['completeness_pct', 'Completeness', true],
    ['errors', 'Errors', true], ['warnings', 'Warnings', true],
  ];
  const scoreHeaders = scoreSpecs.map(([key, label, numeric]) => ({
    label,
    numeric,
    sort: sortKey === key ? (scoreDir === 1 ? 'ascending' : 'descending') : 'none',
    arrow: sortKey === key ? (scoreDir === 1 ? '▲' : '▼') : null,
    onClick: () => setParams({
      scoresort: key,
      scoredir: sortKey === key && scoreDir === 1 ? 'desc' : 'asc',
    }),
  }));

  const scoreRows = scorecard.map((row) => ({
    onClick: () => { location.hash = `#/e/${row.entity}`; },
    cells: [
      td('', row.label,
        h('div', { class: 'mono muted', style: 'font-size:11.5px' }, row.entity)),
      changeControlBadge(row.change_control),
      td('num mono', row.records.toLocaleString()),
      td('num', h('div', {
        style: 'display:flex;gap:8px;align-items:center;justify-content:flex-end',
      },
      h('span', { class: 'mono' }, row.completeness_pct + '%'),
      h('div', { style: 'width:56px' },
        meter(row.completeness_pct, row.completeness_pct >= 95 ? 'good' : 'warn')))),
      td('num mono', row.errors
        ? h('span', { style: 'color:var(--danger);font-weight:650' }, String(row.errors))
        : '0'),
      td('num mono', row.warnings
        ? h('span', { style: 'color:var(--warn)' }, String(row.warnings))
        : '0'),
    ],
  }));

  append(root, [section('Scorecard', null, dataTable(scoreHeaders, scoreRows))]);

  let findings = data.findings;
  if (severity) findings = findings.filter((f) => f.severity === severity);
  if (entityFilter) findings = findings.filter((f) => f.entity === entityFilter);
  const entityOptions = Array.from(new Set(data.findings.map((f) => f.entity))).sort();

  const severitySelect = h('select', {
    'aria-label': 'Filter by severity',
    onChange: (event) => setParams({ severity: event.target.value }),
  },
  h('option', { value: '', selected: !severity || undefined }, 'All severities'),
  ['ERROR', 'WARNING', 'INFO'].map((level) => h('option', {
    value: level, selected: severity === level || undefined,
  }, level)));

  const entitySelect = h('select', {
    'aria-label': 'Filter by entity',
    onChange: (event) => setParams({ entity: event.target.value }),
  },
  h('option', { value: '', selected: !entityFilter || undefined }, 'All entities'),
  entityOptions.map((name) => h('option', {
    value: name, selected: entityFilter === name || undefined,
  }, name)));

  const toolbar = h('div', { class: 'toolbar' }, severitySelect, entitySelect,
    (severity || entityFilter)
      ? h('button', {
        class: 'btn', onClick: () => setParams({ severity: null, entity: null }),
      }, 'Clear filters')
      : null);

  const findingItems = findings.slice(0, 400).map((finding) => h('div', { class: 'finding' },
    h('div', { class: 'top' },
      severityBadge(finding.severity),
      h('span', { class: 'mono' }, finding.rule_id),
      h('a', {
        href: finding.mdm_id ? `#/e/${finding.entity}/${finding.mdm_id}` : `#/e/${finding.entity}`,
      }, finding.natural_key || finding.entity)),
    h('div', { class: 'msg' }, finding.message)));

  append(root, [section('Findings',
    `${findings.length.toLocaleString()} of ${data.findings.length.toLocaleString()} shown`,
    toolbar,
    findings.length
      ? h('div', { class: 'tablewrap' }, h('div', { class: 'findinglist' }, findingItems))
      : emptyState('No findings match these filters'))]);

  return root;
}

/* -------------------------------------------------------- change requests */

async function viewChangeRequests() {
  const data = await api('/change-requests');
  const requests = data.change_requests;
  const root = h('div', { class: 'page' });

  append(root, [
    crumbs({ text: 'Change requests' }),
    pageHead('Change requests',
      'An entity under GOVERNED change control cannot be published without an approved '
      + 'request, and a request cannot be approved by the person who raised it.',
      null,
      [h('button', { class: 'btn primary', onClick: () => proposeChange() },
        'New change request')]),
  ]);

  if (!requests.length) {
    append(root, [emptyState('No change requests',
      'Raise one to change a governed entity.')]);
    return root;
  }

  const rows = requests.map((cr) => {
    const titleCell = td('wrap', cr.title,
      h('div', { class: 'muted', style: 'font-size:12px;margin-top:2px' }, cr.rationale),
      cr.decision_note
        ? h('div', { class: 'muted', style: 'font-size:12px;margin-top:2px' },
          'Decision note: ' + cr.decision_note)
        : null);
    const actions = cr.state === 'SUBMITTED'
      ? h('div', { style: 'display:flex;gap:6px' },
        h('button', { class: 'btn primary', onClick: () => decideChange(cr, 'APPROVE') },
          'Approve'),
        h('button', { class: 'btn', onClick: () => decideChange(cr, 'REJECT') }, 'Reject'))
      : null;
    return [
      td('mono nowrap', cr.cr_id),
      titleCell,
      td('', cr.entity_name === '*'
        ? h('span', { class: 'mono muted' }, 'any')
        : h('a', { class: 'mono', href: `#/e/${cr.entity_name}` }, cr.entity_name)),
      crStateBadge(cr.state),
      td('nowrap', cr.requested_by,
        h('div', { class: 'muted', style: 'font-size:12px' }, relativeTime(cr.requested_at))),
      td('nowrap', cr.decided_by || h('span', { class: 'muted' }, '—')),
      td('nowrap', actions),
    ];
  });

  append(root, [dataTable(
    ['Request', 'Title', 'Entity', 'State', 'Raised by', 'Decided by', ''], rows)]);
  return root;
}

function field(label, control, help) {
  const id = 'f' + Math.random().toString(36).slice(2, 8);
  control.setAttribute('id', id);
  return h('div', { class: 'field' },
    h('label', { for: id }, label),
    control,
    help ? h('div', { class: 'help' }, help) : null);
}

function proposeChange(entityName, recordLabel) {
  const suggested = `CR-${new Date().getFullYear()}-${String(Date.now()).slice(-4)}`;
  openModal((close) => {
    const errorLine = h('div', { class: 'formerror' });
    const idField = h('input', { type: 'text', value: suggested });
    const titleField = h('input', {
      type: 'text',
      value: recordLabel ? `Amend ${recordLabel}` : '',
      placeholder: 'What is changing, in one line',
    });
    const entityField = h('select', {},
      h('option', { value: '*', selected: !entityName || undefined }, 'Any entity'),
      state.model.entities.map((entity) => h('option', {
        value: entity.name, selected: entity.name === entityName || undefined,
      }, `${entity.label} — ${entity.change_control}`)));
    const rationaleField = h('textarea', {
      placeholder: 'Why the change is needed, and what evidence supports it',
    });
    const actorField = h('input', {
      type: 'text', value: state.actor, placeholder: 'your.name',
    });

    async function submit(event) {
      event.preventDefault();
      errorLine.replaceChildren();
      const payload = {
        cr_id: idField.value.trim(),
        title: titleField.value.trim(),
        entity_name: entityField.value,
        rationale: rationaleField.value.trim(),
        requested_by: actorField.value.trim(),
      };
      if (Object.values(payload).some((value) => !value)) {
        append(errorLine, ['Fill in every field before submitting.']);
        return;
      }
      try {
        await api('/change-requests', { method: 'POST', body: JSON.stringify(payload) });
        state.actor = payload.requested_by;
        store.set('actor', state.actor);
        close();
        toast(`Change request ${payload.cr_id} submitted for approval.`, 'success');
        if (location.hash.startsWith('#/change-requests')) render();
        else location.hash = '#/change-requests';
      } catch (error) {
        append(errorLine, [error.message]);
      }
    }

    const header = h('header', {},
      h('h2', { id: 'modal-title' }, 'New change request'),
      h('p', {}, 'A governed change needs an approved request before it can be published, '
        + 'and someone other than you has to approve it.'));
    const fields = h('div', { class: 'fields' },
      field('Request reference', idField,
        'Recorded against every record version this change creates.'),
      field('Title', titleField),
      field('Entity', entityField,
        'Restricts the request to one entity. Choose "Any entity" for a cross-cutting change.'),
      field('Rationale', rationaleField),
      field('Raised by', actorField, 'Recorded in the audit journal.'),
      errorLine);
    const footer = h('footer', {},
      h('button', { type: 'button', class: 'btn', onClick: close }, 'Cancel'),
      h('button', { type: 'submit', class: 'btn primary' }, 'Submit for approval'));
    return h('form', { onSubmit: submit }, header, fields, footer);
  });
}

function decideChange(cr, decision) {
  const approving = decision === 'APPROVE';
  openModal((close) => {
    const errorLine = h('div', { class: 'formerror' });
    const actorField = h('input', { type: 'text', value: state.actor, placeholder: 'your.name' });
    const noteField = h('textarea', {
      placeholder: approving
        ? 'Any conditions attached to the approval'
        : 'Why the request is being rejected',
    });

    async function submit(event) {
      event.preventDefault();
      errorLine.replaceChildren();
      const who = actorField.value.trim();
      if (!who) { append(errorLine, ['Enter who is making this decision.']); return; }
      try {
        await api(`/change-requests/${encodeURIComponent(cr.cr_id)}/decision`, {
          method: 'POST',
          body: JSON.stringify({ decision, decided_by: who, note: noteField.value.trim() }),
        });
        state.actor = who;
        store.set('actor', state.actor);
        close();
        toast(`${cr.cr_id} ${approving ? 'approved' : 'rejected'}.`, 'success');
        render();
      } catch (error) {
        append(errorLine, [error.message]);
      }
    }

    const header = h('header', {},
      h('h2', { id: 'modal-title' },
        approving ? 'Approve change request' : 'Reject change request'),
      h('p', {}, cr.title));
    const summary = h('div', { class: 'field' },
      h('label', {}, 'Request'),
      h('div', { class: 'mono' }, cr.cr_id),
      h('div', { class: 'help' }, `Raised by ${cr.requested_by}`));
    const fields = h('div', { class: 'fields' }, summary,
      field('Decision by', actorField,
        approving
          ? 'Segregation of duties: this cannot be the person who raised the request.'
          : null),
      field('Note', noteField),
      errorLine);
    const footer = h('footer', {},
      h('button', { type: 'button', class: 'btn', onClick: close }, 'Cancel'),
      h('button', { type: 'submit', class: 'btn primary' }, approving ? 'Approve' : 'Reject'));
    return h('form', { onSubmit: submit }, header, fields, footer);
  });
}

async function publishSnapshot(entityName) {
  try {
    const result = await api(withDate(`/publications/${encodeURIComponent(entityName)}`));
    toast(`Published ${plural(result.record_count, 'record', 'records')} · sha256 `
      + result.content_hash.slice(0, 12), 'success');
  } catch (error) {
    toast(error.message, 'error');
  }
}

/* ----------------------------------------------------------------- audit */

async function viewAudit() {
  const data = await api('/audit?limit=300');
  const root = h('div', { class: 'page' });
  const rows = data.events.map((event) => [
    td('nowrap mono', stamp(event.occurred_at)),
    badge(event.action, 'neutral'),
    td('mono', event.entity_name),
    td('', event.mdm_id
      ? h('a', {
        class: 'mono', style: 'font-size:11.5px',
        href: `#/e/${event.entity_name}/${event.mdm_id}`,
      }, event.mdm_id.slice(0, 8) + '…')
      : h('span', { class: 'muted' }, '—')),
    td('mono', event.version_no ? 'v' + event.version_no : '—'),
    td('nowrap', event.actor),
    td('mono muted', event.change_request || '—'),
  ]);

  append(root, [
    crumbs({ text: 'Audit trail' }),
    pageHead('Audit trail',
      'Append-only. Every write, approval and publication is journalled and never edited.'),
    rows.length
      ? dataTable(['When', 'Action', 'Entity', 'Record', 'Version', 'Actor', 'Request'], rows)
      : emptyState('No audit events yet'),
  ]);
  return root;
}

/* -------------------------------------------------------------- glossary */

async function viewGlossary(params) {
  const data = await api('/glossary');
  const needle = (params.get('q') || '').toLowerCase();
  const area = params.get('area') || '';
  const root = h('div', { class: 'page' });

  let terms = data.terms;
  if (area) terms = terms.filter((t) => t.subject_area === area);
  if (needle) {
    terms = terms.filter((t) => t.term.toLowerCase().includes(needle)
      || t.definition.toLowerCase().includes(needle)
      || (t.attribute || '').includes(needle)
      || t.entity.includes(needle));
  }

  const searchInput = h('input', {
    type: 'search', value: params.get('q') || '',
    placeholder: 'Search terms and definitions',
    'aria-label': 'Search the glossary',
    onInput: debounce((event) => setParams({ q: event.target.value }), 260),
  });
  const areaSelect = h('select', {
    'aria-label': 'Filter by subject area',
    onChange: (event) => setParams({ area: event.target.value }),
  },
  h('option', { value: '', selected: !area || undefined }, 'All subject areas'),
  state.model.subject_areas.map((sa) => h('option', {
    value: sa.id, selected: area === sa.id || undefined,
  }, sa.name)));

  const items = terms.slice(0, 600).map((term) => h('div', { class: 'term' },
    h('div', { class: 'head' },
      h('span', { class: 'name' }, term.term),
      badge(term.kind, 'neutral'),
      h('a', { class: 'path', href: `#/e/${term.entity}` },
        term.attribute ? `${term.entity}.${term.attribute}` : term.entity),
      term.standard ? badge(term.standard, 'info', term.standard_title) : null),
    h('div', { class: 'def' }, term.definition)));

  append(root, [
    crumbs({ text: 'Business glossary' }),
    pageHead('Business glossary',
      'Every canonical term, generated from the model. The definition here is the same string '
      + 'the validation engine enforces, so the two cannot drift apart.'),
    h('div', { class: 'toolbar' },
      h('div', { class: 'grow' }, searchInput),
      areaSelect,
      h('span', { class: 'muted' }, `${terms.length.toLocaleString()} terms`)),
    terms.length
      ? h('div', { class: 'tablewrap' }, h('div', { class: 'terms' }, items))
      : emptyState('No terms match', 'Try a shorter search term.'),
  ]);
  return root;
}

/* ----------------------------------------------------------------- model */

function viewModel() {
  const model = state.model;
  const root = h('div', { class: 'page' });

  const entityRows = model.entities.map((entity) => ({
    onClick: () => { location.hash = `#/e/${entity.name}`; },
    cells: [
      td('', entity.label,
        h('div', { class: 'mono muted', style: 'font-size:11.5px' }, entity.name)),
      areaName(entity.subject_area),
      badge(entity.entity_class, 'neutral'),
      changeControlBadge(entity.change_control),
      entity.standard ? badge(entity.standard, 'info') : h('span', { class: 'muted' }, '—'),
    ],
  }));

  const standardRows = model.standards.map((standard) => [
    td('mono nowrap', standard.id),
    td('wrap', standard.title),
    td('nowrap', standard.authority),
    td('wrap', standard.usage),
  ]);

  append(root, [
    crumbs({ text: 'Model & standards' }),
    pageHead('Canonical model and standards', model.description),
    h('div', { class: 'stats' },
      stat('Entities', model.entities.length, 'reference and master'),
      stat('Subject areas', model.subject_areas.length, 'one steward each'),
      stat('Standards', model.standards.length, 'cited and registered'),
      stat('Model version', model.version, model.owner)),
    section('Entities', null,
      dataTable(['Entity', 'Subject area', 'Class', 'Change control', 'Standard'], entityRows)),
    section('Standards register',
      'A citation not registered here fails the model build',
      dataTable(['Identifier', 'Title', 'Authority', 'Governs'], standardRows)),
  ]);
  return Promise.resolve(root);
}

/* ---------------------------------------------------------------- shell  */

function buildNav(model, overview) {
  const container = $('#nav-entities');
  container.replaceChildren();
  const counts = {};
  if (overview) {
    overview.subject_areas.forEach((area) => {
      area.entities.forEach((entity) => { counts[entity.name] = entity.records; });
    });
  }
  model.subject_areas.forEach((area) => {
    const group = h('div', { class: 'navgroup' }, h('h2', {}, area.name));
    const entities = model.entities
      .filter((entity) => entity.subject_area === area.id)
      .sort((a, b) => a.label.localeCompare(b.label));
    entities.forEach((entity) => {
      append(group, [h('a', {
        class: 'nav', href: `#/e/${entity.name}`, title: entity.definition,
      },
      h('span', {}, entity.label),
      h('span', { class: 'tally' },
        counts[entity.name] === undefined ? '' : counts[entity.name].toLocaleString()))]);
    });
    container.appendChild(group);
  });
}

function refreshNavTallies(overview) {
  const quality = $('#nav-quality');
  quality.replaceChildren();
  if (overview.totals.errors) {
    append(quality, [h('span', {
      class: 'pip', title: `${overview.totals.errors} error findings`,
    })]);
  } else {
    append(quality, [String(overview.totals.warnings || 0)]);
  }
  $('#nav-cr').textContent = overview.totals.open_change_requests
    ? String(overview.totals.open_change_requests) : '';
  buildNav(state.model, overview);
  highlightNav(parseHash());
}

/* search */

let searchHits = [];
let searchIndex = -1;

const runSearch = debounce(async (needle) => {
  if (needle.trim().length < 2) { hideSearchResults(); return; }
  try {
    const data = await api(`/search?q=${encodeURIComponent(needle)}`);
    searchHits = data.results;
    searchIndex = -1;
    const box = $('#search-results');
    box.replaceChildren();
    if (!searchHits.length) {
      append(box, [h('div', { class: 'empty' }, `Nothing matches “${needle}”.`)]);
    } else {
      append(box, searchHits.map((hit, index) => h('button', {
        type: 'button', role: 'option', dataset: { index: String(index) },
        onClick: () => gotoHit(hit),
      },
      h('span', { class: 'rlabel mono' }, hit.label),
      hit.title ? h('span', { class: 'muted' }, hit.title) : null,
      h('span', { class: 'rmeta' }, hit.entity_label))));
    }
    box.hidden = false;
    $('#search').setAttribute('aria-expanded', 'true');
  } catch {
    hideSearchResults();
  }
}, 220);

function gotoHit(hit) {
  hideSearchResults();
  $('#search').value = '';
  location.hash = `#/e/${hit.entity}/${hit.mdm_id}`;
}

function hideSearchResults() {
  const box = $('#search-results');
  box.hidden = true;
  box.replaceChildren();
  searchHits = [];
  searchIndex = -1;
  $('#search').setAttribute('aria-expanded', 'false');
}

function highlightHit(delta) {
  if (!searchHits.length) return;
  searchIndex = (searchIndex + delta + searchHits.length) % searchHits.length;
  const buttons = Array.from($('#search-results').querySelectorAll('button'));
  buttons.forEach((button, index) => button.classList.toggle('active', index === searchIndex));
  if (buttons[searchIndex]) buttons[searchIndex].scrollIntoView({ block: 'nearest' });
}

/* controls */

function setBusinessDate(value) {
  state.businessDate = value;
  store.set('businessDate', value);
  $('#business-date').value = value;
  render();
}

function applyTheme(theme) {
  if (theme) document.documentElement.setAttribute('data-theme', theme);
  else document.documentElement.removeAttribute('data-theme');
}

function toggleTheme() {
  const current = store.get('theme', '');
  const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
  const next = current
    ? (current === 'dark' ? 'light' : 'dark')
    : (prefersDark ? 'light' : 'dark');
  store.set('theme', next);
  applyTheme(next);
}

/* ------------------------------------------------------------------ boot */

function wireGlobalKeys(search) {
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') {
      if (!$('#modal-backdrop').hidden) { closeModal(); return; }
      hideSearchResults();
      return;
    }
    if (event.key === 'Tab' && !$('#modal-backdrop').hidden) {
      const items = Array.from($('#modal').querySelectorAll('input, select, textarea, button'))
        .filter((node) => !node.disabled);
      if (!items.length) return;
      const first = items[0];
      const last = items[items.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        last.focus(); event.preventDefault();
      } else if (!event.shiftKey && document.activeElement === last) {
        first.focus(); event.preventDefault();
      }
      return;
    }
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName);
    const shortcut = (event.key === '/' && !typing)
      || ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k');
    if (shortcut) {
      event.preventDefault();
      search.focus();
      search.select();
    }
  });
}

async function boot() {
  applyTheme(store.get('theme', ''));

  $('#modal-backdrop').addEventListener('click', (event) => {
    if (event.target.id === 'modal-backdrop') closeModal();
  });
  $('#business-date').value = state.businessDate;
  $('#business-date').addEventListener('change', (event) => setBusinessDate(event.target.value));
  $('#reset-date').addEventListener('click', () => setBusinessDate(''));
  $('#theme-toggle').addEventListener('click', toggleTheme);

  const search = $('#search');
  search.addEventListener('input', (event) => runSearch(event.target.value));
  search.addEventListener('keydown', (event) => {
    if (event.key === 'ArrowDown') { event.preventDefault(); highlightHit(1); }
    else if (event.key === 'ArrowUp') { event.preventDefault(); highlightHit(-1); }
    else if (event.key === 'Enter' && searchIndex >= 0) {
      event.preventDefault();
      gotoHit(searchHits[searchIndex]);
    }
  });
  wireGlobalKeys(search);

  document.addEventListener('click', (event) => {
    if (!event.target.closest('.searchbox')) hideSearchResults();
    if (!event.target.closest('.popover')) {
      document.querySelectorAll('.popover > .panel').forEach((panel) => { panel.hidden = true; });
      document.querySelectorAll('.popover > .btn[aria-expanded="true"]')
        .forEach((button) => button.setAttribute('aria-expanded', 'false'));
    }
  });

  const toggle = $('#nav-toggle');
  toggle.addEventListener('click', () => {
    const open = $('#sidebar').classList.toggle('open');
    toggle.setAttribute('aria-expanded', String(open));
  });
  $('#sidebar').addEventListener('click', (event) => {
    if (event.target.closest('a')) {
      $('#sidebar').classList.remove('open');
      toggle.setAttribute('aria-expanded', 'false');
    }
  });

  if (navigator.platform && /Mac/.test(navigator.platform)) {
    $('#search-hint').textContent = '⌘K';
  }

  try {
    state.model = await api('/model');
  } catch (error) {
    $('#main').replaceChildren(errorState(error));
    return;
  }
  buildNav(state.model, null);
  api('/overview')
    .then((data) => { state.overview = data; refreshNavTallies(data); })
    .catch(() => { /* tallies are a nicety; the console works without them */ });

  window.addEventListener('hashchange', render);
  await render();
}

boot();
