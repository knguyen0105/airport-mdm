"""Documentation generation.

The business glossary, the entity-relationship diagrams, the standards register
and the rule catalogue are all projections of ``model/*.json``.  Generating them
means the definition a steward reads in the glossary is byte for byte the
definition the validation engine enforces -- the usual failure of a glossary is
that it drifts from the system, and the only durable fix is to remove the
opportunity for drift.
"""

from __future__ import annotations

from pathlib import Path

from .model import CanonicalModel, Entity

GENERATED_NOTE = (
    "<!-- Generated from model/*.json by `python -m mdm.cli docs`. "
    "Edit the model, not this file. -->"
)


def _anchor(text: str) -> str:
    return text.lower().replace(" ", "-").replace("(", "").replace(")", "")


def glossary(model: CanonicalModel) -> str:
    standards = model.standards
    out = [
        "# Airport Reference Data Business Glossary",
        "",
        GENERATED_NOTE,
        "",
        f"Model **{model.meta['model_name']}** version "
        f"**{model.meta['model_version']}**, owned by "
        f"{model.meta['owner']}.",
        "",
        "Every term below is the *canonical* term. Where a source system uses a "
        "different label, the mapping is recorded in the crosswalk, not by "
        "renaming the term here. Where a term is fixed by an external standard, "
        "the standard is cited and the airport does not redefine it.",
        "",
        "## Contents",
        "",
    ]
    for area in model.subject_areas:
        out.append(f"- [{area['name']}](#{_anchor(area['name'])})")
    out.append("")

    for area in model.subject_areas:
        entities = sorted(model.by_subject_area(area["id"]), key=lambda e: e.label)
        out += [
            f"## {area['name']}",
            "",
            area["definition"],
            "",
            f"**Accountable steward:** {area['steward']}  ",
            f"**Entities:** {len(entities)}",
            "",
        ]
        for entity in entities:
            out += _entity_glossary(model, entity, standards)
    out += [
        "## Governance attributes",
        "",
        model.meta["governance_block"]["description"],
        "",
        "| Attribute | Type | Mandatory | Definition |",
        "| --- | --- | --- | --- |",
    ]
    for column in model.governance_columns:
        out.append(
            f"| `{column['name']}` | {column['datatype']} | "
            f"{'yes' if column['required'] else 'no'} | {column['definition']} |"
        )
    out += ["", "## Lifecycle states", "", "| State | Meaning |", "| --- | --- |"]
    for state in model.meta["lifecycle_states"]:
        out.append(f"| `{state['code']}` | {state['definition']} |")
    out += ["", "## Change control levels", "", "| Level | Meaning |", "| --- | --- |"]
    for level in model.meta["change_control_levels"]:
        out.append(f"| `{level['code']}` | {level['definition']} |")
    return "\n".join(out) + "\n"


def _entity_glossary(model: CanonicalModel, entity: Entity, standards) -> list[str]:
    citation = ""
    if entity.standard:
        std = standards[entity.standard]
        citation = f"**Standard:** {std['title']} ({std['authority']})  "
    out = [
        f"### {entity.label}",
        "",
        entity.definition,
        "",
        f"**Canonical name:** `{entity.name}`  ",
        f"**Physical table:** `{entity.table}`  ",
        f"**Class:** {entity.entity_class}  ",
        f"**Change control:** {entity.change_control}  ",
    ]
    if citation:
        out.append(citation)
    out += [
        f"**Natural key:** {', '.join('`' + k + '`' for k in entity.natural_key)}",
        "",
        "| Attribute | Term | Type | Mandatory | Standard | Definition |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for attribute in entity.attributes:
        datatype = attribute.datatype
        if attribute.references:
            datatype = f"{datatype} &rarr; `{attribute.references}`"
        if attribute.uom:
            datatype = f"{datatype} [{attribute.uom}]"
        std = standards[attribute.standard]["id"] if attribute.standard else "—"
        constraints = []
        if attribute.allowed:
            constraints.append("one of " + ", ".join(f"`{v}`" for v in attribute.allowed))
        if attribute.pattern:
            constraints.append(f"format `{attribute.pattern}`")
        suffix = (" " + "; ".join(constraints)) if constraints else ""
        out.append(
            f"| `{attribute.name}` | {attribute.label} | {datatype} | "
            f"{'yes' if attribute.required else 'no'} | {std} | "
            f"{attribute.definition}{suffix} |"
        )
    out.append("")
    if entity.quality_rules:
        out += ["**Quality rules**", "", "| Rule | Severity | Assertion | Rationale |",
                "| --- | --- | --- | --- |"]
        for rule in entity.quality_rules:
            out.append(
                f"| `{rule.id}` | {rule.severity} | `{rule.expression}` | "
                f"{rule.definition} |"
            )
        out.append("")
    return out


def _mermaid(model: CanonicalModel, area_id: str) -> list[str]:
    entities = sorted(model.by_subject_area(area_id), key=lambda e: e.name)
    names = {e.name for e in entities}
    lines = ["```mermaid", "erDiagram"]
    for entity in entities:
        lines.append(f"    {entity.name} {{")
        for part in entity.natural_key:
            attribute = entity.attribute(part)
            lines.append(f"        {attribute.datatype} {attribute.name} PK")
        for attribute in entity.attributes:
            if attribute.name in entity.natural_key:
                continue
            if attribute.is_foreign_key:
                lines.append(f"        {attribute.datatype} {attribute.name} FK")
        lines.append("    }")
    for entity in entities:
        for attribute in entity.attributes:
            if not attribute.is_foreign_key:
                continue
            target = attribute.references
            if target not in names:
                continue
            optionality = "||" if attribute.required else "|o"
            lines.append(
                f"    {target} {optionality}--o{{ {entity.name} : "
                f"\"{attribute.name}\""
            )
    lines.append("```")
    return lines


def canonical_model(model: CanonicalModel) -> str:
    out = [
        "# Canonical Data Model",
        "",
        GENERATED_NOTE,
        "",
        model.meta["description"],
        "",
        "## Subject areas",
        "",
        "| Area | Entities | Steward | Definition |",
        "| --- | --- | --- | --- |",
    ]
    for area in model.subject_areas:
        entities = model.by_subject_area(area["id"])
        out.append(
            f"| **{area['name']}** | {len(entities)} | {area['steward']} | "
            f"{area['definition']} |"
        )
    out.append("")

    for area in model.subject_areas:
        out += [f"## {area['name']}", ""]
        out += _mermaid(model, area["id"])
        out += ["", "| Entity | Class | Change control | Standard | Natural key |",
                "| --- | --- | --- | --- | --- |"]
        for entity in sorted(model.by_subject_area(area["id"]), key=lambda e: e.name):
            out.append(
                f"| `{entity.name}` | {entity.entity_class} | "
                f"{entity.change_control} | {entity.standard or '—'} | "
                f"{', '.join(entity.natural_key)} |"
            )
        out.append("")

    out += ["## Cross-area references", "",
            "References that cross a subject-area boundary are where governance "
            "friction actually appears, because the two sides answer to different "
            "stewards.", "",
            "| From | Attribute | To | Mandatory |", "| --- | --- | --- | --- |"]
    for entity in sorted(model, key=lambda e: e.name):
        for attribute in entity.attributes:
            if not attribute.is_foreign_key:
                continue
            target = model[attribute.references]
            if target.subject_area != entity.subject_area:
                out.append(
                    f"| `{entity.name}` | `{attribute.name}` | `{target.name}` | "
                    f"{'yes' if attribute.required else 'no'} |"
                )
    return "\n".join(out) + "\n"


def standards_register(model: CanonicalModel) -> str:
    usage: dict[str, list[str]] = {}
    for entity in model:
        if entity.standard:
            usage.setdefault(entity.standard, []).append(entity.name)
        for attribute in entity.attributes:
            if attribute.standard:
                usage.setdefault(attribute.standard, []).append(
                    f"{entity.name}.{attribute.name}"
                )
    out = [
        "# Standards Register",
        "",
        GENERATED_NOTE,
        "",
        "The airport does not invent a definition where a recognised body has "
        "published one. Each standard below is cited by at least one entity or "
        "attribute in the canonical model, and the citation is checked when the "
        "model loads, so an unregistered reference cannot creep in.",
        "",
    ]
    for standard in model.meta["standards_register"]:
        used_by = sorted(set(usage.get(standard["id"], [])))
        out += [
            f"## {standard['id']}",
            "",
            f"**{standard['title']}**  ",
            f"Authority: {standard['authority']}",
            "",
            standard["usage"],
            "",
            f"Cited by {len(used_by)} model element(s): "
            + (", ".join(f"`{u}`" for u in used_by[:12]) or "none")
            + (" …" if len(used_by) > 12 else ""),
            "",
        ]
    return "\n".join(out) + "\n"


def rule_catalogue(model: CanonicalModel) -> str:
    out = [
        "# Data Quality Rule Catalogue",
        "",
        GENERATED_NOTE,
        "",
        "Structural rules (`STRUCT-*`) and referential rules (`REF-*`) are "
        "derived automatically from the attribute declarations and are not listed "
        "individually. The rules below are the domain assertions declared in the "
        "model.",
        "",
        "| Severity | Meaning |",
        "| --- | --- |",
    ]
    for severity in model.meta["severity_levels"]:
        out.append(f"| `{severity['code']}` | {severity['definition']} |")
    out += ["", "| Rule | Entity | Severity | Assertion | Rationale |",
            "| --- | --- | --- | --- | --- |"]
    rules = [
        (rule, entity)
        for entity in model
        for rule in entity.quality_rules
    ]
    for rule, entity in sorted(rules, key=lambda pair: pair[0].id):
        out.append(
            f"| `{rule.id}` | `{entity.name}` | {rule.severity} | "
            f"`{rule.expression}` | {rule.definition} |"
        )
    out += [
        "",
        "## Automatically derived rules",
        "",
        "| Rule | Applies to | Meaning |",
        "| --- | --- | --- |",
        "| `STRUCT-NOTNULL` | every mandatory attribute | The value is present. |",
        "| `STRUCT-LENGTH` | every attribute with a declared length | The value fits. |",
        "| `STRUCT-PATTERN` | every attribute with a declared format | The value "
        "matches the format the citing standard requires. |",
        "| `STRUCT-ENUM` | every attribute with a permitted value set | The value is "
        "one of them. |",
        "| `STRUCT-MIN` / `STRUCT-MAX` | every bounded numeric attribute | The value "
        "is in range. |",
        "| `STRUCT-TEMPORAL` | every record | The business validity window is "
        "non-empty. |",
        "| `STRUCT-OVERLAP` | every record | Two versions of one record never claim "
        "the same business date. |",
        "| `REF-UNRESOLVED` | every reference | The referent has a published version "
        "overlapping the referring record's validity window. |",
        "| `REF-DEPRECATED` | every reference | The referent is not deprecated. |",
    ]
    return "\n".join(out) + "\n"


def write_all(model: CanonicalModel, docs_dir: Path | str = "docs") -> list[Path]:
    docs_dir = Path(docs_dir)
    docs_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for filename, text in (
        ("canonical-data-model.md", canonical_model(model)),
        ("business-glossary.md", glossary(model)),
        ("standards-register.md", standards_register(model)),
        ("data-quality-rules.md", rule_catalogue(model)),
    ):
        path = docs_dir / filename
        path.write_text(text, encoding="utf-8")
        written.append(path)
    return written
