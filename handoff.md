# Handoff

**As of 2026-08-17.** Read `CLAUDE.md` first — it carries the standing rules.
This file is the perishable half: what state the work is in, what is verified,
and what is still open.

**If you are picking this up cold:** `make all` from a clean tree is the whole
proof, and it passes. Then `make serve` for the console or `make demo` for the
governed-change walkthrough on the command line. The worked example is Noi Bai
International Airport, Hanoi (`VVNB` / `HAN`) — rebased from a fictitious Dutch
aerodrome in the session of 2026-08-17, which is the most recent substantive
change and is written up in full below.

---

## State: green

`make all` passes end to end.

```
model is internally consistent           43 entities, 289 attributes, 24 standards, 44 rules
wrote db/schema.sql                      1,846 lines
loaded 1,018 records across 43 entities  valid_from 2026-05-14
quality gate                             0 errors, 29 warnings, 14 info — PASSED
tests                                    70 Python + 17 console, all passing
```

The 29 warnings are all `ORG-002` (organisations without a Legal Entity
Identifier) and the 14 info are all `STD-005` (remote, cargo and maintenance
stands without fixed power and preconditioned air) — both advisory by design,
not defects to chase.

---

## What was built

Three phases, all complete.

**1. The MDM.** A model-driven system where `model/*.json` is the single source
of truth and the physical schema, validation rules, API contract and published
glossary are all generated from it. Bitemporal store, governed change requests
with segregation of duties enforced in code, a three-layer quality engine,
crosswalk with trust-ranked survivorship, hashed publication.

**2. The web console.** `make serve` → a conventional data console over the
whole model: dashboard, browse, record detail with tabbed history/quality/
references/crosswalk/audit, quality report, change-request queue, audit trail,
glossary, model and standards. Plain JavaScript, no framework, no build step.

Shareable artifacts published this session (private until shared):

- Model and governance overview — https://claude.ai/code/artifact/2214c1cf-bc1a-4d91-8d8f-501228117304
- Browsable console preview — https://claude.ai/code/artifact/bbf28043-0119-406b-9f61-331eb8757be4

Regenerate the console preview with `python3 tools/build_preview.py`; it is
gitignored because it is a 3.1 MB build output. **The two artifact links above
predate the Noi Bai rebase and still show the old fictitious airport** — republish
them before sharing either one.

**3. Rebased onto Noi Bai (this session).** The worked example was a fictitious
Netherlands aerodrome, `XMBI`; it is now Noi Bai International Airport, Hanoi
(`VVNB` / `HAN`). See the section below for what that touched.

---

## The Noi Bai rebase

The baseline now describes **Noi Bai International Airport, Hanoi** — `VVNB` /
`HAN`, operator ACV, two parallel runways (11L/29R 3,200 m and 11R/29L 3,800 m),
a domestic Terminal 1 with lobbies A/B/E and an international Terminal 2 with
concourses C/D. `valid_from` stays 2026-05-14, reread as the AIRAC cycle of the
baseline snapshot rather than an opening date.

**Every seed file was rewritten except the pure standards lists** —
`aerodrome_reference_code`, `wake_turbulence_category`, `surface_composition`,
`unit_of_measure`, `movement_type`, `service_type`, `season`,
`slot_coordination_level`, `delay_code`, `baggage_status_code` and
`handling_service` are ICAO/IATA/ISO/UNECE content and are jurisdiction-neutral,
so they were left alone. The network is now Vietnamese domestic plus Hanoi's real
international destinations; the carriers, handlers (NIAGS, VIAGS, HGS), fuel
suppliers (SKYPEC, Petrolimex Aviation), cargo terminals (NCTS, ALS), VAECO,
VATM, CAAV, Immigration and Customs are the Noi Bai community.

**Three model changes were unavoidable**, because they encode jurisdiction, not
airport-independent structure:

1. `traffic_capability` is now `DOMESTIC` / `INTERNATIONAL` / `SWING` / `ALL`.
   `SCHENGEN` and `NON_SCHENGEN` cannot describe a Vietnamese aerodrome, and
   without `INTERNATIONAL` Terminal 2 has no correct value.
2. `country.is_schengen` became `country.is_visa_exempt` — whether ordinary
   passport holders of that country need a Vietnamese entry visa. Same role in
   the model (it drives the border-post document check); the Schengen version was
   simply the wrong question to ask at Noi Bai.
3. `car_park.park_type` gained `MOTORCYCLE`. A two-thousand-space motorbike park
   is a real and material facility at a Vietnamese airport and does not fit any
   existing type.

**Two consequences worth not mistaking for defects:**

- `seed/de_icing_pad.csv` is **header-only**. A subtropical aerodrome has no
  de-icing infrastructure, and an entity with zero records is the honest
  representation — the loader, quality engine and console all handle it. One
  cosmetic artifact: the scorecard shows `completeness_pct` 0.0 for it, which
  reads as a quality problem rather than "not applicable". `view.overview`
  already excludes zero-record entities from the average, so the dashboard total
  is unaffected; only that one cell is misleading.
- **Terminal 1 has no border control post at all**, because it handles no
  international traffic. Nothing in the model requires one, and its absence is
  the correct statement about the estate.

**One modelling limitation the rebase exposed.** `airline_operation.home_terminal`
is single-valued, but every Vietnamese carrier operates domestic flights from T1
*and* international flights from T2. The seed records T1 for all of them, which
is right by flight volume and wrong in the sense that half their operation is in
the other building. A real programme needs either a home terminal per traffic
type or a repeating structure here.

**Test fixtures that named old data were retargeted**, not deleted: the
substring-versus-identifier search test now uses cargo stand `C51` (still
hex-like, so it still proves the point), the reference-resolution tests use MARS
stand `VVNB / APRON_T2 / 32`, and the synthetic aerodrome in the governance tests
is `VVTT`.

---

## Known limitations

Ordered by how likely each is to bite.

**The console has never been seen in a real browser.** Tried twice now, most
recently on 2026-08-17 against `make serve` on port 8123: `curl` gets a normal
response, Chrome renders an error page for both `localhost` and `127.0.0.1`. So it
is an extension site-permission issue, not an application fault. Rendering is
verified instead by `tests/test_web.mjs`, which runs the real `app.js` in a `vm`
against captured API payloads, and by building and executing the standalone
preview. **Someone should open it in a browser and confirm the visual layout** —
that is the one check nothing here substitutes for, and it is cheap for a human
with a working browser.

**No authentication or authorisation.** The console asks who you are in a text
box and takes your word for it. The segregation-of-duties check compares two
strings, so it stops an accident, not an adversary. Anything beyond a prototype
needs real identity before it is exposed to more than one person.

**`APPLIED` is declared but never reached.** `mdm_change_request` has an
`APPLIED` state and an `applied_at` column that nothing writes. A request goes
`SUBMITTED → APPROVED` and stays there while records are written against it. If
you want the lifecycle to close properly, `store.upsert` should mark the request
applied on first use.

**Two views are current-state only, by design but asymmetrically.**
`view.overview` and `view.detail` ignore the business date — the scorecard and
quality engine run over `is_current` rows. The console works around this by not
showing the as-at banner on the dashboard or record page, so nothing lies to the
user, but the *lists* time-travel and those two views do not. Either make them
honour it or make the asymmetry explicit in the UI.

**No write path for records over HTTP.** The API can raise and decide change
requests, but the actual data change is CLI or Python only. That is a deliberate
governance stance, not an oversight — but it does mean a steward cannot complete
a change end to end from the console.

**Scale assumptions.** `view.search` and `quality.run` walk every published
record on every call — 1,018 today, and measured on 2026-08-17 that is 0.03 s for
`quality.run` and 0.11 s for the whole `make validate` including process start.
(An earlier note here guessed ~0.5 s; that was never measured.) SQLite in WAL mode
with a connection per request. Both are fine at this size and neither is fine at a
hundred times it. The quality report is memoised for 20 s in `view.py` and
invalidated on write.

**Seed data is illustrative.** Complete and internally consistent, but it is a
*reconstruction* of Noi Bai, not an extract from it: coordinates, declared
distances, PCN strings, stand and gate inventories, capacities, licence
references, tax identifiers and LEIs are approximate or deliberately non-real.
This matters more than it did when the airport was openly fictitious — the data
now looks authoritative. Never present it as real airport or corporate data.
Replace every `SYNDICATED` entity with its real feed before operational use —
cadences are in `docs/governance-operating-model.md` §6.

**Minor.** ER diagrams in `docs/canonical-data-model.md` only draw relationships
within a subject area; cross-area ones are listed in a table beneath. No CI
config is committed, though `make all` is exactly what a CI job should run.

---

## Suggested next steps

Roughly in the order I would take them.

1. **Open the console in a browser** and confirm the layout, both themes, and the
   responsive breakpoint at 860px. Everything else here is verified; this is not.
   Two attempts have failed for environment reasons, not code reasons — see the
   limitation above — so this wants a human with a working browser rather than
   another attempt from here.
2. **Republish the two shareable artifacts.** Both still show the old fictitious
   Dutch airport, so either link would now mislead anyone it is shared with. This
   is the cheapest item on the list and the only one that is actively wrong.
3. **Give `airline_operation` a home terminal per traffic type.** Every Vietnamese
   carrier operates domestic from T1 and international from T2, and the single
   `home_terminal` attribute cannot say so. This is the one place where the rebase
   found the model genuinely short, rather than merely Dutch.
4. **Close the change-request lifecycle** — set `APPLIED`/`applied_at` in
   `store.upsert` when a record is first written against an approved request.
5. **Decide the business-date story for the dashboard and record page** — either
   honour it or label it.
6. **Add a CI workflow** running `make all`. The quality gate already exits
   non-zero on any error, so it needs no new plumbing.
7. **Replace one syndicated feed for real** — `country` or `currency` is the
   cheapest — to prove the syndication path end to end rather than in principle.
   Note that `country.is_visa_exempt` is *not* in any upstream ISO feed; it is a
   local determination and will need a stated source of its own.
8. **Identity**, before this is shared with a second person.

---

## Three things worth knowing about how this went

**A quality rule can be wrong, not just the data.** `HSV-001` originally asserted
that a safety-critical handling service is always airside. SGHA section 4, load
control, disproves it: safety-critical, performed in an office. The rule was
replaced, not the data. When the gate fails, establish which side is wrong first.

**Search matched by substring against UUIDs.** Searching a stand designator that
happens to be hexadecimal — `B05` then, `C51` now — returned unrelated records,
because those characters appear inside plenty of identifiers. Identifiers now
match exactly (`view._matches`). Worth remembering if any other lookup path is
added, and worth keeping a hex-like designator in the seed so the test that
proves it stays meaningful.

**Rebasing the worked example is mostly a seed problem, but not entirely.** Three
enumerations in `model/*.json` turned out to encode the *jurisdiction* rather than
airport-independent structure, and no amount of care with the CSVs could have
found that; only trying to express Terminal 2 did. If this is ever rebased again,
expect the same class of surprise and look for it in the model first.
