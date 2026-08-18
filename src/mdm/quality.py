"""Data quality engine.

Three layers of check, all driven by the canonical model:

1.  **Structural** -- nullability, length, pattern, range and enumeration, taken
    from the attribute declarations.  These never need to be written by hand.
2.  **Referential** -- every reference is resolved *as at the referring record's
    own validity window*, which is the check a static SQL foreign key cannot
    make against time-sliced tables.
3.  **Declarative rules** -- the ``quality_rules`` expressions in the model,
    which carry the domain knowledge that a type system cannot: that a contact
    stand must have a boarding bridge, that TODA cannot be shorter than TORA.

An ERROR finding blocks publication.  A WARNING is reported to the steward and
tracked, but does not stop the record reaching consumers.
"""

from __future__ import annotations

import re
import sqlite3
import uuid
from dataclasses import dataclass
from typing import Any

from . import store
from .model import Attribute, CanonicalModel, Entity

# The evaluation namespace for rule expressions.  Deliberately tiny: rules are
# assertions about one record, not a scripting surface.
SAFE_BUILTINS: dict[str, Any] = {
    "abs": abs,
    "int": int,
    "float": float,
    "str": str,
    "len": len,
    "min": min,
    "max": max,
    "round": round,
    "any": any,
    "all": all,
    "sorted": sorted,
    "bool": bool,
    "True": True,
    "False": False,
    "None": None,
}


@dataclass
class Finding:
    entity: str
    rule_id: str
    severity: str
    message: str
    mdm_id: str | None = None
    natural_key: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "entity": self.entity,
            "rule_id": self.rule_id,
            "severity": self.severity,
            "message": self.message,
            "mdm_id": self.mdm_id,
            "natural_key": self.natural_key,
        }


def _nk(entity: Entity, row: Any) -> str:
    return "/".join(str(row[part]) for part in entity.natural_key)


def _structural(entity: Entity, row: Any) -> list[Finding]:
    findings: list[Finding] = []
    key = _nk(entity, row)

    def add(attribute: Attribute, check: str, message: str, severity: str = "ERROR"):
        findings.append(
            Finding(
                entity=entity.name,
                rule_id=f"STRUCT-{check}",
                severity=severity,
                message=f"{attribute.label} ({attribute.name}): {message}",
                mdm_id=row["mdm_id"],
                natural_key=key,
            )
        )

    for attribute in entity.attributes:
        value = row[attribute.name]
        if value is None:
            if attribute.required:
                add(attribute, "NOTNULL", "is mandatory but absent")
            continue

        if attribute.datatype in ("string", "text", "code", "ref", "date", "time",
                                  "timestamp"):
            text = str(value)
            if attribute.length and len(text) > attribute.length:
                add(
                    attribute,
                    "LENGTH",
                    f"is {len(text)} characters, exceeding the declared maximum of "
                    f"{attribute.length}",
                )
            if attribute.pattern and not re.fullmatch(attribute.pattern, text):
                add(
                    attribute,
                    "PATTERN",
                    f"value {text!r} does not match the format required by "
                    f"{attribute.standard or 'the canonical model'} "
                    f"({attribute.pattern})",
                )
        if attribute.allowed and str(value) not in attribute.allowed:
            add(
                attribute,
                "ENUM",
                f"value {value!r} is not one of {list(attribute.allowed)}",
            )
        if attribute.datatype in ("integer", "decimal", "latitude", "longitude"):
            number = float(value)
            if attribute.minimum is not None and number < attribute.minimum:
                add(attribute, "MIN", f"value {value} is below the minimum "
                                      f"{attribute.minimum}")
            if attribute.maximum is not None and number > attribute.maximum:
                add(attribute, "MAX", f"value {value} is above the maximum "
                                      f"{attribute.maximum}")
    if row["valid_to"] <= row["valid_from"]:
        findings.append(
            Finding(
                entity=entity.name,
                rule_id="STRUCT-TEMPORAL",
                severity="ERROR",
                message=f"validity window {row['valid_from']}..{row['valid_to']} is "
                        f"empty or inverted",
                mdm_id=row["mdm_id"],
                natural_key=key,
            )
        )
    return findings


def _published_versions(
    conn: sqlite3.Connection, table: str, column: str, value: Any
) -> list[Any]:
    return conn.execute(
        f"SELECT valid_from, valid_to, lifecycle_state FROM {table} "
        f" WHERE {column} = ? AND is_current = 1 "
        f"   AND lifecycle_state IN ('ACTIVE','DEPRECATED') "
        f" ORDER BY valid_from",
        (value,),
    ).fetchall()


def _first_gap(versions: list[Any], window_from: str, window_to: str) -> str | None:
    """The first business date in the window that no version covers, if any.

    Coverage is checked as a union rather than against a single row: a referent
    may legitimately be split into consecutive versions, and a reference to it is
    sound as long as the versions leave no hole in the referring record's own
    validity window.
    """
    cursor = window_from
    for version in versions:
        if version["valid_from"] > cursor:
            return cursor
        if version["valid_to"] > cursor:
            cursor = version["valid_to"]
        if cursor >= window_to:
            return None
    return None if cursor >= window_to else cursor


def _referential(
    conn: sqlite3.Connection, model: CanonicalModel, entity: Entity, row: Any
) -> list[Finding]:
    findings: list[Finding] = []
    key = _nk(entity, row)
    for attribute in entity.attributes:
        if not attribute.is_foreign_key:
            continue
        value = row[attribute.name]
        if value is None:
            continue
        target = model[attribute.references]
        column = target.natural_key[0] if attribute.code_list else "mdm_id"
        versions = _published_versions(conn, target.table, column, value)

        if not versions:
            findings.append(
                Finding(
                    entity=entity.name,
                    rule_id="REF-UNRESOLVED",
                    severity="ERROR",
                    message=(
                        f"{attribute.label} ({attribute.name}) references "
                        f"{target.label} {value!r}, which has no published version "
                        f"at all"
                    ),
                    mdm_id=row["mdm_id"],
                    natural_key=key,
                )
            )
            continue

        gap = _first_gap(versions, row["valid_from"], row["valid_to"])
        if gap is not None:
            findings.append(
                Finding(
                    entity=entity.name,
                    rule_id="REF-UNRESOLVED",
                    severity="ERROR",
                    message=(
                        f"{attribute.label} ({attribute.name}) references "
                        f"{target.label} {value!r}, which is not published for the "
                        f"whole of {row['valid_from']}..{row['valid_to']}: no "
                        f"version covers {gap}"
                    ),
                    mdm_id=row["mdm_id"],
                    natural_key=key,
                )
            )
            continue

        deprecated = [
            v for v in versions
            if v["lifecycle_state"] == "DEPRECATED"
            and v["valid_from"] < row["valid_to"]
            and v["valid_to"] > row["valid_from"]
        ]
        if deprecated:
            findings.append(
                Finding(
                    entity=entity.name,
                    rule_id="REF-DEPRECATED",
                    severity="WARNING",
                    message=(
                        f"{attribute.label} ({attribute.name}) references "
                        f"{target.label} {value!r}, which is DEPRECATED and must "
                        f"not be used for new references"
                    ),
                    mdm_id=row["mdm_id"],
                    natural_key=key,
                )
            )
    return findings


def _declarative(entity: Entity, row: Any) -> list[Finding]:
    findings: list[Finding] = []
    key = _nk(entity, row)
    namespace = {name: row[name] for name in entity.attribute_names}
    namespace.update(
        {
            "valid_from": row["valid_from"],
            "valid_to": row["valid_to"],
            "lifecycle_state": row["lifecycle_state"],
        }
    )
    for rule in entity.quality_rules:
        try:
            passed = bool(eval(rule.expression, {"__builtins__": {}}, {**SAFE_BUILTINS, **namespace}))  # noqa: S307
        except Exception as exc:  # a rule that cannot run is itself a defect
            findings.append(
                Finding(
                    entity=entity.name,
                    rule_id=rule.id,
                    severity="ERROR",
                    message=f"rule could not be evaluated: {type(exc).__name__}: {exc}",
                    mdm_id=row["mdm_id"],
                    natural_key=key,
                )
            )
            continue
        if not passed:
            findings.append(
                Finding(
                    entity=entity.name,
                    rule_id=rule.id,
                    severity=rule.severity,
                    message=rule.definition,
                    mdm_id=row["mdm_id"],
                    natural_key=key,
                )
            )
    return findings


def check_record(
    conn: sqlite3.Connection, model: CanonicalModel, entity: Entity, row: Any
) -> list[Finding]:
    return (
        _structural(entity, row)
        + _referential(conn, model, entity, row)
        + _declarative(entity, row)
    )


def _overlaps(entity: Entity, rows: list[Any]) -> list[Finding]:
    """Two live versions of one record must not claim the same business date."""
    findings: list[Finding] = []
    by_id: dict[str, list[Any]] = {}
    for row in rows:
        by_id.setdefault(row["mdm_id"], []).append(row)
    for mdm_id, versions in by_id.items():
        ordered = sorted(versions, key=lambda r: r["valid_from"])
        for earlier, later in zip(ordered, ordered[1:]):
            if earlier["valid_to"] > later["valid_from"]:
                findings.append(
                    Finding(
                        entity=entity.name,
                        rule_id="STRUCT-OVERLAP",
                        severity="ERROR",
                        message=(
                            f"versions {earlier['version_no']} and "
                            f"{later['version_no']} both claim "
                            f"{later['valid_from']}; business time must be a "
                            f"partition, not an overlap"
                        ),
                        mdm_id=mdm_id,
                        natural_key=_nk(entity, later),
                    )
                )
    return findings


def run(
    conn: sqlite3.Connection,
    model: CanonicalModel,
    entity_names: list[str] | None = None,
    persist: bool = True,
    actor: str = "system",
) -> dict[str, Any]:
    """Validate every live record and record the findings."""
    run_id = str(uuid.uuid4())
    run_at = store.now_utc()
    names = entity_names or [e.name for e in model]
    findings: list[Finding] = []

    for name in names:
        entity = model[name]
        rows = conn.execute(
            f"SELECT * FROM {entity.table} WHERE is_current = 1 "
            f"  AND lifecycle_state IN ('ACTIVE','DEPRECATED','PENDING_APPROVAL')"
        ).fetchall()
        for row in rows:
            findings.extend(check_record(conn, model, entity, row))
        findings.extend(_overlaps(entity, rows))

    if persist:
        conn.executemany(
            "INSERT INTO mdm_dq_finding (run_id, run_at, entity_name, mdm_id,"
            " natural_key, rule_id, severity, message) VALUES (?,?,?,?,?,?,?,?)",
            [
                (run_id, run_at, f.entity, f.mdm_id, f.natural_key, f.rule_id,
                 f.severity, f.message)
                for f in findings
            ],
        )
        store.audit(conn, actor, "DQ_RUN", ",".join(names[:3]) + ("..." if len(names) > 3 else ""),
                    detail={"run_id": run_id, "findings": len(findings)})
        conn.commit()

    by_severity = {"ERROR": 0, "WARNING": 0, "INFO": 0}
    for finding in findings:
        by_severity[finding.severity] += 1
    return {
        "run_id": run_id,
        "run_at": run_at,
        "entities": names,
        "counts": by_severity,
        "passed": by_severity["ERROR"] == 0,
        "findings": [f.as_dict() for f in findings],
    }


def scorecard(conn: sqlite3.Connection, model: CanonicalModel) -> list[dict[str, Any]]:
    """Per-entity completeness, conformity and stewardship coverage."""
    report = []
    for entity in model:
        rows = conn.execute(
            f"SELECT * FROM {entity.table} WHERE is_current = 1"
            f"  AND lifecycle_state IN ('ACTIVE','DEPRECATED')"
        ).fetchall()
        total_cells = 0
        populated_cells = 0
        errors = 0
        warnings = 0
        for row in rows:
            for attribute in entity.attributes:
                total_cells += 1
                if row[attribute.name] is not None and row[attribute.name] != "":
                    populated_cells += 1
            for finding in check_record(conn, model, entity, row):
                if finding.severity == "ERROR":
                    errors += 1
                elif finding.severity == "WARNING":
                    warnings += 1
        report.append(
            {
                "entity": entity.name,
                "label": entity.label,
                "subject_area": entity.subject_area,
                "change_control": entity.change_control,
                "records": len(rows),
                "completeness_pct": round(100 * populated_cells / total_cells, 1)
                if total_cells
                else 0.0,
                "errors": errors,
                "warnings": warnings,
                "conformity_pct": round(100 * (1 - errors / len(rows)), 1)
                if rows
                else 100.0,
            }
        )
    return report
