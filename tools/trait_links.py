"""Resolve parameterized traits to their shared reference entries."""

import re

PARAMETERIZED_TRAIT_NAMES = {
    "additive": "Additive",
    "attached": "Attached",
    "capacity": "Capacity",
    "deadly": "Deadly",
    "deflecting": "Deflecting",
    "entrench": "Entrench",
    "fatal": "Fatal",
    "fatal-aim": "Fatal Aim",
    "hefty": "Hefty",
    "integrated": "Integrated",
    "jousting": "Jousting",
    "reach": "Reach",
    "scatter": "Scatter",
    "shield-throw": "Shield Throw",
    "thrown": "Thrown",
    "two-hand": "Two-Hand",
    "versatile": "Versatile",
    "volley": "Volley",
}

PARAMETERIZED_TRAIT_PATTERNS = (
    (re.compile(r"additive-?\d+$"), "additive"),
    (re.compile(r"attached-to-.+$"), "attached"),
    (re.compile(r"capacity-\d+$"), "capacity"),
    (re.compile(r"deadly-(?:\d+)?d\d+$"), "deadly"),
    (re.compile(r"deflecting-.+$"), "deflecting"),
    (re.compile(r"entrench-(?:melee|ranged)$"), "entrench"),
    (re.compile(r"fatal-aim-d\d+$"), "fatal-aim"),
    (re.compile(r"fatal-d\d+$"), "fatal"),
    (re.compile(r"hefty-\d+$"), "hefty"),
    (re.compile(r"integrated-.+$"), "integrated"),
    (re.compile(r"jousting-d\d+$"), "jousting"),
    (re.compile(r"reach-\d+(?:-feet)?$"), "reach"),
    (re.compile(r"scatter-\d+$"), "scatter"),
    (re.compile(r"shield-throw-\d+$"), "shield-throw"),
    (re.compile(r"thrown-\d+(?:-feet)?$"), "thrown"),
    (re.compile(r"two-hand-d\d+$"), "two-hand"),
    (re.compile(r"versatile-[a-z]+$"), "versatile"),
    (re.compile(r"volley-\d+$"), "volley"),
)

GENERIC_TRAIT_SLUG_ALIASES = {
    "attached-player-core-trait-trait-539": "attached",
    "deadly-player-core-trait-trait-570": "deadly",
    "fatal-player-core-trait-trait-597": "fatal",
    "jousting-player-core-trait-trait-638": "jousting",
    "two-hand-player-core-trait-trait-718": "two-hand",
    "versatile-player-core-trait-trait-724": "versatile",
    "volley-player-core-trait-trait-730": "volley",
}

LEGACY_TRAIT_REPLACEMENTS: dict[str, str | None] = {
    "locathah": "athamaru",
    "metamagic": "spellshape",
    "negative": "void",
    "no-alignment": None,
    "positive": "vitality",
}


def normalized_trait_token(value: str) -> str:
    value = value.strip().casefold().replace("_", "-").replace(" ", "-")
    return re.sub(r"-+", "-", value)


def parameterized_trait_family(value: str) -> str | None:
    token = normalized_trait_token(value)
    if token in PARAMETERIZED_TRAIT_NAMES:
        return token
    alias = GENERIC_TRAIT_SLUG_ALIASES.get(token)
    if alias:
        return alias
    for pattern, family in PARAMETERIZED_TRAIT_PATTERNS:
        if pattern.fullmatch(token):
            return family
    return None


def canonical_trait_slug(value: str) -> str:
    token = normalized_trait_token(value)
    replacement = LEGACY_TRAIT_REPLACEMENTS.get(token, token)
    if replacement is None:
        return token
    return parameterized_trait_family(token) or replacement
