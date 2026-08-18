"""Physical schema generation.

Every entity table carries the same governance block, so the temporal and
stewardship semantics are identical across the whole model rather than being
re-invented per table.  Referential integrity between versioned tables is
deliberately *not* expressed as SQL foreign keys: a referent is a set of
time-sliced rows, so "does this reference resolve" is a question about a
business date, which a static constraint cannot ask.  It is enforced instead by
the quality engine, which checks the reference as at the referring row's own
validity window.
"""

from __future__ import annotations

from .model import CanonicalModel, Entity

OPEN_DATE = "9999-12-31"
OPEN_TIMESTAMP = "9999-12-31T23:59:59Z"

PLATFORM_DDL = f"""
-- ---------------------------------------------------------------------------
-- MDM platform tables
-- ---------------------------------------------------------------------------

-- Governed change requests.  An entity whose change_control is GOVERNED cannot
-- reach lifecycle_state ACTIVE except through an APPROVED request.
CREATE TABLE IF NOT EXISTS mdm_change_request (
    cr_id           TEXT PRIMARY KEY,
    title           TEXT    NOT NULL,
    entity_name     TEXT    NOT NULL,
    rationale       TEXT    NOT NULL,
    state           TEXT    NOT NULL CHECK (state IN
                        ('DRAFT','SUBMITTED','APPROVED','REJECTED','APPLIED')),
    requested_by    TEXT    NOT NULL,
    requested_at    TEXT    NOT NULL,
    decided_by      TEXT,
    decided_at      TEXT,
    decision_note   TEXT,
    applied_at      TEXT
);

-- Crosswalk from a contributing system's local key to the MDM identifier.
-- This is what makes the MDM id adoptable without forcing every source to
-- renumber its own records.
CREATE TABLE IF NOT EXISTS mdm_xref (
    entity_name     TEXT    NOT NULL,
    mdm_id          TEXT    NOT NULL,
    source_system   TEXT    NOT NULL,
    source_key      TEXT    NOT NULL,
    confidence      REAL    NOT NULL DEFAULT 1.0
                        CHECK (confidence > 0 AND confidence <= 1),
    match_method    TEXT    NOT NULL DEFAULT 'DETERMINISTIC'
                        CHECK (match_method IN
                            ('DETERMINISTIC','PROBABILISTIC','MANUAL')),
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (entity_name, source_system, source_key)
);
CREATE INDEX IF NOT EXISTS ix_xref_mdm_id ON mdm_xref (entity_name, mdm_id);

-- Findings raised by the data quality engine, one row per rule violation per run.
CREATE TABLE IF NOT EXISTS mdm_dq_finding (
    finding_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id          TEXT    NOT NULL,
    run_at          TEXT    NOT NULL,
    entity_name     TEXT    NOT NULL,
    mdm_id          TEXT,
    natural_key     TEXT,
    rule_id         TEXT    NOT NULL,
    severity        TEXT    NOT NULL CHECK (severity IN ('ERROR','WARNING','INFO')),
    message         TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_dq_run ON mdm_dq_finding (run_id, severity);
CREATE INDEX IF NOT EXISTS ix_dq_entity ON mdm_dq_finding (entity_name, rule_id);

-- Append-only journal.  Rows are never updated or deleted.
CREATE TABLE IF NOT EXISTS mdm_audit (
    audit_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    occurred_at     TEXT    NOT NULL,
    actor           TEXT    NOT NULL,
    action          TEXT    NOT NULL,
    entity_name     TEXT    NOT NULL,
    mdm_id          TEXT,
    version_no      INTEGER,
    change_request  TEXT,
    detail          TEXT
);
CREATE INDEX IF NOT EXISTS ix_audit_entity ON mdm_audit (entity_name, mdm_id);

-- Published extracts, so a consumer can prove which snapshot it received.
CREATE TABLE IF NOT EXISTS mdm_publication (
    publication_id  TEXT PRIMARY KEY,
    published_at    TEXT    NOT NULL,
    business_date   TEXT    NOT NULL,
    entity_name     TEXT    NOT NULL,
    record_count    INTEGER NOT NULL,
    content_hash    TEXT    NOT NULL,
    published_by    TEXT    NOT NULL
);
""".strip()


def governance_column_ddl(model: CanonicalModel) -> list[str]:
    lines = [
        "mdm_id          TEXT    NOT NULL",
        "version_no      INTEGER NOT NULL",
        "valid_from      TEXT    NOT NULL",
        f"valid_to        TEXT    NOT NULL DEFAULT '{OPEN_DATE}'",
        "recorded_from   TEXT    NOT NULL",
        f"recorded_to     TEXT    NOT NULL DEFAULT '{OPEN_TIMESTAMP}'",
        "is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1))",
        "lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN "
        "('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED'))",
        "source_system   TEXT    NOT NULL",
        "steward         TEXT    NOT NULL",
        "change_request  TEXT",
        "created_by      TEXT    NOT NULL",
        "created_at      TEXT    NOT NULL",
    ]
    del model  # signature kept uniform; the block is fixed by _meta.json
    return lines


def _attribute_ddl(model: CanonicalModel, entity: Entity) -> list[str]:
    lines = []
    for attribute in entity.attributes:
        sql_type = model.sql_type(attribute.datatype)
        parts = [f"{attribute.name:<15} {sql_type:<7}"]
        if attribute.required:
            parts.append("NOT NULL")
        if attribute.default is not None:
            literal = (
                str(int(attribute.default))
                if isinstance(attribute.default, bool)
                else (
                    f"'{attribute.default}'"
                    if isinstance(attribute.default, str)
                    else str(attribute.default)
                )
            )
            parts.append(f"DEFAULT {literal}")
        if attribute.allowed:
            values = ",".join(f"'{v}'" for v in attribute.allowed)
            null_clause = "" if attribute.required else f"{attribute.name} IS NULL OR "
            parts.append(f"CHECK ({null_clause}{attribute.name} IN ({values}))")
        elif attribute.datatype == "boolean":
            null_clause = "" if attribute.required else f"{attribute.name} IS NULL OR "
            parts.append(f"CHECK ({null_clause}{attribute.name} IN (0,1))")
        lines.append(" ".join(parts).rstrip())
    return lines


def entity_ddl(model: CanonicalModel, entity: Entity) -> str:
    columns = _attribute_ddl(model, entity) + governance_column_ddl(model)
    body = ",\n    ".join(columns)
    standard = f" -- conforms to {entity.standard}" if entity.standard else ""
    natural_key_cols = ", ".join(entity.natural_key)

    statements = [
        f"-- {entity.label} ({entity.subject_area}){standard}",
        f"-- {entity.definition}",
        f"CREATE TABLE IF NOT EXISTS {entity.table} (\n    {body},",
        "    PRIMARY KEY (mdm_id, version_no, recorded_from)",
        ");",
        # One live version per natural key.  Partial index rather than a table
        # constraint, because superseded and future-dated versions legitimately
        # repeat the key.
        f"CREATE UNIQUE INDEX IF NOT EXISTS ux_{entity.name}_nk\n"
        f"    ON {entity.table} ({natural_key_cols}, valid_from)\n"
        f"    WHERE is_current = 1;",
        f"CREATE INDEX IF NOT EXISTS ix_{entity.name}_current\n"
        f"    ON {entity.table} (is_current, valid_from, valid_to);",
        f"CREATE INDEX IF NOT EXISTS ix_{entity.name}_id\n"
        f"    ON {entity.table} (mdm_id, version_no);",
    ]
    for attribute in entity.attributes:
        if attribute.unique and attribute.name not in entity.natural_key:
            statements.append(
                f"CREATE UNIQUE INDEX IF NOT EXISTS ux_{entity.name}_{attribute.name}\n"
                f"    ON {entity.table} ({attribute.name}, valid_from)\n"
                f"    WHERE is_current = 1 AND {attribute.name} IS NOT NULL;"
            )
    return "\n".join(statements)


def entity_view_ddl(entity: Entity) -> str:
    """Current-state view: what a consumer should read unless it needs history."""
    business_columns = ", ".join(entity.attribute_names)
    return (
        f"CREATE VIEW IF NOT EXISTS v_{entity.name} AS\n"
        f"SELECT mdm_id, version_no, {business_columns},\n"
        f"       valid_from, valid_to, lifecycle_state, source_system, steward\n"
        f"  FROM {entity.table}\n"
        f" WHERE is_current = 1\n"
        f"   AND lifecycle_state IN ('ACTIVE','DEPRECATED')\n"
        f"   AND valid_from <= date('now') AND valid_to > date('now');"
    )


def generate(model: CanonicalModel) -> str:
    """The complete schema, ordered so dependencies are declared first."""
    chunks = [
        "-- Generated from the canonical model. Do not edit by hand;",
        "-- change model/*.json and regenerate with:  python -m mdm.cli ddl",
        f"-- Model {model.meta['model_name']} v{model.meta['model_version']}",
        "",
        "PRAGMA foreign_keys = ON;",
        "",
        PLATFORM_DDL,
        "",
        "-- ---------------------------------------------------------------------------",
        "-- Canonical entities",
        "-- ---------------------------------------------------------------------------",
    ]
    ordered = model.dependency_order()
    for entity in ordered:
        chunks.extend(["", entity_ddl(model, entity)])
    chunks.extend(
        [
            "",
            "-- ---------------------------------------------------------------------------",
            "-- Current-state views",
            "-- ---------------------------------------------------------------------------",
        ]
    )
    for entity in ordered:
        chunks.extend(["", entity_view_ddl(entity)])
    return "\n".join(chunks) + "\n"
