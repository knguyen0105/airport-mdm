# Governance Operating Model

This document is hand-maintained. Everything else in `docs/` is generated from
`model/*.json` and must not be edited directly.

Noi Bai International Airport, Hanoi (ICAO `VVNB`, IATA `HAN`) is the worked
example. The baseline in `seed/` is the state of its reference data at the AIRAC
cycle effective **14 May 2026**; the aerodrome itself has been operating since
1978, so this is a *migration* baseline rather than a greenfield one — every
value has to be traceable to the source it was taken from. This document sets
out who decides what, how a change reaches a consumer, and what happens when two
systems disagree.

---

## 1. Why an MDM rather than a shared database

Airport data has three properties that ordinary application databases handle
badly, and each one drove a specific design decision.

**It is time-dependent in two directions at once.** A stand closes for
resurfacing on a future date that is known months ahead; a coordinate is
discovered to have been wrong for the past six months. The first is a change in
*business time*, the second in *system time*, and an extract published to the
State AIP has to be reproducible on both axes. Every entity is therefore
bitemporal — see §4.

**It is safety-relevant.** Declared runway distances, stand compatibility and
pavement strength feed decisions that affect aircraft. ICAO Annex 15 makes the
State responsible for the accuracy and traceability of published aeronautical
data. So infrastructure entities are under `GOVERNED` change control: a value
cannot reach consumers without an approved change request and a second pair of
eyes (§3).

**It is externally standardised.** Country codes, airline designators, aircraft
types, delay codes and handling services are all defined by bodies outside the
airport. The airport's job is to *syndicate* them faithfully, not to author
them. Those entities are `SYNDICATED` and the MDM refuses to be the place where
someone invents a private variant (§6).

---

## 2. Accountability

| Role | Held by | Accountable for |
| --- | --- | --- |
| Data Owner | Chief Operating Officer | The airport's data policy; arbitrates escalated disputes between stewards. |
| Reference Data Steward | Data Governance Office | Global Reference Data. Syndication from ISO, ICAO, IATA and IANA feeds; ensures no local variant is introduced. |
| Airport Operations Data Steward | Head of Airside Operations | Aerodrome Infrastructure and Operational Reference. Authors and maintains the physical estate. |
| Commercial Data Steward | Head of Aviation Development | Business Partner. Organisations, airline operations, handling licences. |
| Aerodrome Safety Manager | Accountable Manager (Annex 14) | Approves every `GOVERNED` change touching the movement area. Cannot be the requester. |
| Data Custodian | IT Platform Team | Runs the MDM, its integrations and its backups. Holds no authority over content. |

Stewardship is assigned per subject area in `model/_meta.json` and stamped onto
every record at write time, so the accountable role is visible on the record
itself rather than looked up in a wiki that has drifted.

---

## 3. Change control

Three levels, declared per entity in the model.

| Level | Entities | Requires |
| --- | --- | --- |
| `GOVERNED` | Aerodrome, terminal, pier, runway, runway direction, taxiway, apron, aircraft stand, boarding gate, security checkpoint, border control post, de-icing pad, gate/stand and stand/aircraft rulings, handling licence | An approved change request, approved by someone other than the requester. |
| `STEWARDED` | Check-in desks, baggage units, car parks, lounges, organizations, airline operations, operating hours, source systems | A named steward. No formal request. |
| `SYNDICATED` | All external code lists | Accepted from the authoritative feed. Never authored locally. |

### Lifecycle

```
DRAFT ──submit──> PENDING_APPROVAL ──approve──> ACTIVE ──supersede──> DEPRECATED ──> RETIRED
                        │                                                  │
                        └──────────── reject ────> DRAFT                   └── still readable
                                                                                for past dates
```

Only `ACTIVE` and `DEPRECATED` records are published. `DEPRECATED` means "do not
use for new references but existing references remain valid"; the quality engine
raises a `REF-DEPRECATED` warning against anything that still points at one, so
the backlog of stale references is visible rather than theoretical.

### The two-person rule is enforced, not documented

`store.decide_change_request` refuses an approval from the requester. This is the
one governance control that is worth enforcing in code rather than in policy: it
is the control most likely to be quietly skipped under time pressure, and the one
whose absence is hardest to detect afterwards.

### AIRAC alignment

Aeronautical data changes take effect on AIRAC cycle dates. The `valid_from` of a
`GOVERNED` change should be an AIRAC effective date, and `aerodrome.aip_effective_date`
records which cycle the published record reflects. The MDM does not enforce this
— cycle dates are external — but the discipline keeps the MDM and the State AIP
in step, which is the point.

---

## 4. Bitemporality

Every entity carries four temporal columns:

| Axis | Columns | Answers |
| --- | --- | --- |
| Business time | `valid_from`, `valid_to` | What was true at the airport on date D? |
| System time | `recorded_from`, `recorded_to` | What did the MDM believe at instant T? |

Rows are never overwritten. The only mutation is closing `recorded_to` on a
superseded row. That constraint is what makes a past publication reproducible
byte for byte: `as_of(entity, business_date, system_time)` will return exactly
what a consumer received, however many corrections have been recorded since.

Three write outcomes are distinguished, and the difference matters:

- **Version** — a new `valid_from` later than the live one. The world changed.
  The prior version is bounded and both remain queryable.
- **Correction** — the same `valid_from`. The world did not change; the MDM was
  wrong. The prior belief stays visible on the system time axis.
- **Unchanged** — identical values. No version is created. Without this, a nightly
  syndication job would create a version per record per night and the history
  would become unreadable within a month.

Backdating a `valid_from` earlier than the live version's is refused. Rewriting
the past is a correction and must be made deliberately, against the version it
actually affects.

---

## 5. Identity, matching and survivorship

**Identifiers.** `mdm_id` is a UUID derived once, at creation, from the entity
name and natural key. Deriving rather than randomising makes a reload of the same
baseline reproduce the same identifiers, so environments stay comparable. The
identifier is *not* recomputed if a natural key is later corrected — it outlives
the values it was built from, which is the entire purpose of a surrogate key.

**Why ICAO codes are the master keys.** IATA recycles two-character airline
designators after a carrier ceases trading, and IATA three-character location
identifiers do not exist for every aerodrome. ICAO designators are neither
recycled nor optional. So `airline` is keyed on `icao_designator` and `airport`
on `icao_code`, with the IATA codes held as attributes. Getting this backwards is
the single most common way an airport's reference data acquires a defect that is
expensive to unwind years later.

**Crosswalk.** `mdm_xref` maps each contributing system's local key to the
`mdm_id`, with a confidence and a match method (`DETERMINISTIC`, `PROBABILISTIC`,
`MANUAL`). Sources keep their own keys; nobody is asked to renumber.

**Survivorship.** `source_system.trust_rank` orders contributors, 1 being most
authoritative. Where two systems supply different values for the same attribute,
the lower rank wins:

| Rank | System | Rationale |
| --- | --- | --- |
| 1 | Vietnam AIP, published by VATM | Legally published aeronautical data. Authoritative for the movement area. |
| 2 | AODB, GIS, CAAV slot system | Operational systems of record for their own domain. |
| 3 | SSIM feed, ERP | Authoritative for schedules and legal party data respectively. |
| 4+ | CMMS, BHS, billing, displays | Consumers, or contributors of narrow attributes only. |

A steward's manual entry is recorded with `source_system = 'MDM'` and always
wins, because a steward overriding a feed is an explicit act with an audit
record behind it.

---

## 6. Syndication of external code lists

`SYNDICATED` entities are refreshed from their authoritative source on the cadence
below. The MDM versions what it receives and never edits it.

| Entity | Source | Cadence |
| --- | --- | --- |
| `country`, `currency`, `language` | ISO | On ISO amendment |
| `country.is_visa_exempt` | Government resolution on visa exemption, via CAAV | On amendment of the exemption list |
| `time_zone` | IANA tzdb | On tzdb release |
| `unit_of_measure` | UN/CEFACT Rec 20 | Annually |
| `airport` | ICAO Doc 7910 / IATA coding directory | Monthly |
| `airline` | ICAO Doc 8585 / IATA Res 762 | Monthly |
| `aircraft_type` | ICAO Doc 8643 | Quarterly |
| `delay_code` | IATA AHM 730 | On AHM revision |
| `handling_service` | IATA AHM 810 SGHA Annex A | On SGHA revision |
| `service_type`, `season` | IATA SSIM / WSG | Per season |
| `surface_composition` | AIXM 5.1 code list | On AIXM release |

**One attribute breaks the pattern, and it is worth being explicit about.**
`country` is `SYNDICATED` from ISO 3166-1, but `country.is_visa_exempt` is not an
ISO fact — the visa-exemption list is set by government resolution and amended
independently of the code list. So a syndicated entity carries one locally
determined attribute, which sits awkwardly against the rule that the MDM never
authors a syndicated value. Two honest options: keep it here with its own source
and cadence, as the row above does, or split it into a separate stewarded entity
keyed on country. The first is recorded because it is what the model does today;
the second is probably right if the number of such attributes ever reaches two.
An ISO refresh must not be allowed to blank it.

If a code the airport needs does not exist upstream, the answer is to raise it
with the standards body, not to add a local value. A local value in a syndicated
list is invisible to every partner who reads the same standard, and it will be
silently dropped the next time the feed is refreshed.

The seed files under `seed/` are an **illustrative baseline modelled on Noi Bai
International Airport**, sufficient to exercise the model end to end. Coordinates,
declared distances, stand and gate inventories, capacities and organisation
identifiers are approximate reconstructions, not an extract from the Vietnam AIP
or from ACV's systems. They must be replaced by the real feeds — the AIP for the
movement area, CAAV for the aerodrome certificate, ISO/ICAO/IATA for the code
lists — before production use.

---

## 7. Data quality

Three layers, all driven by the model — see `data-quality-rules.md` for the full
catalogue.

1. **Structural** (`STRUCT-*`) — nullability, length, format, range, enumeration.
   Derived automatically from the attribute declarations; never hand-written.
2. **Referential** (`REF-*`) — every reference must resolve *for the whole of the
   referring record's validity window*, allowing for the referent being split
   across consecutive versions. A static SQL foreign key cannot ask this
   question of time-sliced tables, which is why referential integrity is enforced
   by the engine rather than the database.
3. **Declarative** (per entity) — the domain assertions a type system cannot
   express: a contact stand must have a boarding bridge; TODA cannot be shorter
   than TORA; a MARS stand must name the stands it is mutually exclusive with.

**Severity contract.** `ERROR` blocks publication — the record cannot reach
`ACTIVE`. `WARNING` is reported to the steward and tracked but does not block.
`INFO` feeds completeness and enrichment metrics.

The gate runs in CI. A pull request that changes `model/` or `seed/` and leaves
any `ERROR` finding does not merge.

---

## 8. Publication and consumption

Consumers get a **read-only** interface. Writes go through the change-request
workflow; the value of mastering this data disappears the moment a downstream
system can quietly disagree with it.

- `GET /api/entities/{entity}?business_date=&system_time=` — the state on both axes.
- `GET /api/publications/{entity}?business_date=` — a snapshot with a SHA-256
  content hash, recorded in `mdm_publication`. A consumer can prove which
  snapshot it received, and the airport can regenerate it.
- Current-state SQL views `v_{entity}` for systems that only need today.

Stewards use the same API through the web console (`make serve`), which adds the
one write path the governance model permits: raising a change request and
deciding it. The console cannot edit a record directly, and it enforces nothing
itself — every refusal a steward sees, including a blocked self-approval, comes
from the server.

**Service levels.**

| Class | Publication latency after approval | Example consumers |
| --- | --- | --- |
| Safety-relevant infrastructure | Immediate, and never before the AIRAC effective date | AIP, VATM air traffic control, stand allocation |
| Operational resources | Within 15 minutes | AODB, resource allocation, baggage |
| Commercial and partner data | Next scheduled run, at most daily | ERP, billing, retail |

---

## 9. What is deliberately out of scope

Naming what an MDM does *not* master is as important as naming what it does,
because the boundary is where duplicate systems of record appear.

- **Flights and movements.** Transactional, high volume, owned by the AODB. The
  MDM masters the *reference data a flight points at* — aircraft type, airline,
  stand, gate, delay code — not the flight.
- **Slots.** Owned by the slot coordination system under the WSG. The MDM masters
  the coordination level and the seasons.
- **Real-time resource allocation.** Owned by the allocation engine. The MDM
  masters the resources and the compatibility rules the engine reasons over.
- **Passenger and employee personal data.** Different lawful basis, different
  retention, different access controls. It does not belong in a system whose
  design goal is to publish widely and retain forever.
- **Geometry.** Runway and stand *polygons* stay in the GIS, which is built for
  them. The MDM holds reference points and the dimensional attributes that drive
  decisions, and cites the GIS as the source of record for the rest.
