#!/usr/bin/env python3
"""Bundle the console into one self-contained HTML file.

The result runs the *real* `web/app.js` — same router, tables, sorting, tabs and
search — against a snapshot of the API embedded in the page, so it can be shared
with someone who has no way to run the server. Filtering, sorting and paging are
reimplemented in the shim rather than faked, so the interactions a reader tries
behave as they do against the live API.

What the preview deliberately cannot do is write: raising or deciding a change
request needs the server, and the shim says so instead of pretending.

    python3 tools/build_preview.py [--out preview.html]
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mdm import api, loader, model as model_mod, store  # noqa: E402

BANNER = """
<div class="preview-note">
  <strong>Read-only preview.</strong>
  The real console served by <code>make serve</code>, running against a snapshot of
  its API taken on {captured}. Browsing, sorting, filtering, paging, record tabs
  and search all work. Raising a change request and the as-at date control need
  the live server, so they are disabled here.
  <br>
  <strong>Illustrative data.</strong>
  The baseline is an approximate reconstruction of Noi Bai International Airport at
  the AIRAC cycle effective 2026-05-14, not an AIP extract. Coordinates, declared
  distances, stand and gate inventories, capacities and organisation identifiers are
  approximate; tax identifiers and LEIs are deliberately non-real. Not for
  operational use.
</div>
"""

LAYOUT_OVERRIDES = """
/* The console normally owns the viewport; inside an embedding frame it has to
   tolerate whatever height it is given. */
html, body { height: auto; }
.app { min-height: 100vh; }
.body { min-height: calc(100vh - var(--topbar-h) - 40px); }
.sidebar { position: sticky; top: 0; align-self: start;
           max-height: calc(100vh - var(--topbar-h)); }
.main { overflow: visible; }
.preview-note {
  background: var(--warn-soft); color: var(--ink);
  border-bottom: 1px solid var(--rule);
  padding: 8px 14px; font-size: 12.5px; line-height: 1.45;
}
.preview-note strong { color: var(--warn); }
.preview-note code {
  font-family: var(--font-mono); font-size: 11.5px;
  background: var(--surface); border: 1px solid var(--rule);
  border-radius: 3px; padding: 0 4px;
}
.control { display: none; }
"""

SHIM = """
/* Serve the console's own API out of the page instead of over the network. */
(function () {
  const DATA = window.__MDM_SNAPSHOT__;

  // Detail payloads drop their column metadata, which is identical to the
  // listing's and would otherwise be repeated once per record.
  function detailFor(entity, id) {
    const found = DATA.details[id];
    if (!found) return null;
    return Object.assign({}, found, { columns: DATA.listings[entity].columns });
  }

  function searchableColumns(listing) {
    return listing.columns.filter((c) => c.datatype !== 'ref').map((c) => c.name);
  }

  function matches(listing, record, needle) {
    if (record.label.toLowerCase().includes(needle)) return true;
    return searchableColumns(listing).some((name) => {
      const value = record.values[name];
      return value !== null && value !== undefined
        && String(value).toLowerCase().includes(needle);
    });
  }

  function listing(entity, params) {
    const base = DATA.listings[entity];
    if (!base) return null;
    let records = base.records.slice();

    const needle = (params.get('q') || '').trim().toLowerCase();
    if (needle) records = records.filter((r) => matches(base, r, needle));

    const sort = params.get('sort');
    const direction = params.get('dir') === 'desc' ? -1 : 1;
    if (sort && base.columns.some((c) => c.name === sort)) {
      records.sort((a, b) => {
        const left = a.refs[sort] !== undefined ? a.refs[sort] : a.values[sort];
        const right = b.refs[sort] !== undefined ? b.refs[sort] : b.values[sort];
        if (left === null || left === undefined) return 1;
        if (right === null || right === undefined) return -1;
        if (typeof left === 'number' && typeof right === 'number') {
          return (left - right) * direction;
        }
        return String(left).toLowerCase()
          .localeCompare(String(right).toLowerCase()) * direction;
      });
    } else {
      records.sort((a, b) => a.label.toLowerCase().localeCompare(b.label.toLowerCase()));
    }

    const limit = Number(params.get('limit') || 50);
    const offset = Number(params.get('offset') || 0);
    return Object.assign({}, base, {
      total: records.length,
      offset,
      limit,
      records: records.slice(offset, offset + limit),
    });
  }

  function search(needle) {
    needle = needle.trim().toLowerCase();
    if (needle.length < 2) return [];
    const hits = [];
    for (const [entity, base] of Object.entries(DATA.listings)) {
      for (const record of base.records) {
        if (!matches(base, record, needle)) continue;
        const exact = base.natural_key
          .some((key) => String(record.values[key]).toLowerCase() === needle);
        hits.push({
          entity,
          entity_label: base.label,
          subject_area: base.subject_area,
          mdm_id: record.mdm_id,
          label: record.label,
          title: record.title,
          rank: exact ? 0 : (record.label.toLowerCase().startsWith(needle) ? 1 : 2),
        });
      }
    }
    hits.sort((a, b) => a.rank - b.rank
      || a.label.toLowerCase().localeCompare(b.label.toLowerCase()));
    return hits.slice(0, 30);
  }

  function respond(body, status = 200) {
    return Promise.resolve({
      ok: status < 400,
      status,
      statusText: status < 400 ? 'OK' : 'Error',
      json: () => Promise.resolve(body),
    });
  }

  window.fetch = function previewFetch(url, options) {
    if (options && options.method && options.method !== 'GET') {
      return respond({
        error: 'This is a read-only preview. Raising or deciding a change '
             + 'request needs the live server (make serve).',
      }, 405);
    }
    const [rawPath, rawQuery] = String(url).replace(/^\\/api/, '').split('?');
    const params = new URLSearchParams(rawQuery || '');
    const parts = rawPath.split('/').filter(Boolean);
    const head = parts[0] || 'health';

    if (head === 'model' && parts.length === 1) return respond(DATA.model);
    if (head === 'overview') return respond(DATA.overview);
    if (head === 'quality') return respond(DATA.quality);
    if (head === 'glossary') return respond(DATA.glossary);
    if (head === 'change-requests') return respond(DATA.changeRequests);
    if (head === 'audit') return respond(DATA.audit);
    if (head === 'search') return respond({ query: params.get('q') || '', results: search(params.get('q') || '') });
    if (head === 'publications') {
      return respond({
        error: 'Publishing writes a receipt to the journal, so it needs the live server.',
      }, 405);
    }
    if (head === 'entities' && parts.length === 2) {
      const body = listing(parts[1], params);
      return body ? respond(body) : respond({ error: 'unknown entity' }, 404);
    }
    if (head === 'entities' && parts.length >= 3) {
      const body = detailFor(parts[1], parts.slice(2).join('/'));
      return body ? respond(body) : respond({ error: 'record not found' }, 404);
    }
    return respond({ error: 'no route for ' + rawPath }, 404);
  };
}());
"""


def capture() -> dict:
    model = model_mod.load(ROOT / "model")
    with tempfile.TemporaryDirectory() as tmp:
        db_path = str(Path(tmp) / "preview.db")
        conn = store.connect(db_path)
        store.init_schema(conn, model)
        loader.load_all(conn, model, ROOT / "seed", valid_from="2026-05-14")
        conn.close()

        api.Handler.model = model
        api.Handler.db_path = db_path
        api.Handler.log_message = lambda *args, **kwargs: None
        server = ThreadingHTTPServer(("127.0.0.1", 0), api.Handler)
        base = f"http://127.0.0.1:{server.server_address[1]}/api"
        threading.Thread(target=server.serve_forever, daemon=True).start()

        def get(path: str):
            with urlopen(base + path, timeout=180) as response:
                return json.loads(response.read())

        try:
            listings = {e.name: get(f"/entities/{e.name}?limit=1000") for e in model}
            details = {}
            for entity_name, payload in listings.items():
                for record in payload["records"]:
                    detail = get(f"/entities/{entity_name}/{record['mdm_id']}")
                    detail.pop("columns", None)  # identical to the listing's
                    details[record["mdm_id"]] = detail
            snapshot = {
                "model": get("/model"),
                "overview": get("/overview"),
                "quality": get("/quality"),
                "glossary": get("/glossary"),
                "changeRequests": get("/change-requests"),
                "audit": get("/audit?limit=300"),
                "listings": listings,
                "details": details,
            }
        finally:
            server.shutdown()
            server.server_close()
    return snapshot


def build(out: Path) -> None:
    snapshot = capture()
    shell = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    body = shell.split("<body>", 1)[1].split("</body>", 1)[0]
    body = body.replace('<script src="/app.js"></script>', "")

    captured = store.today()
    parts = [
        "<title>Noi Bai MDM Console</title>",
        "<style>",
        (ROOT / "web" / "styles.css").read_text(encoding="utf-8"),
        LAYOUT_OVERRIDES,
        "</style>",
        BANNER.format(captured=captured),
        body,
        "<script>window.__MDM_SNAPSHOT__ = "
        + json.dumps(snapshot, separators=(",", ":")).replace("</", "<\\/")
        + ";</script>",
        "<script>" + SHIM + "</script>",
        "<script>" + (ROOT / "web" / "app.js").read_text(encoding="utf-8") + "</script>",
    ]
    out.write_text("\n".join(parts), encoding="utf-8")
    size = out.stat().st_size
    print(f"wrote {out} — {size // 1024} KB "
          f"({len(snapshot['details'])} records, {len(snapshot['listings'])} entities)")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(ROOT / "preview.html"))
    args = parser.parse_args()
    build(Path(args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
