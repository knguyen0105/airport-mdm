# Airport Reference Data MDM

A master data management system for an airport's reference data, built on a
canonical data model with standards-based terms and definitions — with a web
console for browsing, validating and governing it.

The worked example is **Noi Bai International Airport**, Hanoi (ICAO `VVNB`, IATA
`HAN`): two parallel runways, a domestic Terminal 1 and an international
Terminal 2. The baseline in `seed/` is a reconstruction of its reference data at
the AIRAC cycle effective 14 May 2026 — approximate by design, so that it can be
complete and internally consistent without claiming to be an AIP extract. The
*model*, the standards and the machinery are real and are what transfer to an
actual programme.

No third-party dependencies anywhere: Python 3.11+ and SQLite on the server,
plain JavaScript in the browser. No build step.

---

## The central idea

`model/*.json` is the single source of truth. The physical schema, the
referential and quality rules, the REST contract and the published business
glossary are **all generated from it**.

```
                       ┌──────────────────────┐
                       │   model/*.json       │
                       │  canonical model:    │
                       │  entities, terms,    │
                       │  standards, rules    │
                       └──────────┬───────────┘
             ┌──────────┬─────────┼──────────┬────────────┐
             ▼          ▼         ▼          ▼            ▼
        db/schema   validation  REST      business    ER diagrams
          .sql       engine    contract   glossary
```

A business glossary that lives in a document drifts from the system within a
quarter. Here the definition a steward reads is byte for byte the definition the
validation engine enforces, because there is only one copy of it.

---

## Quick start

```bash
export PYTHONPATH=src

python3 -m mdm.cli check-model                  # validate the model itself
python3 -m mdm.cli ddl --out db/schema.sql      # generate the physical schema
python3 -m mdm.cli load --valid-from 2026-05-14 # create the DB and load the baseline
python3 -m mdm.cli validate                     # run the data quality gate

python3 -m mdm.cli serve                        # console on http://127.0.0.1:8080
```

Or through the Makefile: `make load validate serve`, and `make all` for the
whole pipeline including docs and tests.

---

## The web console

`make serve` puts the whole model behind a conventional data-console interface:
persistent left navigation grouped by subject area, a global search, a data
table with sorting, filtering, column selection and paging, and a record page
with tabbed detail.

| View | What it is for |
| --- | --- |
| **Dashboard** | Headline totals, the quality gate outcome, a card per subject area with per-entity record counts and completeness, recent change requests and recent activity. |
| **Browse** | Any of the 43 entities as a sortable, filterable table. Column choice and page size persist per entity; search, sort and page live in the URL, so a view can be bookmarked or pasted to a colleague. |
| **Record** | Every attribute with its business term and definition, then tabs for version history, quality findings, incoming references, source-system crosswalk and the audit journal. |
| **Data quality** | Gate status, the per-entity scorecard, and every finding filterable by severity and entity, each linking to the offending record. |
| **Change requests** | The governed queue, with approve and reject actions. The server refuses a self-approval, and the console surfaces that refusal rather than hiding it. |
| **Audit trail** | The append-only journal. |
| **Glossary / Model** | Every canonical term, and the entity list and standards register. |

Three details worth knowing:

- **No identifiers in the interface.** A reference renders as the target's
  natural key path — stand 32 is `VVNB / APRON_T2 / 32`, not a UUID — and it is
  a link through to that record. Nesting is resolved recursively, so operating
  hours read as `security_checkpoint / VVNB / T1 / CP-A / 1 / 1`.
- **Time travel is a first-class control.** The *As at* date in the top bar
  re-reads every list against that business date, with a banner so nobody
  mistakes a historical view for today's.
- **Read-only, except the governed path.** The console cannot edit a record.
  It can raise and decide change requests, because that is the route a change is
  supposed to take.

Keyboard: `/` or `⌘K` focuses search, `↑`/`↓` move through results, `Esc`
dismisses. Light and dark follow the system and can be toggled.

### Sharing it without a server

```bash
python3 tools/build_preview.py --out preview.html
```

bundles the real `web/app.js` with a snapshot of its API into one HTML file that
opens straight from disk. Browsing, sorting, filtering, paging, record tabs and
search all work; the write path and the as-at control need the server, and the
page says so rather than pretending otherwise.

### JSON API

The console is a client of a documented API; anything it shows is available
directly.

```bash
curl localhost:8080/api/model
curl localhost:8080/api/overview
curl 'localhost:8080/api/entities/runway_direction?business_date=2027-06-01'
curl 'localhost:8080/api/entities/aircraft_stand?q=C51&sort=designator&limit=10'
curl localhost:8080/api/quality
curl localhost:8080/api/search?q=VVTS
curl localhost:8080/api/publications/aircraft_type   # hashed snapshot
```

### Command line

```bash
python3 -m mdm.cli scorecard                    # per-entity quality scorecard
python3 -m mdm.cli docs                         # regenerate glossary and diagrams
python3 -m mdm.cli history aircraft_stand 'VVNB|APRON_T2|32'
python3 demo.py                                 # governed change walkthrough
```

---

## What is modelled

43 entities across four subject areas, 289 attributes, 24 cited standards,
1,018 seeded records.

| Subject area | Entities | Basis |
| --- | --- | --- |
| **Global Reference Data** | country, currency, language, unit of measure, time zone, airport, airline, aircraft type, wake turbulence category, aerodrome reference code, surface composition, service type, movement type, traffic type, delay code, baggage status, season, slot coordination level | ISO 3166/4217/639, IANA tzdb, UN/CEFACT Rec 20, ICAO Doc 7910/8585/8643/4444, IATA Res 762/763, SSIM, AHM 730, RP 1745, WSG |
| **Aerodrome Infrastructure** | aerodrome, terminal, pier, runway, runway direction, taxiway, apron, aircraft stand, boarding gate, gate/stand association, stand/aircraft compatibility, check-in desk, baggage reclaim, baggage make-up, security checkpoint, border control post, de-icing pad, car park, lounge | AIXM 5.1, ICAO Annex 14/15, ACRIS semantic model, ICAO Doc 9303 |
| **Business Partner** | organization, airline operation, handling licence | ACRIS, IATA AHM 810 SGHA Annex A, ISO 17442 LEI |
| **Operational Reference** | handling service, operating hours, source system | IATA AHM 810, ACRIS |

Full definitions: [`docs/business-glossary.md`](docs/business-glossary.md).

### Modelling decisions worth knowing about

- **ICAO codes are the master keys, not IATA.** IATA recycles two-character
  airline designators once a carrier ceases, and not every aerodrome has a
  three-character location identifier. ICAO designators are neither recycled nor
  optional. The IATA codes are held as attributes.
- **Aircraft/infrastructure compatibility runs through the ICAO Annex 14
  reference code.** Aircraft requirements and infrastructure capability are both
  expressed in the same code, so compatibility becomes a comparison rather than
  a judgement — with an explicit `stand_aircraft_compatibility` entity for the
  exceptions and conditions that dimensions alone cannot express.
- **Gate and stand are separate entities** joined by an explicit association.
  Most gates here do share a number with their stand, which is exactly the trap:
  gate 32 also serves sub-stands 32L and 32R, and gates 33 and 34 serve no
  adjacent stand at all because they bus to the remote apron.
- **Traffic capability is on every passenger-facing resource.** Whether a pier,
  gate or reclaim unit can serve domestic traffic, international traffic or both
  is a compliance constraint, not a statistic, and it determines what the
  allocation engine may legally do. The permitted values are jurisdictional: a
  Vietnamese aerodrome splits `DOMESTIC` / `INTERNATIONAL`, where a Schengen-area
  one would need a third regime.
- **MARS stands name their siblings.** A stand that can host one large aircraft
  or two smaller ones must never be allocated in both modes at once, so the
  mutual exclusion is mastered rather than inferred.

---

## What the platform does

**Bitemporal storage.** Business time (`valid_from`/`valid_to`) answers *what was
true at the airport on date D*. System time (`recorded_from`/`recorded_to`)
answers *what did the MDM believe at instant T*. Rows are never overwritten, so
any past publication can be regenerated exactly — the underlying requirement
behind ICAO Annex 15 traceability obligations.

**Governed change.** `GOVERNED` entities cannot be published without an approved
change request, and the approver cannot be the requester. That two-person rule is
enforced in code, not policy, because it is the control most likely to be skipped
under pressure and the hardest to detect afterwards.

**Three-layer quality engine.** Structural rules derived from the attribute
declarations; referential rules that resolve each reference across the whole of
the referring record's validity window; and declarative domain assertions
(TODA ≥ TORA, a contact stand has a boarding bridge, a MARS stand names its
siblings). `ERROR` blocks publication; `WARNING` is tracked.

**Crosswalk and survivorship.** Source systems keep their own keys in `mdm_xref`;
`source_system.trust_rank` decides deterministically which value survives when
two contributors disagree.

**Hashed publication.** Every snapshot is recorded with a SHA-256 content hash,
so a consumer can prove which version it received.

See [`docs/governance-operating-model.md`](docs/governance-operating-model.md)
for stewardship, the change workflow, syndication cadences and scope boundaries.

---

## Layout

```
model/                      canonical model — the single source of truth
  _meta.json                standards register, datatypes, governance block
  global_reference.json     external code lists
  aerodrome_infrastructure.json
  business_partner.json
  operational_reference.json
seed/                       43 CSV files, the illustrative VVNB baseline
db/schema.sql               generated physical schema
src/mdm/
  model.py                  loads and self-validates the canonical model
  ddl.py                    schema generation
  store.py                  bitemporal repository, change requests, publication
  quality.py                three-layer validation engine
  loader.py                 CSV ingestion with readable key paths
  docs.py                   glossary and ER diagram generation
  view.py                   presentation layer: labels, columns, dashboards
  api.py                    JSON API and static host (stdlib http.server)
  cli.py                    command line interface
web/                        the console — no framework, no build step
  index.html                app shell
  styles.css                token-driven theme, light and dark
  app.js                    router, views, tables, search, modals
docs/                       generated, except governance-operating-model.md
tests/test_mdm.py           70 tests: model, store, quality, view, HTTP API
tests/test_web.mjs          17 console rendering tests
tests/capture_fixtures.py   regenerates the console test payloads
tools/build_preview.py      bundles the console into one shareable HTML file
demo.py                     governed change walkthrough
```

---

## Extending it

Add an entity or attribute to `model/*.json`, then:

```bash
make check ddl docs test
```

The console needs no change: its navigation, tables, forms and glossary are all
built from `/api/model`, so a new entity appears with its terms, its column
definitions and its governance posture already in place. Re-run
`make fixtures` if a payload shape changed, so the console tests keep testing
what the server actually returns.

The model self-validates on load: natural key parts must be mandatory
attributes, every cited standard must be in the register, every code list
reference must resolve, and every rule expression must parse. An unregistered
standard citation fails the build, which is what stops a glossary rotting.

## Caveat on the seed data

`seed/` is an illustrative baseline modelled on Noi Bai — enough to exercise the
model end to end, and internally consistent, but **not** an authoritative extract.
Coordinates, declared distances, stand and gate inventories, capacities and
code-list contents are approximate reconstructions; tax identifiers and Legal
Entity Identifiers are deliberately non-real placeholders. Do not present any of
it as real airport or corporate data. Before production use, replace each
`SYNDICATED` entity with its real feed per the cadence table in the governance
document.

Two Vietnam-specific consequences show up in the data. `traffic_capability` is
`DOMESTIC` / `INTERNATIONAL` rather than a Schengen split, so Terminal 1 carries
no border control post at all. And `seed/de_icing_pad.csv` is header-only: a
subtropical aerodrome has no de-icing infrastructure, and an entity with zero
records is the honest way to say so.
