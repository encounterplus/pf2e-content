"""Resolve first mentions against the actual contents of the installable module."""

import re
from collections import defaultdict

from creature_editor_data import parse_ability_editor_fields
from publication import route


# Skip existing links, including icons and code. A word like "attack" is
# not automatically a trait: require an explicit trait or damage context.
PROTECTED = r"!?\[[^\]\n]*\]\([^)]+\)|\x60[^\x60\n]+\x60"
MENTION = re.compile(
    PROTECTED + r"|(?<![\w/-])(?:"
    r"(?:(?<=a )|(?<=an )|(?<=any )|(?<=living )|(?<=another )|(?<=other ))"
    r"(?P<kind>aberration|animal|beast|celestial|construct|dragon|elemental|fey|fiend|"
    r"giant|humanoid|monitor|ooze|plant|spirit|undead)s?\b"
    r"(?=$|[.,;:!?)]| (?:and|or|that|who|with|without|at|in|on|of|for|creatures?|targets?)\b)"
    r"|(?P<type>[a-z][a-z-]*)(?= (?:trait|damage)\b))", re.I
)
DEFENSE = re.compile(r"(?<!\S)([a-z-]+)(?= \d+\b)", re.I)
EMPHASIS = re.compile(PROTECTED + r"|(?<![\w*])\*([^*\n\[\]]+)\*(?!\*)|(?<![\w_])_([^_\n\[\]]+)_(?!_)")


def link_traits(text, traits):
    seen = set(re.findall(r"\]\((/trait/[^)]+)\)", text))

    def replace(match):
        token = match["kind"] or match["type"]
        target = traits.get(token.casefold()) if token else None
        if not target or target in seen:
            return match[0]
        seen.add(target)
        return f"[{match[0]}]({target})"

    return MENTION.sub(replace, text)


def link_defenses(text, traits):
    def replace(match):
        target = traits.get(match[0].casefold())
        return f"[{match[0]}]({target})" if target else match[0]

    return DEFENSE.sub(replace, text)


GRADES = r"minor|lesser|moderate|greater|major|true|supreme"
SUFFIX = re.compile(rf" \((?:{GRADES}|level \d+)\)$", re.I)
PREFIX = re.compile(rf"^(?:{GRADES}) ", re.I)


def item_families(items):
    groups = defaultdict(list)
    for item in items:
        name = item["name"].casefold()
        base = SUFFIX.sub("", name)
        url = item["sources"][0].get("url")
        if url and "Equipment.aspx?" in url:
            base = PREFIX.sub("", base)
        groups[item["attributes"]["sourceId"], item["data"]["category"], base].append(item)

    families = {}
    for (_, _, base), group in groups.items():
        if len(group) < 2:
            continue
        levels = {row["data"].get("level"): row for row in group}
        if len(levels) != len(group) or None in levels:
            continue
        urls = {s["url"] for row in group for s in row["sources"] if s.get("url")}
        if len(urls) > 1:
            continue
        for row in group:
            families[row["id"]] = (base, levels)
    return families


def link_items(items, spell_names):
    families = item_families(items)
    by_name = defaultdict(list)
    for item in items:
        by_name[item["name"].casefold()].append(item)
    unique = {name: rows[0] for name, rows in by_name.items()
              if len(rows) == 1 and name not in spell_names}

    for item in items:
        data = item["data"]
        base, levels = families.get(item["id"], (item["name"].casefold(), {}))
        activations = list(data.get("activations") or [])
        if data.get("activation"):
            activations.append(data["activation"])
        # A precise activation reference disambiguates a shorter name in the
        # introduction. Do not assume that every item uses its own level.
        targets = {}
        for activation in activations:
            for match in EMPHASIS.finditer(activation.get("text") or ""):
                key = (match[1] or match[2] or "").casefold()
                target = unique.get(key)
                if target and target["id"] in families and target["data"]["level"] == data["level"]:
                    targets[families[target["id"]][0]] = target

        def linked(text):
            seen = set(re.findall(r"\]\((/item/[^)]+)\)", text))

            def replace(match):
                label = match[1] or match[2]
                if not label:
                    return match[0]
                name = label.casefold()
                target = targets.get(name) or unique.get(name)
                if not target or name == base or target is item or route(target) in seen:
                    return match[0]
                seen.add(route(target))
                return f"[{match[0]}]({route(target)})"

            return EMPHASIS.sub(replace, text)

        # Some sources already link the generic item. Only refine that link
        # if the activation explicitly names a tier of that exact family.
        for name, target in targets.items():
            generic = unique.get(name)
            if generic and generic is not target and families.get(generic["id"]) == families[target["id"]]:
                item["descr"] = item["descr"].replace(f"]({route(generic)})", f"]({route(target)})")
        item["descr"] = linked(item["descr"])
        for activation in activations:
            for key in ("description", "trigger", "effect", "text"):
                if activation.get(key):
                    activation[key] = linked(activation[key])
        if levels:
            links = [f"**{level}**" if target is item else f"[{level}]({route(target)})"
                     for level, target in sorted(levels.items())]
            item["descr"] += "\n\n**Levels** " + " · ".join(links)


def add_display_links(collections):
    traits = {t["name"].casefold(): route(t) for t in collections["traits.json"]}
    for creature in collections["creatures.json"]:
        for group in creature["data"].get("abilities", {}).values():
            for ability in group or []:
                text = ability.get("text") or ""
                linked = link_traits(text, traits)
                if linked != text:
                    ability["text"] = linked
                    ability.update(parse_ability_editor_fields(linked))

    for collection in ("hazards.json", "vehicles.json"):
        for entry in collections[collection]:
            data = entry["data"]
            for key in ("weaknesses", "resistances"):
                if isinstance(data.get(key), str):
                    data[key] = link_defenses(data[key], traits)

    link_items(collections["items.json"], {s["name"].casefold() for s in collections["spells.json"]})
