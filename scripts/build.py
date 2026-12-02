#!/usr/bin/env python3
"""Build dist/<id>.module from the ORC packs and the Operations Center.

The archive holds module.json and its banner, one <collection>.json per
collection (every pack's records merged and sorted), pages.json and
groups.json for the Operations Center, and the license notices.

Records are packed as stored, with three additions made here rather than in
the converters: data.sourceName (readable source and page), structured
creature damageParts, and systemVersion from module.json.

Usage: python3 scripts/build.py [output.module]
"""

from __future__ import annotations

import json
import re
import sys
import zipfile
from collections import defaultdict
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
PACKS = REPO / "compendium" / "packs"
FIXED_TIME = (2020, 1, 1, 0, 0, 0)
PACK_METADATA = {"module.json", "source.json", "manifest.json"}
SYSTEM_ID = "pf2e"
NOTICES = {
    "ORC-NOTICE.md": REPO / "compendium" / "ORC-NOTICE.md",
    "COMMUNITY-USE-NOTICE.md": REPO / "COMMUNITY-USE-NOTICE.md",
    "CONTENT-LICENSES.md": REPO / "CONTENT-LICENSES.md",
    "notices/ORC-SOURCES.json": REPO / "compendium" / "sources.json",
    "notices/ORC-SUMMARY.json": REPO / "compendium" / "summary.json",
}
PAGE_FILES = ("pages.json", "groups.json")
TOOL_FILE = "gm-tools.json"

DAMAGE_COMPONENT = re.compile(
    r"(^|(?P<connector>\s*(?:;|,|\bplus\b|\band\b)\s*))"
    r"(?P<amount>(?:\d+)?d\d+(?:\s*[+-]\s*\d+)?|\d+)(?=\s|$)",
    re.IGNORECASE,
)


class BuildError(Exception):
    pass


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise BuildError(f"{path.relative_to(REPO)}: invalid JSON: {exc}") from exc


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def parse_damage_parts(value: object) -> list[dict[str, str]]:
    """Split natural-language damage into editable, explicitly rollable parts."""
    if not isinstance(value, str) or not value.strip():
        return []

    text = value.strip()
    matches = list(DAMAGE_COMPONENT.finditer(text))
    if not matches:
        amount, separator, details = text.partition(" ")
        return [{"name": amount, "details": details if separator else ""}]

    parts: list[dict[str, str]] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        part = {
            "name": re.sub(r"\s+", "", match.group("amount")),
            "details": text[match.end("amount") : end].strip(),
        }
        connector = match.group("connector")
        if parts and connector:
            part["connector"] = {
                ";": "; ",
                ",": ", ",
                "plus": " plus ",
                "and": " and ",
            }[connector.strip().casefold()]
        parts.append(part)
    return parts


def add_creature_damage_parts(record: dict) -> None:
    if record.get("kind") != "Creature":
        return
    attacks = record.get("data", {}).get("attacks", [])
    if not isinstance(attacks, list):
        return
    for attack in attacks:
        if not isinstance(attack, dict) or isinstance(attack.get("damageParts"), list):
            continue
        parts = parse_damage_parts(attack.get("damage"))
        if parts:
            attack["damageParts"] = parts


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


def load_collections(system_version: str) -> dict[str, list[dict]]:
    collections: dict[str, list[dict]] = defaultdict(list)
    seen: dict[str, Path] = {}

    def accept(path: Path, record: object) -> dict:
        if not isinstance(record, dict):
            raise BuildError(f"{path.relative_to(REPO)}: expected an array of objects")
        record_id = str(record.get("id") or "")
        if not record_id:
            raise BuildError(f"{path.relative_to(REPO)}: record without an id")
        if record_id in seen:
            raise BuildError(
                f"duplicate entity id {record_id} in "
                f"{seen[record_id].relative_to(REPO)} and {path.relative_to(REPO)}"
            )
        if record.get("system") != SYSTEM_ID:
            raise BuildError(
                f"{path.relative_to(REPO)}: {record.get('name')!r} has system "
                f"{record.get('system')!r}, expected {SYSTEM_ID!r}"
            )
        seen[record_id] = path
        record["systemVersion"] = system_version
        return record

    packs = sorted(p for p in PACKS.iterdir() if (p / "module.json").is_file())
    if not packs:
        raise BuildError(f"no packs found in {PACKS.relative_to(REPO)}")
    for pack in packs:
        for path in sorted(pack.glob("*.json")):
            if path.name in PACK_METADATA:
                continue
            records = load_json(path)
            if not isinstance(records, list):
                raise BuildError(f"{path.relative_to(REPO)}: expected a JSON array")
            for record in records:
                accept(path, record)
                add_source_name(record)
                add_creature_damage_parts(record)
            collections[path.name].extend(records)

    tools_path = REPO / TOOL_FILE
    for record in load_json(tools_path):
        if (record.get("attributes") or {}).get("license") != "Project-Code":
            raise BuildError(f"{TOOL_FILE}: every tool must carry the Project-Code marker")
        collections[TOOL_FILE].append(accept(tools_path, record))

    for records in collections.values():
        records.sort(key=sort_key)
    return dict(sorted(collections.items()))


def read_metadata() -> tuple[dict, dict]:
    module = load_json(REPO / "module.json")
    manifest = load_json(REPO / "manifest.json")
    errors = []
    for field in ("id", "version"):
        if module.get(field) != manifest.get(field):
            errors.append(
                f"{field} differs: module.json {module.get(field)!r}, "
                f"manifest.json {manifest.get(field)!r}"
            )
    if module.get("system") != SYSTEM_ID:
        errors.append(f"module.json: system must be {SYSTEM_ID!r}")
    if not module.get("systemVersion"):
        errors.append("module.json: systemVersion is required")
    expected_tail = f"/releases/download/{module.get('version')}/{module.get('id')}.module"
    if not str(manifest.get("download") or "").endswith(expected_tail):
        errors.append(f"manifest.json: download must end with {expected_tail}")
    if errors:
        raise BuildError("\n".join(errors))
    return module, manifest


def add_bytes(bundle: zipfile.ZipFile, name: str, content: bytes) -> None:
    info = zipfile.ZipInfo(name, date_time=FIXED_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o100644 << 16
    bundle.writestr(info, content)


def build(target: Path) -> dict:
    module, _ = read_metadata()
    collections = load_collections(str(module["systemVersion"]))

    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as bundle:
        add_bytes(bundle, "module.json", (REPO / "module.json").read_bytes())
        for key in ("banner", "image"):
            if module.get(key):
                add_bytes(bundle, module[key], (REPO / module[key]).read_bytes())
        for name, records in collections.items():
            add_bytes(bundle, name, json_bytes(records))
        for name in PAGE_FILES:
            add_bytes(bundle, name, json_bytes(load_json(REPO / name)))
        for name, source in NOTICES.items():
            add_bytes(bundle, name, source.read_bytes())

    return {
        "module": target.name,
        "version": module["version"],
        "systemVersion": module["systemVersion"],
        "collections": {name: len(records) for name, records in collections.items()},
        "records": sum(len(records) for records in collections.values()),
        "pages": len(load_json(REPO / "pages.json")),
        "bytes": target.stat().st_size,
    }


def main() -> int:
    try:
        module, _ = read_metadata()
        target = (
            Path(sys.argv[1]).resolve()
            if len(sys.argv) > 1
            else REPO / "dist" / f"{module['id']}.module"
        )
        summary = build(target)
    except BuildError as exc:
        print(f"Build failed:\n{exc}", file=sys.stderr)
        return 1
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
