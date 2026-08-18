"""Presentation layer for the web console.

The store speaks in MDM identifiers, because that is what makes references
stable.  A person browsing the data should never see one.  This module turns
stored rows into payloads a user interface can render directly: every reference
resolved to the label a steward would recognise, every column carrying its
business term and definition, every record carrying its governance state.

Nothing here changes what is stored.  It is a projection, and it is the only
place that knows how a record should read to a human.
"""

from __future__ import annotations

import sqlite3
import time
from typing import Any

from . import quality, store
from .model import CanonicalModel, Entity

# Attribute names, in preference order, that carry a human-meaningful title.
TITLE_ATTRIBUTES = ("name", "short_name", "legal_name", "label", "description")


def display_label(
    conn: sqlite3.Connection,
    model: CanonicalModel,
    entity: Entity,
    row: Any,
    _depth: int = 0,
) -> str:
    """The natural key of a record, with nested references spelled out.

    Stand 32 renders as ``VVNB / APRON_T2 / 32`` rather than as three UUIDs,
    which is the form a steward uses when talking about it.
    """
    if row is None:
        return "(unresolved)"
    parts: list[str] = []
    for key_part in entity.natural_key:
        attribute = entity.attribute(key_part)
        value = row[key_part]
        target_name = attribute.target
        if target_name is None and key_part.endswith("_mdm_id"):
            # Polymorphic reference: the sibling column names the target entity.
            sibling = key_part[: -len("_mdm_id")] + "_entity"
            if sibling in entity.attribute_names:
                candidate = row[sibling]
                target_name = candidate if candidate in model else None
        if target_name and _depth < 4:
            target = model[target_name]
            parts.append(
                display_label(
                    conn, model, target,
                    store.by_mdm_id(conn, target, value), _depth + 1,
                )
            )
        else:
            parts.append("" if value is None else str(value))
    return " / ".join(p for p in parts if p)


def display_title(entity: Entity, row: Any) -> str | None:
    for candidate in TITLE_ATTRIBUTES:
        if candidate in entity.attribute_names and row[candidate]:
            return str(row[candidate])
    return None


def columns(model: CanonicalModel, entity: Entity) -> list[dict[str, Any]]:
    """Column metadata: the business term, not the physical column name."""
    return [
        {
            "name": a.name,
            "label": a.label,
            "definition": a.definition,
            "datatype": a.datatype,
            "json_type": model.json_type(a.datatype),
            "required": a.required,
            "key": a.name in entity.natural_key,
            "references": a.references,
            "uom": a.uom,
            "standard": a.standard,
            "allowed": list(a.allowed) if a.allowed else None,
            "pattern": a.pattern,
            "numeric": a.datatype in ("integer", "decimal", "latitude", "longitude"),
            "boolean": a.datatype == "boolean",
        }
        for a in entity.attributes
    ]


def record(
    conn: sqlite3.Connection,
    model: CanonicalModel,
    entity: Entity,
    row: Any,
    with_refs: bool = True,
) -> dict[str, Any]:
    values = {name: row[name] for name in entity.attribute_names}
    refs: dict[str, str] = {}
    if with_refs:
        for attribute in entity.attributes:
            if not attribute.target or values.get(attribute.name) is None:
                continue
            target = model[attribute.target]
            resolved = store.by_mdm_id(conn, target, values[attribute.name])
            refs[attribute.name] = display_label(conn, model, target, resolved)
    return {
        "mdm_id": row["mdm_id"],
        "label": display_label(conn, model, entity, row),
        "title": display_title(entity, row),
        "values": values,
        "refs": refs,
        "governance": {
            "version_no": row["version_no"],
            "valid_from": row["valid_from"],
            "valid_to": row["valid_to"],
            "recorded_from": row["recorded_from"],
            "recorded_to": row["recorded_to"],
            "is_current": bool(row["is_current"]),
            "lifecycle_state": row["lifecycle_state"],
            "source_system": row["source_system"],
            "steward": row["steward"],
            "change_request": row["change_request"],
            "created_by": row["created_by"],
            "created_at": row["created_at"],
        },
    }


def _matches(entity: Entity, row: Any, needle: str) -> bool:
    for attribute in entity.attributes:
        if attribute.target:  # identifiers are not searchable text
            continue
        value = row[attribute.name]
        if value is not None and needle in str(value).lower():
            return True
    # Identifiers match exactly, never by substring: a UUID is hexadecimal, so
    # a short search term like "b05" is a substring of a good many of them.
    return needle == str(row["mdm_id"]).lower()


def listing(
    conn: sqlite3.Connection,
    model: CanonicalModel,
    entity_name: str,
    *,
    business_date: str | None = None,
    system_time: str | None = None,
    query: str = "",
    sort: str | None = None,
    direction: str = "asc",
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    entity = model[entity_name]
    rows = store.as_of(conn, entity, business_date, system_time)

    needle = query.strip().lower()
    if needle:
        rows = [r for r in rows if _matches(entity, r, needle)]

    records = [record(conn, model, entity, r) for r in rows]

    if sort and sort in entity.attribute_names:
        def key(item):
            value = item["refs"].get(sort) or item["values"].get(sort)
            if value is None:
                return (1, "")
            return (0, value if isinstance(value, (int, float)) else str(value).lower())
        records.sort(key=key, reverse=direction == "desc")
    else:
        records.sort(key=lambda item: item["label"].lower())

    total = len(records)
    page = records[offset: offset + limit] if limit else records[offset:]
    return {
        "entity": entity_name,
        "label": entity.label,
        "definition": entity.definition,
        "entity_class": entity.entity_class,
        "change_control": entity.change_control,
        "subject_area": entity.subject_area,
        "standard": entity.standard,
        "natural_key": list(entity.natural_key),
        "business_date": business_date or store.today(),
        "system_time": system_time,
        "columns": columns(model, entity),
        "total": total,
        "offset": offset,
        "limit": limit,
        "records": page,
    }


def detail(
    conn: sqlite3.Connection, model: CanonicalModel, entity_name: str, mdm_id: str
) -> dict[str, Any] | None:
    entity = model[entity_name]
    live = store.by_mdm_id(conn, entity, mdm_id)
    versions = store.history(conn, entity, mdm_id)
    if live is None and not versions:
        return None
    current = live if live is not None else versions[-1]

    findings = [
        f.as_dict() for f in quality.check_record(conn, model, entity, current)
    ]
    referenced_by = []
    for other in model:
        for attribute in other.attributes:
            if attribute.target != entity_name:
                continue
            count = conn.execute(
                f"SELECT COUNT(*) AS n FROM {other.table} "
                f" WHERE {attribute.name} = ? AND is_current = 1 "
                f"   AND lifecycle_state IN ('ACTIVE','DEPRECATED')",
                (mdm_id,),
            ).fetchone()["n"]
            if count:
                referenced_by.append({
                    "entity": other.name,
                    "label": other.label,
                    "attribute": attribute.name,
                    "attribute_label": attribute.label,
                    "count": count,
                })

    audit = [
        dict(r) for r in conn.execute(
            "SELECT occurred_at, actor, action, version_no, change_request"
            "  FROM mdm_audit WHERE entity_name = ? AND mdm_id = ?"
            " ORDER BY audit_id DESC LIMIT 50",
            (entity_name, mdm_id),
        )
    ]
    crosswalk = [
        dict(r) for r in conn.execute(
            "SELECT source_system, source_key, confidence, match_method"
            "  FROM mdm_xref WHERE entity_name = ? AND mdm_id = ? ORDER BY source_system",
            (entity_name, mdm_id),
        )
    ]

    return {
        "entity": entity_name,
        "label": entity.label,
        "definition": entity.definition,
        "change_control": entity.change_control,
        "subject_area": entity.subject_area,
        "standard": entity.standard,
        "columns": columns(model, entity),
        "record": record(conn, model, entity, current),
        "versions": [
            {
                "version_no": v["version_no"],
                "valid_from": v["valid_from"],
                "valid_to": v["valid_to"],
                "recorded_from": v["recorded_from"],
                "recorded_to": v["recorded_to"],
                "is_current": bool(v["is_current"]),
                "lifecycle_state": v["lifecycle_state"],
                "created_by": v["created_by"],
                "source_system": v["source_system"],
                "change_request": v["change_request"],
                "values": {n: v[n] for n in entity.attribute_names},
            }
            for v in versions
        ],
        "findings": findings,
        "referenced_by": referenced_by,
        "audit": audit,
        "crosswalk": crosswalk,
    }


def search(
    conn: sqlite3.Connection, model: CanonicalModel, needle: str, limit: int = 30
) -> list[dict[str, Any]]:
    """Cross-entity lookup, ordered so exact code matches surface first."""
    needle = needle.strip().lower()
    if len(needle) < 2:
        return []
    hits: list[dict[str, Any]] = []
    for entity in model:
        for row in store.as_of(conn, entity):
            if not _matches(entity, row, needle):
                continue
            label = display_label(conn, model, entity, row)
            title = display_title(entity, row)
            exact = any(
                str(row[k]).lower() == needle for k in entity.natural_key
            )
            starts = label.lower().startswith(needle)
            hits.append({
                "entity": entity.name,
                "entity_label": entity.label,
                "subject_area": entity.subject_area,
                "mdm_id": row["mdm_id"],
                "label": label,
                "title": title,
                "rank": 0 if exact else (1 if starts else 2),
            })
    hits.sort(key=lambda h: (h["rank"], h["label"].lower()))
    return hits[:limit]


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

_CACHE: dict[str, tuple[float, Any]] = {}
_TTL_SECONDS = 20.0


def _cached(key: str, producer):
    now = time.monotonic()
    hit = _CACHE.get(key)
    if hit and now - hit[0] < _TTL_SECONDS:
        return hit[1]
    value = producer()
    _CACHE[key] = (now, value)
    return value


def invalidate() -> None:
    _CACHE.clear()


def quality_report(
    conn: sqlite3.Connection, model: CanonicalModel
) -> dict[str, Any]:
    def build():
        report = quality.run(conn, model, persist=False)
        return {
            "counts": report["counts"],
            "passed": report["passed"],
            "run_at": report["run_at"],
            "findings": report["findings"],
            "scorecard": quality.scorecard(conn, model),
        }
    return _cached("quality", build)


def overview(conn: sqlite3.Connection, model: CanonicalModel) -> dict[str, Any]:
    report = quality_report(conn, model)
    scorecard = {row["entity"]: row for row in report["scorecard"]}
    areas = []
    for area in model.subject_areas:
        entities = model.by_subject_area(area["id"])
        areas.append({
            **area,
            "entity_count": len(entities),
            "record_count": sum(scorecard[e.name]["records"] for e in entities),
            "entities": [
                {
                    "name": e.name,
                    "label": e.label,
                    "change_control": e.change_control,
                    "standard": e.standard,
                    "records": scorecard[e.name]["records"],
                    "completeness_pct": scorecard[e.name]["completeness_pct"],
                    "errors": scorecard[e.name]["errors"],
                    "warnings": scorecard[e.name]["warnings"],
                }
                for e in sorted(entities, key=lambda e: e.label)
            ],
        })

    change_requests = [
        dict(r) for r in conn.execute(
            "SELECT cr_id, title, entity_name, state, requested_by, requested_at,"
            " decided_by, decided_at FROM mdm_change_request"
            " ORDER BY requested_at DESC LIMIT 8"
        )
    ]
    activity = [
        dict(r) for r in conn.execute(
            "SELECT occurred_at, actor, action, entity_name, mdm_id, version_no,"
            " change_request FROM mdm_audit ORDER BY audit_id DESC LIMIT 12"
        )
    ]
    publications = [
        dict(r) for r in conn.execute(
            "SELECT publication_id, entity_name, business_date, record_count,"
            " content_hash, published_at FROM mdm_publication"
            " ORDER BY published_at DESC LIMIT 8"
        )
    ]

    total_records = sum(row["records"] for row in report["scorecard"])
    completeness = [
        row["completeness_pct"] for row in report["scorecard"] if row["records"]
    ]
    return {
        "model": {
            "name": model.meta["model_name"],
            "version": model.meta["model_version"],
            "owner": model.meta["owner"],
        },
        "totals": {
            "entities": len(list(model)),
            "attributes": sum(len(e.attributes) for e in model),
            "records": total_records,
            "standards": len(model.standards),
            "rules": sum(len(e.quality_rules) for e in model),
            "errors": report["counts"]["ERROR"],
            "warnings": report["counts"]["WARNING"],
            "info": report["counts"]["INFO"],
            "completeness_pct": round(sum(completeness) / len(completeness), 1)
            if completeness else 0.0,
            "open_change_requests": conn.execute(
                "SELECT COUNT(*) AS n FROM mdm_change_request WHERE state ="
                " 'SUBMITTED'").fetchone()["n"],
        },
        "subject_areas": areas,
        "change_requests": change_requests,
        "activity": activity,
        "publications": publications,
        "passed": report["passed"],
    }


def glossary(model: CanonicalModel) -> list[dict[str, Any]]:
    """Every canonical term, entity and attribute alike, as one flat list."""
    standards = model.standards
    terms: list[dict[str, Any]] = []
    for entity in model:
        terms.append({
            "term": entity.label,
            "kind": "entity",
            "entity": entity.name,
            "attribute": None,
            "definition": entity.definition,
            "subject_area": entity.subject_area,
            "standard": entity.standard,
            "standard_title": standards[entity.standard]["title"]
            if entity.standard else None,
        })
        for attribute in entity.attributes:
            terms.append({
                "term": attribute.label,
                "kind": "attribute",
                "entity": entity.name,
                "entity_label": entity.label,
                "attribute": attribute.name,
                "definition": attribute.definition,
                "subject_area": entity.subject_area,
                "standard": attribute.standard,
                "standard_title": standards[attribute.standard]["title"]
                if attribute.standard else None,
            })
    terms.sort(key=lambda t: t["term"].lower())
    return terms
