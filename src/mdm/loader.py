"""CSV ingestion.

A seed file is ``seed/<entity>.csv`` with a header row of canonical attribute
names.  Two conventions keep the files readable by the stewards who maintain
them:

*   A reference to another entity (``datatype: ref``) is written as the target's
    natural key, parts separated by ``|`` -- ``VVNB|T1`` for Terminal 1 at VVNB --
    and resolved to an MDM identifier on load.  Stewards never handle UUIDs.
*   A code list reference (``datatype: code``) is written as the plain standard
    value: ``VN``, ``VND``, ``4E``.

Files load in dependency order, so a file may reference anything declared in an
earlier one.
"""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path
from typing import Any

from . import store
from .model import CanonicalModel, Entity

SEED_DIR = Path(__file__).resolve().parents[2] / "seed"
REF_SEPARATOR = "|"

BOOTSTRAP_ACTOR = "reference.data.steward"
BOOTSTRAP_APPROVER = "airport.data.governance.board"


def _bootstrap_change_request(conn: sqlite3.Connection, entity: Entity) -> str:
    """Governed entities need an approved request even for the initial load.

    The initial load of a new airport is itself a governed act -- these are the
    values the aerodrome will be certificated against -- so it is recorded as a
    change request rather than smuggled in through a back door.
    """
    cr_id = f"CR-BOOTSTRAP-{entity.name.upper().replace('_', '-')}"
    existing = conn.execute(
        "SELECT state FROM mdm_change_request WHERE cr_id = ?", (cr_id,)
    ).fetchone()
    if existing is None:
        store.open_change_request(
            conn,
            cr_id=cr_id,
            title=f"Initial establishment of {entity.label} baseline",
            entity_name=entity.name,
            rationale=(
                f"Establishes the {entity.label} baseline for a new aerodrome from "
                f"the design documentation and the {entity.standard or 'canonical'} "
                f"specification. No prior version exists."
            ),
            requested_by=BOOTSTRAP_ACTOR,
        )
        store.decide_change_request(
            conn, cr_id, approve=True, decided_by=BOOTSTRAP_APPROVER,
            note="Baseline accepted against the aerodrome design freeze.",
        )
    elif existing["state"] == "SUBMITTED":
        store.decide_change_request(
            conn, cr_id, approve=True, decided_by=BOOTSTRAP_APPROVER, note="Baseline."
        )
    return cr_id


def _resolve_row(
    conn: sqlite3.Connection,
    model: CanonicalModel,
    entity: Entity,
    raw: dict[str, str],
) -> dict[str, Any]:
    values: dict[str, Any] = {}
    for attribute in entity.attributes:
        cell = raw.get(attribute.name)
        if cell is None or cell.strip() == "":
            values[attribute.name] = None
            continue
        cell = cell.strip()
        if attribute.target:
            mdm_id, leftover, _ = store.resolve_path(
                conn, model, attribute.target, cell.split(REF_SEPARATOR)
            )
            if leftover:
                raise ValueError(
                    f"{attribute.name}: reference path {cell!r} has unused parts "
                    f"{leftover}"
                )
            values[attribute.name] = mdm_id
        else:
            values[attribute.name] = cell

    # Polymorphic reference convention: an attribute named ``<x>_mdm_id`` whose
    # sibling ``<x>_entity`` names the target entity is resolved the same way as
    # a typed reference.  Operating hours attach to any resource, so the target
    # cannot be fixed in the model, but stewards should still never type a UUID.
    for attribute in entity.attributes:
        if not attribute.name.endswith("_mdm_id"):
            continue
        sibling = attribute.name[: -len("_mdm_id")] + "_entity"
        target_name = values.get(sibling)
        cell = values.get(attribute.name)
        if not target_name or not cell or REF_SEPARATOR not in str(cell):
            continue
        mdm_id, leftover, _ = store.resolve_path(
            conn, model, str(target_name), str(cell).split(REF_SEPARATOR)
        )
        if leftover:
            raise ValueError(
                f"{attribute.name}: reference path {cell!r} has unused parts {leftover}"
            )
        values[attribute.name] = mdm_id

    unknown = set(raw) - set(entity.attribute_names) - {""}
    if unknown:
        raise ValueError(
            f"seed/{entity.name}.csv has columns not in the canonical model: "
            f"{sorted(unknown)}"
        )
    return values


def load_entity(
    conn: sqlite3.Connection,
    model: CanonicalModel,
    entity_name: str,
    path: Path,
    valid_from: str,
    source_system: str = "AIRPORT_DESIGN_BASELINE",
) -> dict[str, int]:
    entity = model[entity_name]
    change_request = (
        _bootstrap_change_request(conn, entity)
        if entity.change_control == "GOVERNED"
        else None
    )
    tally = {"created": 0, "versioned": 0, "corrected": 0, "unchanged": 0}
    with path.open(newline="", encoding="utf-8") as handle:
        for line_no, raw in enumerate(csv.DictReader(handle), start=2):
            if not any((v or "").strip() for v in raw.values()):
                continue
            try:
                values = _resolve_row(conn, model, entity, raw)
                outcome = store.upsert(
                    conn,
                    model,
                    entity_name,
                    values,
                    valid_from=valid_from,
                    actor=BOOTSTRAP_ACTOR,
                    source_system=source_system,
                    change_request=change_request,
                )
                tally[outcome["outcome"]] += 1
                natural_source_key = "/".join(
                    str(values[p]) for p in entity.natural_key
                )
                store.register_xref(
                    conn, entity_name, outcome["mdm_id"], source_system,
                    natural_source_key,
                )
            except Exception as exc:
                raise ValueError(
                    f"{path.name} line {line_no}: {type(exc).__name__}: {exc}"
                ) from exc
    conn.commit()
    return tally


def load_all(
    conn: sqlite3.Connection,
    model: CanonicalModel,
    seed_dir: Path | str = SEED_DIR,
    valid_from: str | None = None,
) -> dict[str, dict[str, int]]:
    seed_dir = Path(seed_dir)
    valid_from = valid_from or store.today()
    results: dict[str, dict[str, int]] = {}
    # Entities using the polymorphic reference convention have no declared
    # dependency to order them, so they go last, once every resource exists.
    ordered = sorted(
        model.dependency_order(),
        key=lambda e: any(a.name.endswith("_mdm_id") for a in e.attributes),
    )
    for entity in ordered:
        path = seed_dir / f"{entity.name}.csv"
        if path.exists():
            results[entity.name] = load_entity(
                conn, model, entity.name, path, valid_from
            )
    return results
