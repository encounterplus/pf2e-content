"""Link reviewed print references to topics, never arbitrary entries on that page."""
import re

from publication import route

# Keyed by the referring book. Values are the Remaster rule IDs, including
# cross-book references. A named topic overrides a page shared by several rules.
PLAYER = {
    11: 3305, 19: 2027, 20: 2074, 21: 2098, 24: 2037, 25: 2038,
    29: 2065, 34: 2070, 35: 2072, 52: 2627, 74: 2085, 84: 2094, 89: 2095,
    113: "/class/cleric-player-core", 206: 2112, 215: 2127, 227: 2134,
    236: "/rule/crafting-skill-player-core", 239: "/action/make-an-impression-player-core",
    240: "/rule/lore-skill-player-core", 248: 2142, 252: 3188, 259: "/feat/pet-player-core",
    264: "/feat/virtuosic-performer-player-core", 268: 3418, 269: 2160, 270: 2163,
    271: 2172, 272: 2179, 273: 2166, 276: 2199, 277: 2193, 282: 2202, 283: 2203,
    287: "/item/basic-crafter-s-book-player-core", 291: 2208, 390: 2258, 400: 2278, 402: 2288,
    403: 2292, 404: 2297, 406: 2301, 413: 2333, 415: 2342,
    418: "/action/strike-player-core", 419: "/action/sustain-player-core",
    426: 2382, 428: 2384, 431: 3280, 434: 2414, 440: 2447,
}
GM = {
    7: 2471, 9: 2478, 11: 2482, 13: 2491, 15: 2497, 18: 2508, 24: 2539,
    26: 2545, 30: 2564, 31: 2565, 33: 2572, 36: 2581, 38: 2592, 39: 2593, 41: 2595,
    42: 2598, 43: 2602, 45: 2608, 47: 2616, 48: 2617, 50: 2622, 52: 2627,
    53: 2629, 54: 2637, 55: 2643, 57: 2649, 58: 2655, 59: 2656, 61: 2661,
    63: 2891, 68: 2688, 69: 2693, 71: 2703, 72: 2709, 73: 2710, 74: 2713,
    75: 2715, 76: 2719, 78: 2729, 82: 2739, 83: 2741, 84: 2751, 85: 2762,
    90: 2768, 92: 2795, 93: 2813, 95: 2814, 96: 2823, 98: 2846,
    100: "/hazard/armageddon-orb-gm-core", 104: "/hazard/slamming-door-gm-core",
    107: "/hazard/poisoned-dart-gallery-gm-core", 109: 2864, 112: 2874,
    120: 2896, 128: 2919, 130: 2923, 131: 2933, 156: 3049, 168: 2999, 184: 3028,
    186: 3037, 187: 3040, 190: 3045, 192: 3049, 195: 3058, 196: 3059, 198: 3068, 200: 3072,
    202: 3084, 204: 3096, 206: 3103, 208: "/table/random-terrain-type-gm-core",
    209: 3114, 210: 3116, 212: 3128, 247: 2615, 248: 3185, 294: 2215, 295: 2218,
    309: 3256, 405: 2139, 430: 2389, 435: 2423, 437: 2439, 438: 2442, 440: 2447,
}
BOOKS = {
    "gm-core": GM, "player-core": PLAYER,
    "battlecry": {76: 3422},
    "draconic-codex": {229: "/action/improved-grab-monster-core"},
    "guns-and-gears-remastered": {
        12: 1599, 18: "/feat/weapon-innovation-guns-and-gears-remastered",
        72: 1622, 146: 1648, 148: 1648,
    },
    "war-of-immortals": {170: 1914},
    "impossible-magic": {101: 3692},
    "monster-core-2": {96: 2825},
    "npc-core": {168: 3369},
    "player-core-2": {291: 2208},
    "tian-xia-character-guide": {82: "/ancestry/yaoguai-tian-xia-character-guide-ancestry-ancestry-93"},
}
# Match only the preceding clause. A single paragraph may cite several topics.
TOPICS = {
    "player-core": {
        24: {"sidebar": 2033}, 240: {"ancestry": 2074},
        276: {"weapon traits": 2202}, 277: {"unarmed": 2191},
        282: {"propulsive": "/trait/propulsive", "agile": "/trait/agile"},
        404: {"wisdom modifier": 2298}, 419: {"dismiss": "/action/dismiss-player-core"},
    },
    "gm-core": {
        30: {"party kill": 2572}, 31: {"non-combat level": 2566},
        41: {"follow the expert": 2596, "investigate": 2597},
        54: {"239": 2636, "246": 2642}, 55: {"track": 2645},
        57: {"advancement speeds": 2654, "party": 2652, "hero points": 2654},
        68: {"recipes": 2692},
        74: {"organizations": 2711, "locations": 2712, "treasure": 2714},
        75: {"budget": 2717}, 84: {"level 0": 2754},
        100: {"bloodthirsty": "/hazard/bloodthirsty-urge-gm-core"},
        107: {"quicksand": "/hazard/quicksand-gm-core"},
        212: {"uncontrolled": 3131}, 438: {"travel speed": 2441},
    },
}

PAGE = re.compile(r"(?<!\[)\b(?:on )?pages? (\d+)(?:[–—-]\d+)?\b", re.I)
RULE_ID = re.compile(r"(?:^|-)rules-(\d+)$")


def link_pages(collections):
    targets = {}
    for entries in collections.values():
        for row in entries:
            if row["kind"] == "Tool":
                continue
            targets[route(row)] = row
            rule_id = RULE_ID.search(row["slug"])
            if row["kind"] == "Rule" and rule_id:
                targets[int(rule_id[1])] = row

    for entries in collections.values():
        for row in entries:
            book = row["attributes"].get("sourceId")
            if book not in BOOKS:
                continue
            if row.get("descr"):
                row["descr"] = _link_text(row["descr"], row, book, targets)
            if row["kind"] in ("Class", "Creature", "Feat", "Archetype"):
                _link_fields(row["data"], row, book, targets)


def _link_fields(data, row, book, targets):
    if isinstance(data, list):
        for item in data:
            _link_fields(item, row, book, targets)
    elif isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, str):
                if key in ("text", "description", "damage", "details", "prerequisites", "benefits"):
                    data[key] = _link_text(value, row, book, targets)
            else:
                _link_fields(value, row, book, targets)


def _link_text(text, row, book, targets):
    if "page" not in text.lower():
        return text
    if row["slug"] == "attribute-boosts-flaws-rules-2079" and 2027 in targets:
        text = text.replace("attribute boosts to increases", "attribute boosts to increase")
        text = text.replace(
            "For more about attribute boosts and flaws, see page 19.",
            "For the full rules, see [Character Creation](/rule/character-creation-rules-2027) "
            "under **Attribute Boosts** and **Attribute Flaws**.",
        )
    if row["slug"] == "character-creation-rules-2027":
        text = text.replace("Attribute Modifiers on page 19", "the Attribute Modifier Overview below")
        text = text.replace("the steps on pages 18–27", "the following steps")
    if row["slug"] == "chapter-3-classes-rules-2098" and 2112 in targets:
        text = text.replace("**Companions and Familiars** on page 206",
                            "**[Companions and Familiars](/rule/companions-rules-2112)**")
    if row["slug"] == "cost-rules-2258":
        text = text.replace("Ritual Table on page 390", "Ritual Table below")
    if row["slug"] == "setting-your-scale-rules-3037":
        text = text.replace("Scales table (page 186)", "Scales table below")

    # An existing inline link already serves the purpose of its parenthetical.
    def redundant(match):
        number = int(match["number"])
        prior = text[:match.start()].rsplit("\n", 1)[-1][-130:]
        keys = [BOOKS[book].get(number), *TOPICS.get(book, {}).get(number, {}).values()]
        if any(key in targets and f"]({route(targets[key])})" in prior for key in keys):
            return ""
        return match[0]

    text = re.sub(r"(?: (?P<bracket>\()page |, page | (?:found )?on page )"
                  r"(?P<number>\d+)\b(?(bracket)\))", redundant, text)

    def replace(match):
        number = int(match[1])
        before = text[:match.start()].rsplit("\n", 1)[-1].lower()
        choices = TOPICS.get(book, {}).get(number, {})
        key = next((v for hint, v in choices.items() if hint in before[-125:]),
                   BOOKS[book].get(number))
        target = targets.get(key)
        if not target or target["slug"] == row["slug"]:
            return match[0]
        url = route(target)
        if f"]({url})" in before:
            return match[0]
        prefix = "in " if match[0].lower().startswith("on ") else ""
        return f"{prefix}[{target['name']}]({url})"

    linked = PAGE.sub(replace, text)
    # Link the topic itself, e.g. "**Styles (page 69)**" or "**Leveling Up** on page 29".
    return re.sub(
        r"\b(?P<title>[\w’' &/-]{2,48}?)(?P<bold>\*\*)? (?:(?P<paren>\()|in )\["
        r"(?P=title)\](?P<url>\(/[a-z-]+/[\w-]+\))(?(paren)\))",
        r"[\g<title>]\g<url>\g<bold>", linked, flags=re.I,
    )
