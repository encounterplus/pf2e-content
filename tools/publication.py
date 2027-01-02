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


# Original play tips, separate from the source books' excluded ancestry prose.
ANCESTRY_TIPS = {
    "bugbear-cheliax-ancestry-ancestry-99": (
        "Strength and Charisma are your fixed boosts. With darkvision, you can navigate in darkness without a light source."
    ),
    "fetchling-cheliax-ancestry-ancestry-100": (
        "Pair your Dexterity boost with a free boost. With darkvision, you can move through unlit spaces without carrying a light."
    ),
    "strix-cheliax-ancestry-ancestry-101": (
        "Your wings improve your jumps and protect you from falling damage. They don’t give you a fly Speed on their own."
    ),
    "faun-feybound-ancestry-ancestry-102": (
        "You have a 30-foot Speed and low-light vision, with boosts to Dexterity, Charisma, and one other attribute."
    ),
    "gremlin-feybound-ancestry-ancestry-103": (
        "You’re a Tiny fey with darkvision. Your fixed boosts are Dexterity and Intelligence."
    ),
    "nymph-feybound-ancestry-ancestry-104": (
        "Your bond to a natural feature travels with you in a magical object. If it’s lost or destroyed, you become drained 1 until you finish a 24-hour ritual to replace it."
    ),
    "sprite-feybound-ancestry-ancestry-105": (
        "Even an ordinary weapon delivers magical Strikes in your hands. This also applies to your unarmed attacks."
    ),
}


def add_ancestry_tip(record: dict) -> None:
    if record["kind"] == "Ancestry" and record["slug"] in ANCESTRY_TIPS:
        record["data"]["summary"] = ANCESTRY_TIPS[record["slug"]]


def organize_ancestry(record: dict) -> None:
    """Move imported choice rows to their editable fields before publication."""
    if record["kind"] != "Ancestry":
        return
    data = record["data"]
    abilities = []
    for ability in data.get("abilities", []):
        name = ability["name"]
        if name in ("Free Attribute Boost", "Free Attribute Boosts"):
            data.setdefault("freeBoosts", "one" if name == "Free Attribute Boost" else "two")
        elif name == "Additional Languages":
            data.setdefault("additionalLanguages", ability["text"])
        else:
            abilities.append(ability)
    data["abilities"] = abilities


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
