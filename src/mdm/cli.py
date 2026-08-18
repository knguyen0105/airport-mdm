"""Command line interface to the airport MDM."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import ddl, docs, loader, model as model_mod, quality, store

DEFAULT_DB = "airport_mdm.db"


def _model(args: argparse.Namespace) -> model_mod.CanonicalModel:
    return model_mod.load(args.model_dir)


def _print(payload) -> None:
    print(json.dumps(payload, indent=2, default=str))


def cmd_validate_model(args) -> int:
    m = _model(args)
    entities = list(m)
    attributes = sum(len(e.attributes) for e in entities)
    rules = sum(len(e.quality_rules) for e in entities)
    print(f"{m.meta['model_name']} v{m.meta['model_version']}")
    print(f"  subject areas   {len(m.subject_areas)}")
    print(f"  entities        {len(entities)} "
          f"({sum(1 for e in entities if e.entity_class == 'reference')} reference, "
          f"{sum(1 for e in entities if e.entity_class == 'master')} master)")
    print(f"  attributes      {attributes}")
    print(f"  quality rules   {rules}")
    print(f"  standards cited {len(m.standards)}")
    print("model is internally consistent")
    return 0


def cmd_ddl(args) -> int:
    text = ddl.generate(_model(args))
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"wrote {args.out} ({len(text.splitlines())} lines)")
    else:
        sys.stdout.write(text)
    return 0


def cmd_init(args) -> int:
    m = _model(args)
    conn = store.connect(args.db)
    store.init_schema(conn, m)
    print(f"initialised {args.db} with {len(list(m))} entity tables")
    return 0


def cmd_load(args) -> int:
    m = _model(args)
    conn = store.connect(args.db)
    store.init_schema(conn, m)
    results = loader.load_all(conn, m, args.seed_dir, valid_from=args.valid_from)
    total = 0
    for name, tally in results.items():
        loaded = tally["created"] + tally["versioned"] + tally["corrected"]
        total += loaded
        flags = " ".join(f"{k}={v}" for k, v in tally.items() if v)
        print(f"  {name:34} {flags}")
    print(f"loaded {total} records across {len(results)} entities")
    return 0


def cmd_validate(args) -> int:
    m = _model(args)
    conn = store.connect(args.db)
    report = quality.run(conn, m, args.entity or None)
    counts = report["counts"]
    for finding in report["findings"]:
        if args.severity and finding["severity"] != args.severity:
            continue
        print(f"[{finding['severity']:<7}] {finding['entity']}.{finding['rule_id']} "
              f"{finding['natural_key'] or ''}: {finding['message']}")
    print(f"\nrun {report['run_id']}")
    print(f"  errors {counts['ERROR']}  warnings {counts['WARNING']}  "
          f"info {counts['INFO']}")
    print("  PASSED" if report["passed"] else "  FAILED: errors block publication")
    return 0 if report["passed"] else 1


def cmd_scorecard(args) -> int:
    m = _model(args)
    conn = store.connect(args.db)
    rows = quality.scorecard(conn, m)
    header = f"{'entity':34}{'recs':>6}{'complete':>10}{'conform':>9}{'err':>5}{'warn':>6}"
    print(header)
    print("-" * len(header))
    for row in sorted(rows, key=lambda r: (r["subject_area"], r["entity"])):
        print(f"{row['entity']:34}{row['records']:>6}"
              f"{row['completeness_pct']:>9.1f}%{row['conformity_pct']:>8.1f}%"
              f"{row['errors']:>5}{row['warnings']:>6}")
    return 0


def cmd_get(args) -> int:
    m = _model(args)
    conn = store.connect(args.db)
    entity = m[args.entity]
    rows = store.as_of(conn, entity, args.business_date, args.system_time)
    if args.key:
        rows = [r for r in rows
                if args.key in [str(r[p]) for p in entity.natural_key]]
    _print([dict(r) for r in rows])
    return 0


def cmd_history(args) -> int:
    m = _model(args)
    conn = store.connect(args.db)
    entity = m[args.entity]
    mdm_id, leftover, key_values = store.resolve_path(
        conn, m, args.entity, args.key.split(loader.REF_SEPARATOR)
    )
    if leftover:
        print(f"unused key parts: {leftover}", file=sys.stderr)
        return 1
    print(f"{entity.label} {'/'.join(str(v) for v in key_values)}  mdm_id={mdm_id}")
    versions = store.history(conn, entity, mdm_id)
    for version in versions:
        state = "live " if version["is_current"] else "super"
        print(f"v{version['version_no']} {state} business "
              f"{version['valid_from']}..{version['valid_to']} recorded "
              f"{version['recorded_from']}..{version['recorded_to']} "
              f"[{version['lifecycle_state']}] by {version['created_by']} "
              f"cr={version['change_request'] or '-'}")
    return 0


def cmd_publish(args) -> int:
    m = _model(args)
    conn = store.connect(args.db)
    result = store.publish(conn, m, args.entity, args.business_date, "cli")
    conn.commit()
    if args.out:
        Path(args.out).write_text(
            json.dumps(result["records"], indent=2, default=str), encoding="utf-8"
        )
        print(f"wrote {args.out}")
    print(f"publication {result['publication_id']} "
          f"{result['record_count']} records sha256={result['content_hash'][:16]}")
    return 0


def cmd_cr(args) -> int:
    m = _model(args)
    conn = store.connect(args.db)
    if args.action == "open":
        store.open_change_request(conn, args.cr_id, args.title, args.entity,
                                  args.rationale, args.actor)
        print(f"change request {args.cr_id} SUBMITTED")
    elif args.action in ("approve", "reject"):
        store.decide_change_request(conn, args.cr_id, args.action == "approve",
                                    args.actor, args.note or "")
        print(f"change request {args.cr_id} "
              f"{'APPROVED' if args.action == 'approve' else 'REJECTED'}")
    else:
        rows = conn.execute(
            "SELECT cr_id, state, entity_name, title, requested_by, decided_by"
            " FROM mdm_change_request ORDER BY requested_at DESC"
        ).fetchall()
        for row in rows:
            print(f"{row['cr_id']:36} {row['state']:<10} {row['entity_name']:<24} "
                  f"{row['title']}")
    conn.commit()
    del m
    return 0


def cmd_docs(args) -> int:
    m = _model(args)
    written = docs.write_all(m, args.docs_dir)
    for path in written:
        print(f"wrote {path}")
    return 0


def cmd_serve(args) -> int:
    from . import api

    api.serve(args.db, args.model_dir, args.host, args.port)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mdm", description="Airport reference and master data management"
    )
    parser.add_argument("--db", default=DEFAULT_DB, help="SQLite database path")
    parser.add_argument("--model-dir", default=str(model_mod.MODEL_DIR))
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("check-model", help="validate the canonical model itself"
                   ).set_defaults(func=cmd_validate_model)

    p = sub.add_parser("ddl", help="generate the physical schema")
    p.add_argument("--out")
    p.set_defaults(func=cmd_ddl)

    sub.add_parser("init", help="create the database").set_defaults(func=cmd_init)

    p = sub.add_parser("load", help="load the seed reference data")
    p.add_argument("--seed-dir", default=str(loader.SEED_DIR))
    p.add_argument("--valid-from", help="business effective date, default today")
    p.set_defaults(func=cmd_load)

    p = sub.add_parser("validate", help="run the data quality rules")
    p.add_argument("entity", nargs="*")
    p.add_argument("--severity", choices=["ERROR", "WARNING", "INFO"])
    p.set_defaults(func=cmd_validate)

    sub.add_parser("scorecard", help="per-entity quality scorecard"
                   ).set_defaults(func=cmd_scorecard)

    p = sub.add_parser("get", help="read records as at a point in time")
    p.add_argument("entity")
    p.add_argument("--key", help="filter by any natural key part")
    p.add_argument("--business-date")
    p.add_argument("--system-time")
    p.set_defaults(func=cmd_get)

    p = sub.add_parser("history", help="show every version of one record")
    p.add_argument("entity")
    p.add_argument("key", help="natural key path, e.g. VVNB|APRON_T2|32")
    p.set_defaults(func=cmd_history)

    p = sub.add_parser("publish", help="emit a hashed snapshot for consumers")
    p.add_argument("entity")
    p.add_argument("--business-date")
    p.add_argument("--out")
    p.set_defaults(func=cmd_publish)

    p = sub.add_parser("cr", help="governed change requests")
    p.add_argument("action", choices=["open", "approve", "reject", "list"])
    p.add_argument("--cr-id")
    p.add_argument("--title", default="")
    p.add_argument("--entity", default="*")
    p.add_argument("--rationale", default="")
    p.add_argument("--actor", default="cli")
    p.add_argument("--note")
    p.set_defaults(func=cmd_cr)

    p = sub.add_parser("docs", help="regenerate the glossary and model documents")
    p.add_argument("--docs-dir", default="docs")
    p.set_defaults(func=cmd_docs)

    p = sub.add_parser("serve", help="run the read API")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8080)
    p.set_defaults(func=cmd_serve)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (model_mod.ModelError, store.StoreError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
