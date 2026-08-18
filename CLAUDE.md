# CLAUDE.md

Master data management for an airport's reference data, plus a web console over
it. Worked example: **Noi Bai International Airport**, Hanoi — ICAO `VVNB`, IATA
`HAN`. The baseline is a reconstruction at the AIRAC cycle effective 2026-05-14;
it is illustrative, not an AIP extract.

---

## The one rule that governs everything else

**`model/*.json` is the single source of truth.** The physical schema, the
validation rules, the API contract, the console's entire interface and the
published glossary are all *generated* from it.

Never hand-edit a generated file. These are outputs:

| File | Regenerate with |
| --- | --- |
| `db/schema.sql` | `make ddl` |
| `docs/canonical-data-model.md` | `make docs` |
| `docs/business-glossary.md` | `make docs` |
| `docs/standards-register.md` | `make docs` |
| `docs/data-quality-rules.md` | `make docs` |
| `tests/fixtures/api.json` | `make fixtures` |
| `preview.html` | `python3 tools/build_preview.py` |

`docs/governance-operating-model.md` is the **only** hand-maintained document in
`docs/`. It carries the stewardship model, syndication cadences and scope
boundaries, none of which are derivable from the model.

---

## No third-party dependencies. Ever.

Python 3.11+ stdlib and SQLite on the server; plain JavaScript in the browser.
No build step, no package manager, no lockfile. This is a deliberate constraint,
not an accident of the starting point — do not add a dependency to solve a
problem the stdlib already solves. If something genuinely needs one, raise it
rather than adding it.

---

## Commands

```bash
make all         # check → ddl → load → validate → docs → test
make check       # validate the canonical model itself
make load        # rebuild airport_mdm.db from seed/ (drops the existing DB)
make validate    # data quality gate; non-zero exit on any ERROR
make docs        # regenerate glossary, ER diagrams, standards, rule catalogue
make serve       # console + JSON API on :8080  (PORT=... to change)
make test        # both suites
make demo        # governed change walkthrough on the command line
```

Everything needs `PYTHONPATH=src`; the Makefile exports it. Direct CLI:
`python3 -m mdm.cli {check-model,ddl,init,load,validate,scorecard,get,history,publish,cr,docs,serve}`.

---

## Layout

```
model/*.json        canonical model — entities, terms, standards, rules
seed/*.csv          43 files, the illustrative VVNB baseline
src/mdm/
  model.py          loads and self-validates the canonical model
  ddl.py            schema generation
  store.py          bitemporal repository, change requests, publication
  quality.py        three-layer validation engine
  loader.py         CSV ingestion with readable key paths
  docs.py           glossary and ER diagram generation
  view.py           presentation layer — labels, columns, dashboards
  api.py            JSON API + static host for the console
  cli.py            command line interface
web/                the console: index.html, styles.css, app.js
tests/test_mdm.py   70 tests — model, store, quality, view, HTTP API
tests/test_web.mjs  17 tests — console rendering, in a vm with a DOM shim
tools/              build_preview.py, for a shareable single-file console
```

---

## Model conventions

Adding or changing an entity means editing `model/*.json`, then
`make check ddl docs test`. The console needs no change: its navigation, tables,
forms and glossary are all built from `/api/model`.

The model self-validates on load and **fails the build** if:

- a natural key part is not a mandatory attribute;
- a cited standard is not in the `standards_register` in `model/_meta.json`;
- a `code_list` or `target` names an entity that does not exist;
- a code list referenced by value has a multi-part natural key;
- a quality rule expression does not parse, or its id is not unique.

The unregistered-standard check is the one that stops the glossary rotting. If a
new standard is genuinely needed, add it to the register first.

Entity classes are `reference` (table prefix `ref_`) or `master` (`mst_`).
Change control is `GOVERNED`, `STEWARDED` or `SYNDICATED` — see the governance
document for what each demands.

---

## Store semantics — get these right

Bitemporal. Business time (`valid_from`/`valid_to`) is when a fact was true at
the airport; system time (`recorded_from`/`recorded_to`) is when the MDM believed
it. **Rows are never overwritten.** The only mutation is closing `recorded_to`.

`store.upsert` returns one of four outcomes, and the distinction matters:

- `created` — first version.
- `versioned` — a later `valid_from`. The world changed; the prior version is
  bounded and both stay queryable.
- `corrected` — the same `valid_from`. The world did not change; the MDM was
  wrong. The prior belief stays visible on the system-time axis.
- `unchanged` — identical values, no version written. Without this a nightly
  syndication job would write a version per record per night.

Backdating a `valid_from` earlier than the live version's is refused. Publishing
an `ACTIVE` version of a `GOVERNED` entity without an approved change request is
refused. Approving your own change request is refused — segregation of duties is
enforced in `store.decide_change_request`, in code, not policy. Do not add a
bypass for convenience.

Referential integrity is **not** expressed as SQL foreign keys, deliberately: a
referent is a set of time-sliced rows, so "does this reference resolve" is a
question about a business date that a static constraint cannot ask. `quality.py`
enforces it across the whole of the referring record's validity window, allowing
for a referent split across consecutive versions.

---

## Quality gate

Three layers, all model-driven: structural (`STRUCT-*`, derived from attribute
declarations), referential (`REF-*`), and declarative domain rules per entity.
`ERROR` blocks publication, `WARNING` is tracked, `INFO` is advisory.

**The seed must load clean.** `TestSeedData.test_seed_passes_every_error_level_rule`
asserts zero errors. If a rule starts failing, work out whether the data or the
*rule* is wrong before changing either — one rule in this repo was wrong, not the
data it flagged.

---

## Seed CSV conventions

- A `ref` attribute is written as the target's natural key path, `|`-separated:
  `VVNB|T1` for Terminal 1, `VVNB|APRON_T2|32` for a stand. Resolved recursively
  on load. **Stewards never type a UUID.**
- A `code` attribute is the plain standard value: `VN`, `VND`, `4E`.
- Polymorphic references use the `<x>_entity` / `<x>_mdm_id` column pair; the
  sibling names the target entity. `operating_hours` is the only user.
- **Quote any field containing a comma.** Several definition columns do. An
  unquoted comma silently shifts every following column.

---

## Console conventions

- Build DOM with the `h()` helper, never `innerHTML`. A stored value containing
  markup must render as text; there is a test for it.
- Use the shared `dataTable(headers, rows)` helper for tables. Hand-nesting
  `h()` calls five levels deep to build a `<table>` is how an unbalanced-paren
  bug got in here once.
- **No identifiers in the interface.** References render as natural key paths and
  link through. A test asserts no UUID appears in any label, across every entity.
- List state (search, sort, page) lives in the URL hash so a view is linkable.
- Style through the CSS tokens on `:root`. Never declare a colour only inside a
  media or `[data-theme]` block — that is how a page ends up rendering one
  theme's text on the other theme's ground.
- The console is read-only except for the change-request workflow. Do not add a
  record-editing path; changes are supposed to go through governance.

---

## Testing

```bash
make test-py     # PYTHONPATH=src python3 -m unittest discover -s tests
make test-web    # node tests/test_web.mjs
```

`tests/test_web.mjs` runs the real `web/app.js` inside a `vm` with a minimal DOM
shim, against **captured real API payloads** in `tests/fixtures/api.json`. That
means a change to a server payload shape breaks a test rather than silently
breaking the console. **After changing `view.py`, `api.py` or any seed file, run
`make fixtures`** or the console tests will be asserting against a stale contract —
the fixtures embed record counts, so adding a single seed row is enough to break
them.

### Assertions coupled to the seed baseline

Change a row count or a designator and these fail. They are deliberate — the
alternative is tests that assert nothing — so retarget them rather than loosening
them:

| Where | Coupled to |
| --- | --- |
| `test_the_aerodrome_is_mastered` | `VVNB`, reference code `4E` |
| `test_publication_is_hashed_and_reproducible` | 29 aircraft types |
| `test_listing_filters_sorts_and_pages` | 29 aircraft types; `A388` has the widest span |
| `test_model_and_overview` | 1,018 total records |
| `test_entity_listing_and_detail` | 38 aircraft stands |
| `test_labels_spell_out_nested_references`, `test_references_are_resolved_to_readable_values`, `test_detail_reports_incoming_references` | MARS stand `VVNB / APRON_T2 / 32`, which must keep both a gate association and a compatibility ruling |
| `test_search_does_not_match_identifiers_by_substring` | cargo stand `C51` — **keep a designator whose characters are all hexadecimal**, or the test stops proving anything |
| `test_search_ranks_an_exact_code_first` | airline `HVN` |
| `test_web.mjs` `Showing 1–5 of 38` | 38 aircraft stands |
| `test_web.mjs` `VVNB / APRON_T1` | The fixture captures stands sorted by designator **as text**, so stand `11` on `APRON_T1` is first. Renaming or renumbering the T1 stands changes it. |

---

## Seed data is illustrative

`seed/` is a complete, internally consistent baseline modelled on Noi Bai — enough
to exercise the model end to end. It is **not** an authoritative extract:
coordinates, declared distances, stand and gate inventories, capacities and
organisation identifiers are approximate reconstructions, and tax identifiers and
LEIs are deliberately non-real. Do not present it as real airport or corporate
data. Every `SYNDICATED` entity must be replaced by its real feed (cadences in the
governance document) before any operational use.

### Three enumerations encode the jurisdiction, not the structure

If the worked example is ever moved to another State, these have to be revisited
in `model/*.json` before the CSVs make sense. Nothing in the seed files reveals
that; only trying to express a terminal does.

- `traffic_capability` — `DOMESTIC` / `INTERNATIONAL` / `SWING` / `ALL`. A
  Schengen-area aerodrome needs a third regime here; Vietnam does not.
- `country.is_visa_exempt` — Vietnamese entry-visa exemption. Drives the border
  post's document check. Was `is_schengen` when the example was Dutch.
- `car_park.park_type` — includes `MOTORCYCLE`, which a Vietnamese airport needs
  and most European ones do not.

### Two absences that are correct, not gaps

- `seed/de_icing_pad.csv` is **header-only**. A subtropical aerodrome has no
  de-icing infrastructure; an entity with zero records is the honest statement, and
  loader, quality engine and console all handle it. Its scorecard row reads
  `completeness_pct` 0.0, which looks like a defect and is not — `view.overview`
  already excludes zero-record entities from the average.
- **Terminal 1 has no border control post**, because it handles no international
  traffic. No rule requires one.

---

## Reference

- `docs/governance-operating-model.md` — stewardship, change control, survivorship, scope boundaries
- `docs/business-glossary.md` — every canonical term with its standard
- `docs/data-quality-rules.md` — the full rule catalogue
- `handoff.md` — current state and open items
