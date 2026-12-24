"""Shared conventions for reviewed packs and the installable module."""

import re

ROUTE_BY_KIND = {
    "Action": "action",
    "Affliction": "affliction",
    "Ancestry": "ancestry",
    "Archetype": "archetype",
    "Background": "background",
    "Class": "class",
    "Creature": "creature",
    "Deity": "deity",
    "Domain": "domain",
    "Feat": "feat",
    "Hazard": "hazard",
    "Heritage": "heritage",
    "Item": "item",
    "Language": "language",
    "Ritual": "ritual",
    "Rule": "rule",
    "Spell": "spell",
    "StatusEffect": "condition",
    "Table": "table",
    "Trait": "trait",
    "Vehicle": "vehicle",
}

HEADING = {"Spell": re.compile(r"\*\*Deit(?:y|ies)\*\*", re.I),
           "Item": re.compile(r"\*\*Favored Weapon\*\*", re.I)}

ROUTE = re.compile(r"/[a-z-]+/[a-z0-9_-]+", re.I)

EXTERNAL_SLUG_SUFFIX = "-rage-of-elements"


def route(record):
    return f"/{ROUTE_BY_KIND[record['kind']]}/{record['slug']}"


def has_list(record):
    heading = HEADING.get(record["kind"])
    return heading and any(heading.match(line.lstrip()) for line in record.get("descr", "").splitlines())


def add_source_name(record: dict) -> None:
    names = []
    for source in record.get("sources", []):
        if not isinstance(source, dict):
            continue
        name = str(source.get("name") or "").strip()
        if name:
            page = source.get("page")
            names.append(f"{name} pg. {page}" if page else name)
    if names:
        record.setdefault("data", {})["sourceName"] = ", ".join(names)


def sort_key(record: dict) -> tuple[str, str, str]:
    return (
        str(record.get("kind") or "").casefold(),
        str(record.get("name") or "").casefold(),
        str(record.get("id") or ""),
    )


def pack_counts(collections):
    counts = {}
    for group in collections.values():
        for record in group:
            if record["kind"] == "Tool":
                continue
            kinds = counts.setdefault(record["attributes"]["sourceId"], {})
            kind = record["kind"]
            kinds[kind] = kinds.get(kind, 0) + 1
    return counts
