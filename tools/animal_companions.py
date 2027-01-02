"""Publish companion statblocks separately; leave companion rules under Rules."""
import re

from creature_editor_data import parse_sense_entries
from creature_senses import link_shared_senses
from publication import ROUTE, route

# Printed option level by Archives of Nethys AnimalCompanions ID. This is
# not the adventuring level an active companion shares with its owner.
OPTION_LEVELS = {
    108: 1, 109: 1, 110: 1, 111: 1, 112: 1,  # Tian Xia Character Guide
    122: 1,  # Draconic Codex
    127: 1, 128: 1, 129: 1, 130: 1,  # High Seas
    132: 1, 133: 1, 134: 1, 135: 1, 136: 1,  # Cheliax
    137: 10, 138: 14, 139: 10,  # Feybound
}


def _retarget(value, destinations):
    if isinstance(value, str) and "/rule/" in value:
        return ROUTE.sub(lambda m: destinations.get(m[0], m[0]), value)
    if isinstance(value, dict):
        for key, child in value.items():
            value[key] = _retarget(child, destinations)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            value[index] = _retarget(child, destinations)
    return value


def _plain(value):
    return re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", value)


def _attack(value):
    # Companion options list base dice, not a character's attack modifier.
    match = re.fullmatch(
        r"\*\*Single Action\*\*\s+([^(\n]+?)(?: \(([^)]+)\))?,\s*"
        r"\*\*Damage\*\* (\d+d\d+) (\w+)(?: plus (.+))?", _plain(value)
    )
    if not match:
        raise ValueError(f"Unrecognized companion attack: {value!r}")
    name, traits, dice, damage_type, effect = match.groups()
    attack = {
        "type": "melee", "actions": "one", "name": name,
        "traits": [re.sub(r"reach (\d+) feet", r"reach-\1", t.lower())
                   for t in traits.split(", ")] if traits else [],
        "damageParts": [{"name": dice, "details": damage_type}],
    }
    if effect:
        extra = {"name": effect}
        if effect == "Grab":
            extra["reference"] = "/action/grab-monster-core"
        attack["effects"] = [extra]
    return attack


def _sense_entries(value):
    # The books put the range either inside the acuity parentheses or after them.
    value = re.sub(r"\((precise|imprecise|vague), (\d+ feet)\)", r"(\1) \2", value)
    entries = parse_sense_entries(link_shared_senses(value))
    for entry in entries:
        # The view derives this link from the current picker value, even after edits.
        entry.pop("acuityReference", None)
        details = entry.pop("details", "")
        if details:
            distance = re.fullmatch(r"(\d+) feet(?: \((.+)\))?", details)
            if not distance:
                raise ValueError(f"Unexpected companion sense details: {details!r}")
            entry["range"] = int(distance[1])
            if distance[2]:
                entry["details"] = _plain(distance[2])
    return entries


def _populate_stats(rule, body):
    data = rule["data"]
    data.update(sizes=[], attributes={}, movement={}, attacks=[], skills=[])
    traits = [t for t in rule["tags"] if t not in {
        "animal-companion", "remaster", rule["attributes"]["sourceId"]
    }]
    intro = []
    text_fields = {"Access": "access", "Support Benefit": "supportBenefit"}
    for paragraph in body.strip().split("\n\n"):
        if not paragraph.startswith("**"):
            intro.append(paragraph)
            continue
        key, _, value = paragraph[2:].partition("**")
        value = value.strip()
        if key in text_fields:
            data[text_fields[key]] = value
        elif key == "Special":
            # Only a standalone leading option grants Mount, not prose about riding.
            option, _, extra = value.partition(";")
            if _plain(option).strip().casefold() == "mount":
                data["mount"] = True
                value = extra.strip()
            if value:
                data["special"] = value
        elif key == "Traits":
            traits = _plain(value).lower().split(", ")
        elif key == "Size":
            data["sizes"] = _plain(value).lower().split(" or ")
        elif key == "Melee":
            data["attacks"].append(_attack(value))
        elif key in ("Str", "Dex", "Con", "Int", "Wis", "Cha"):
            data["attributes"][key.lower()] = int(value)
        elif key == "Hit Points":
            data["hp"] = int(value)
        elif key == "Skill":
            data["skills"] = _plain(value).lower().split(", ")
        elif key == "Senses":
            data["senseEntries"] = _sense_entries(value)
        elif key == "Speed":
            for speed in _plain(value).split(", "):
                match = re.fullmatch(r"(?:(burrow|climb|fly|swim) )?(\d+) feet", speed)
                if not match:
                    raise ValueError(f"{rule['slug']}: unexpected speed {speed!r}")
                data["movement"][match[1] or "walk"] = int(match[2])
        else:
            raise ValueError(f"{rule['slug']}: unexpected companion field {key!r}")
    data["rarity"] = next((t for t in traits if t in ("uncommon", "rare", "unique")), "common")
    data["traits"] = [t for t in traits if t != data["rarity"]]
    rule["descr"] = "\n\n".join(intro)


def format_companions(collections):
    actions = {}
    for action in collections["actions.json"]:
        key = action["attributes"]["sourceId"], action["name"].casefold()
        actions.setdefault(key, []).append(action)

    rules = []
    companions = collections.setdefault("animal-companions.json", [])
    destinations = {}
    for rule in collections["rules.json"]:
        if rule["data"].get("category") != "Animal Companion":
            rules.append(rule)
            continue
        old = route(rule)
        rule["kind"] = "AnimalCompanion"
        if "level" not in rule["data"]:
            source_id = rule["slug"].rpartition("-animal-companion-")[2]
            if not source_id.isdigit() or int(source_id) not in OPTION_LEVELS:
                raise ValueError(f"{rule['slug']}: missing companion option level")
            rule["data"]["level"] = OPTION_LEVELS[int(source_id)]
        rule["data"].pop("type", None)
        companions.append(rule)
        destinations[old] = route(rule)
        body, _, maneuver = rule["descr"].partition("**Advanced Maneuver**")
        # Some source packs already link the maneuver. Resolve by book too:
        # the two Yzobu entries have different statblocks and actions.
        label = re.sub(r"^\[(.+?)\]\(/action/[^)]+\)$", r"\1", maneuver.strip())
        matches = actions.get((rule["attributes"]["sourceId"], label.casefold()), [])
        if len(matches) != 1:
            raise ValueError(f"{rule['slug']}: expected one maneuver for {label!r}")
        action = matches[0]
        _populate_stats(rule, body)
        rule["data"]["advancedManeuver"] = {
            "name": action["name"], "reference": route(action), "actions": action["data"]["actions"]
        }
        if old not in action["descr"] and route(rule) not in action["descr"]:
            action["descr"] += f"\n\n**Companion** [{rule['name']}]({route(rule)})"
    collections["rules.json"] = rules
    _retarget(collections, destinations)
