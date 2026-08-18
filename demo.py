#!/usr/bin/env python3
"""End-to-end walkthrough of the governed change lifecycle.

Scenario: Pier B stand B05 is the only code F stand on the north apron. Works
planned for the 2027 summer season reduce it to code E for six months, and the
airport must be able to answer, at any later date, both "what was true on stand
B05 in June 2027" and "what did we believe about it when we published the AIP
supplement in January".

Run with:  PYTHONPATH=src python3 demo.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from mdm import loader, model as model_mod, quality, store  # noqa: E402

STAND_PATH = ["VVNB", "APRON_T2", "32"]


def rule(title: str) -> None:
    print(f"\n\033[1m{title}\033[0m\n" + "-" * len(title))


def show(conn, model, business_date: str, system_time: str | None = None) -> None:
    entity = model["aircraft_stand"]
    mdm_id, _, _ = store.resolve_path(conn, model, "aircraft_stand", STAND_PATH)
    rows = [
        r for r in store.as_of(conn, entity, business_date, system_time)
        if r["mdm_id"] == mdm_id
    ]
    if not rows:
        print(f"  {business_date}: no published version")
        return
    row = rows[0]
    stamp = f" (as believed at {system_time})" if system_time else ""
    print(f"  {business_date}{stamp}: v{row['version_no']} "
          f"code {row['max_aerodrome_reference_code']}, "
          f"span {row['max_wingspan_m']} m, "
          f"{row['boarding_bridge_count']} bridges, "
          f"{row['lifecycle_state']}")


def main() -> int:
    model = model_mod.load()
    conn = store.connect(":memory:")
    store.init_schema(conn, model)

    rule("1. Load the design baseline")
    results = loader.load_all(conn, model, valid_from="2026-05-14")
    print(f"  {sum(t['created'] for t in results.values())} records across "
          f"{len(results)} entities, effective the AIRAC cycle of 2026-05-14")
    show(conn, model, "2026-06-01")

    rule("2. An ungoverned write to a GOVERNED entity is refused")
    stand = store.current_row(
        conn, model["aircraft_stand"],
        store.resolve_path(conn, model, "aircraft_stand", STAND_PATH)[2],
    )
    downgraded = {name: stand[name] for name in model["aircraft_stand"].attribute_names}
    downgraded.update({"max_aerodrome_reference_code": "4C", "max_wingspan_m": 36.0,
                       "boarding_bridge_count": 1})
    try:
        store.upsert(conn, model, "aircraft_stand", downgraded, valid_from="2027-03-01")
    except store.StoreError as exc:
        print(f"  refused: {exc}")

    rule("3. A change request cannot be approved by the person who raised it")
    store.open_change_request(
        conn, "CR-2027-018", "Downgrade stand 32 to code C for apron works",
        "aircraft_stand",
        "Concourse D apron slab replacement removes the code E wingtip clearance "
        "and the second boarding bridge between 1 March and 1 September 2027.",
        requested_by="ops.data.steward",
    )
    try:
        store.decide_change_request(conn, "CR-2027-018", True, "ops.data.steward")
    except store.StoreError as exc:
        print(f"  refused: {exc}")

    rule("4. Approved by the accountable authority, then applied")
    store.decide_change_request(
        conn, "CR-2027-018", True, "aerodrome.safety.manager",
        "Approved subject to publication in the AIRAC 2027-03 supplement.",
    )
    result = store.upsert(conn, model, "aircraft_stand", downgraded,
                          valid_from="2027-03-01", actor="ops.data.steward",
                          change_request="CR-2027-018")
    print(f"  {result['outcome']} as version {result['version_no']}")
    believed_before_reinstatement = store.now_utc()

    rule("5. Business time: the same record, three different dates")
    show(conn, model, "2026-06-01")
    show(conn, model, "2027-06-01")

    rule("6. The works finish early, so the reinstatement is recorded")
    reinstated = dict(downgraded)
    reinstated.update({"max_aerodrome_reference_code": "4E", "max_wingspan_m": 65.0,
                       "boarding_bridge_count": 2})
    store.upsert(conn, model, "aircraft_stand", reinstated, valid_from="2027-08-01",
                 actor="ops.data.steward", change_request="CR-2027-018")
    show(conn, model, "2027-06-01")
    show(conn, model, "2027-09-01")

    rule("7. System time: what we believed before the reinstatement was known")
    show(conn, model, "2027-09-01", believed_before_reinstatement)
    show(conn, model, "2027-09-01")
    print("\n  Both answers are correct. An extract published in the left-hand "
          "state\n  can be regenerated exactly, which is what makes the audit "
          "trail hold up.")

    rule("8. Full version history")
    mdm_id, _, _ = store.resolve_path(conn, model, "aircraft_stand", STAND_PATH)
    for version in store.history(conn, model["aircraft_stand"], mdm_id):
        live = "live " if version["is_current"] else "super"
        print(f"  v{version['version_no']} {live} business "
              f"{version['valid_from']}..{version['valid_to']}  "
              f"code {version['max_aerodrome_reference_code']}  "
              f"cr={version['change_request']}")

    rule("9. Quality gate and hashed publication")
    report = quality.run(conn, model, persist=False)
    print(f"  errors {report['counts']['ERROR']}  "
          f"warnings {report['counts']['WARNING']}  "
          f"info {report['counts']['INFO']}  ->  "
          f"{'publishable' if report['passed'] else 'BLOCKED'}")
    for entity_name in ("aircraft_stand", "aircraft_type", "aerodrome"):
        published = store.publish(conn, model, entity_name, "2027-06-01", "demo")
        print(f"  {published['publication_id']:<58} "
              f"{published['record_count']:>3} records")

    rule("10. Which downstream systems consume this")
    for row in store.as_of(conn, model["source_system"], "2027-06-01"):
        if row["role"] in ("CONSUMER", "BIDIRECTIONAL"):
            print(f"  {row['system_code']:<10} trust rank {row['trust_rank']:<3} "
                  f"{row['name']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
