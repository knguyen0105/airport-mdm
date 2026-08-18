"""Loader and validator for the canonical model specification.

The JSON files under ``model/`` are the single source of truth for the airport
MDM.  Everything else in this package -- physical DDL, referential integrity,
data quality, the REST contract and the published business glossary -- is
derived from what this module returns.  Nothing downstream is allowed to invent
an entity, an attribute or a definition that is not declared here.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator

MODEL_DIR = Path(__file__).resolve().parents[2] / "model"

REFERENCE_TABLE_PREFIX = "ref_"
MASTER_TABLE_PREFIX = "mst_"


class ModelError(Exception):
    """Raised when the canonical model specification is itself invalid."""


@dataclass(frozen=True)
class Attribute:
    name: str
    label: str
    datatype: str
    definition: str
    required: bool = False
    unique: bool = False
    length: int | None = None
    pattern: str | None = None
    minimum: float | None = None
    maximum: float | None = None
    allowed: tuple[str, ...] | None = None
    code_list: str | None = None
    target: str | None = None
    uom: str | None = None
    standard: str | None = None
    default: Any = None

    @property
    def is_foreign_key(self) -> bool:
        return self.code_list is not None or self.target is not None

    @property
    def references(self) -> str | None:
        return self.code_list or self.target


@dataclass(frozen=True)
class QualityRule:
    id: str
    severity: str
    expression: str
    definition: str


@dataclass
class Entity:
    name: str
    label: str
    entity_class: str
    change_control: str
    subject_area: str
    definition: str
    standard: str | None
    natural_key: tuple[str, ...]
    attributes: list[Attribute] = field(default_factory=list)
    quality_rules: list[QualityRule] = field(default_factory=list)

    @property
    def table(self) -> str:
        prefix = (
            REFERENCE_TABLE_PREFIX
            if self.entity_class == "reference"
            else MASTER_TABLE_PREFIX
        )
        return prefix + self.name

    def attribute(self, name: str) -> Attribute:
        for attribute in self.attributes:
            if attribute.name == name:
                return attribute
        raise ModelError(f"{self.name}: no attribute named {name!r}")

    @property
    def attribute_names(self) -> list[str]:
        return [a.name for a in self.attributes]


@dataclass
class CanonicalModel:
    meta: dict[str, Any]
    entities: dict[str, Entity]

    # -- lookups ---------------------------------------------------------

    def __iter__(self) -> Iterator[Entity]:
        return iter(self.entities.values())

    def __contains__(self, name: object) -> bool:
        return name in self.entities

    def __getitem__(self, name: str) -> Entity:
        try:
            return self.entities[name]
        except KeyError:
            raise ModelError(f"unknown entity {name!r}") from None

    def by_subject_area(self, area_id: str) -> list[Entity]:
        return [e for e in self.entities.values() if e.subject_area == area_id]

    @property
    def subject_areas(self) -> list[dict[str, Any]]:
        return self.meta["subject_areas"]

    @property
    def governance_columns(self) -> list[dict[str, Any]]:
        return self.meta["governance_block"]["columns"]

    @property
    def standards(self) -> dict[str, dict[str, Any]]:
        return {s["id"]: s for s in self.meta["standards_register"]}

    def sql_type(self, datatype: str) -> str:
        try:
            return self.meta["datatypes"][datatype]["sql"]
        except KeyError:
            raise ModelError(f"unknown datatype {datatype!r}") from None

    def json_type(self, datatype: str) -> str:
        return self.meta["datatypes"][datatype]["json"]

    def dependency_order(self) -> list[Entity]:
        """Entities ordered so a table is always created after its referents.

        Cycles are tolerated -- the offending entities are emitted last -- because
        a genuine cycle (organization owning a source_system that describes
        organization) is resolvable at runtime by deferring the reference.
        """
        remaining = dict(self.entities)
        ordered: list[Entity] = []
        placed: set[str] = set()
        while remaining:
            ready = [
                e
                for e in remaining.values()
                if all(
                    a.references in placed or a.references == e.name
                    for a in e.attributes
                    if a.is_foreign_key
                )
            ]
            if not ready:  # cycle: break it deterministically
                ready = [remaining[sorted(remaining)[0]]]
            for entity in sorted(ready, key=lambda e: e.name):
                ordered.append(entity)
                placed.add(entity.name)
                remaining.pop(entity.name)
        return ordered


def _attribute(entity_name: str, raw: dict[str, Any]) -> Attribute:
    for required_key in ("name", "label", "datatype", "definition"):
        if not raw.get(required_key):
            raise ModelError(
                f"{entity_name}.{raw.get('name', '?')}: missing {required_key!r}"
            )
    allowed = raw.get("allowed")
    return Attribute(
        name=raw["name"],
        label=raw["label"],
        datatype=raw["datatype"],
        definition=raw["definition"],
        required=bool(raw.get("required", False)),
        unique=bool(raw.get("unique", False)),
        length=raw.get("length"),
        pattern=raw.get("pattern"),
        minimum=raw.get("min"),
        maximum=raw.get("max"),
        allowed=tuple(allowed) if allowed else None,
        code_list=raw.get("code_list"),
        target=raw.get("target"),
        uom=raw.get("uom"),
        standard=raw.get("standard"),
        default=raw.get("default"),
    )


def load(model_dir: Path | str = MODEL_DIR) -> CanonicalModel:
    """Read every model file, assemble it and check it for self-consistency."""
    model_dir = Path(model_dir)
    meta_path = model_dir / "_meta.json"
    if not meta_path.exists():
        raise ModelError(f"model metadata not found at {meta_path}")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))

    entities: dict[str, Entity] = {}
    for path in sorted(model_dir.glob("*.json")):
        if path.name.startswith("_"):
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        area = payload["subject_area"]
        for raw in payload["entities"]:
            name = raw["name"]
            if name in entities:
                raise ModelError(f"entity {name!r} declared more than once")
            entities[name] = Entity(
                name=name,
                label=raw["label"],
                entity_class=raw["entity_class"],
                change_control=raw["change_control"],
                subject_area=area,
                definition=raw["definition"],
                standard=raw.get("standard"),
                natural_key=tuple(raw["natural_key"]),
                attributes=[_attribute(name, a) for a in raw["attributes"]],
                quality_rules=[
                    QualityRule(
                        id=r["id"],
                        severity=r["severity"],
                        expression=r["expression"],
                        definition=r["definition"],
                    )
                    for r in raw.get("quality_rules", [])
                ],
            )

    model = CanonicalModel(meta=meta, entities=entities)
    _validate(model)
    return model


def _validate(model: CanonicalModel) -> None:
    area_ids = {a["id"] for a in model.meta["subject_areas"]}
    standards = set(model.standards)
    severities = {s["code"] for s in model.meta["severity_levels"]}
    change_levels = {c["code"] for c in model.meta["change_control_levels"]}
    seen_rule_ids: dict[str, str] = {}

    for entity in model:
        if entity.subject_area not in area_ids:
            raise ModelError(
                f"{entity.name}: unknown subject area {entity.subject_area!r}"
            )
        if entity.entity_class not in ("reference", "master"):
            raise ModelError(
                f"{entity.name}: entity_class must be reference or master"
            )
        if entity.change_control not in change_levels:
            raise ModelError(
                f"{entity.name}: unknown change_control {entity.change_control!r}"
            )
        if entity.standard and entity.standard not in standards:
            # A standard may legitimately be cited without a register entry, but
            # only knowingly: unregistered citations are how glossaries rot.
            raise ModelError(
                f"{entity.name}: standard {entity.standard!r} is not in the "
                f"standards register"
            )

        names = entity.attribute_names
        if len(names) != len(set(names)):
            raise ModelError(f"{entity.name}: duplicate attribute names")
        for key_part in entity.natural_key:
            if key_part not in names:
                raise ModelError(
                    f"{entity.name}: natural key part {key_part!r} is not an "
                    f"attribute"
                )
            if not entity.attribute(key_part).required:
                raise ModelError(
                    f"{entity.name}: natural key part {key_part!r} must be required"
                )

        for attribute in entity.attributes:
            model.sql_type(attribute.datatype)
            if attribute.standard and attribute.standard not in standards:
                raise ModelError(
                    f"{entity.name}.{attribute.name}: standard "
                    f"{attribute.standard!r} is not in the standards register"
                )
            if attribute.code_list and attribute.code_list not in model:
                raise ModelError(
                    f"{entity.name}.{attribute.name}: code list "
                    f"{attribute.code_list!r} is not a declared entity"
                )
            if attribute.target and attribute.target not in model:
                raise ModelError(
                    f"{entity.name}.{attribute.name}: target {attribute.target!r} "
                    f"is not a declared entity"
                )
            if attribute.code_list:
                referent = model[attribute.code_list]
                if len(referent.natural_key) != 1:
                    raise ModelError(
                        f"{entity.name}.{attribute.name}: code list "
                        f"{attribute.code_list!r} needs a single-part natural key "
                        f"to be referenced by value"
                    )

        for rule in entity.quality_rules:
            if rule.severity not in severities:
                raise ModelError(f"{rule.id}: unknown severity {rule.severity!r}")
            if rule.id in seen_rule_ids:
                raise ModelError(
                    f"rule id {rule.id!r} used by both {seen_rule_ids[rule.id]} "
                    f"and {entity.name}"
                )
            seen_rule_ids[rule.id] = entity.name
            try:
                compile(rule.expression, f"<{rule.id}>", "eval")
            except SyntaxError as exc:
                raise ModelError(f"{rule.id}: expression does not parse: {exc}") from exc
