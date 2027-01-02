#!/usr/bin/env python3
"""Run every content check: Operations Center links, validators, regressions.

The contract tests read the PF2E system's forms, views and types; set
PF2E_SYSTEM when the system isn't at ../../systems/pf2e (see
tools/system_path.py).

Usage:
  python3 tools/check.py                 # validate the sources
  python3 tools/check.py --module PATH   # also inspect a built .module
  python3 tools/check.py --json          # one compact JSON line
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any


REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from build import BuildError, NOTICES, PAGE_FILES, TOOL_FILE, load_collections, verify_sources
from publication import EXTERNAL_SLUG_SUFFIX, ROUTE, ROUTE_BY_KIND, has_list, pack_counts, route

PACKS = REPO / "compendium" / "packs"
SYSTEM_ID = "pf2e"
VALIDATORS = (
    "validate_public_orc_compendium.py",
    "test_public_source.py",
    "test_animal_companions.py",
    "test_page_links.py",
    "test_display_links.py",
    "test_recovered_mechanics.py",
    "test_library_mechanics.py",
    "test_pack_completeness.py",
    "test_creature_editability.py",
    "test_creature_spellcasting.py",
    "test_hazard_vehicle_mechanics.py",
    "test_reference_tables.py",
    "test_spell_area_templates.py",
)


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def pack_slugs(filename: str) -> set[str]:
    return {
        str(record.get("slug") or "")
        for path in sorted(PACKS.glob(f"*/{filename}"))
        for record in load_json(path)
    }


def check_tracked_files() -> list[str]:
    """The public Git tree must not carry a second set of data outside the packs."""
    if not (REPO / ".git").exists():
        return []
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=REPO, text=True)
    inputs = {"module.json", "manifest.json", "reviewed-content.json", TOOL_FILE, *PAGE_FILES}
    data_types = {".json", ".json5", ".jsonl", ".csv", ".tsv", ".pdf", ".epub",
                  ".sqlite", ".sqlite3", ".module", ".system", ".bundle", ".zip"}
    return [
        f"unexpected data outside the content inventory: {name}"
        for name in tracked.split("\0")
        if not name.startswith("compendium/") and name not in inputs
        and Path(name).suffix.casefold() in data_types
    ]


def check_operations_center() -> list[str]:
    errors: list[str] = []
    pages = load_json(REPO / "pages.json")
    groups = load_json(REPO / "groups.json")
    page_slugs = {str(page.get("slug") or "") for page in pages}
    group_ids = {str(group.get("id") or "") for group in groups}
    record_ids = [str(record.get("id") or "") for record in pages + groups]
    if not pages or not groups:
        errors.append("Operations Center pages and groups must not be empty")
    if "" in page_slugs or len(page_slugs) != len(pages):
        errors.append("pages.json: missing or duplicate page slug")
    if "" in record_ids or len(record_ids) != len(set(record_ids)):
        errors.append("pages/groups: missing or duplicate record id")

    targets = {
        "page": page_slugs,
        "rule": pack_slugs("rules.json"),
        "action": pack_slugs("actions.json"),
        "table": pack_slugs("tables.json"),
        "gm-tool": {str(tool.get("slug") or "") for tool in load_json(REPO / "gm-tools.json")},
    }
    for page in pages:
        slug = str(page.get("slug") or "")
        content = str(page.get("content") or "")
        if str(page.get("parentId") or "") not in group_ids:
            errors.append(f"pages.json: {slug} has an unknown parent group")
        if "<style data-pf2e-operations-center>" not in content or ".pf2e-ops {" not in content:
            errors.append(f"pages.json: {slug} is missing its standalone page styles")
        if slug != "pf2e-operations-center" and 'href="/page/pf2e-operations-center"' not in content:
            errors.append(f"pages.json: {slug} has no Home breadcrumb")
        for route, known in targets.items():
            for target in re.findall(rf'href="/{route}/([^"]+)"', content):
                if target not in known:
                    errors.append(f"pages.json: {slug} links to unknown {route} {target}")

    for tool in load_json(REPO / "gm-tools.json"):
        if tool.get("system") != SYSTEM_ID:
            errors.append(f"gm-tools.json: {tool.get('slug')} has system {tool.get('system')!r}")
    return errors


def run_validator(script: str) -> tuple[bool, str]:
    result = subprocess.run(
        [sys.executable, str(REPO / "tools" / script)],
        cwd=REPO,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    return result.returncode == 0, lines[-1] if lines else script


def run_node_tests() -> tuple[bool, str]:
    node = os.environ.get("NODE") or shutil.which("node")
    tests = sorted((REPO / "tests").glob("*.test.cjs"))
    if not node:
        return False, "Node.js is required for the content regression tests"
    result = subprocess.run(
        [node, "--test", *(str(path) for path in tests)],
        cwd=REPO,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    if result.returncode == 0:
        return True, f"Passed {len(tests)} content regression files"
    lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    failure = next(
        (line for line in reversed(lines) if line.startswith(("✖", "not ok"))),
        None,
    )
    return False, failure or (lines[-1] if lines else "content regressions failed")


def inspect_module(path: Path) -> tuple[dict[str, Any], list[str]]:
    errors: list[str] = []
    metadata = load_json(REPO / "module.json")
    pages = {name: load_json(REPO / name) for name in PAGE_FILES}
    try:
        collections = load_collections(str(metadata["systemVersion"]))
    except BuildError as exc:
        return {}, [str(exc)]
    summary = pack_counts(collections)
    destinations = {route(r) for group in collections.values() for r in group if r["kind"] in ROUTE_BY_KIND}
    destinations.update("/page/" + page["slug"] for page in pages["pages.json"])
    destinations.update("/gm-tool/" + tool["slug"] for tool in collections["gm-tools.json"])
    routes = set(ROUTE_BY_KIND.values()) | {"page", "gm-tool"}

    # Guard against solving a name match by dropping a whole class,
    # an ordinary use of "Set", or an otherwise usable equipment entry.
    keep = {
        "/class/champion-player-core-2", "/class/cleric-player-core",
        "/feat/skillful-tail-player-core", "/feat/social-purview-player-core-2",
        "/feat/minion-guise-player-core-2", "/language/jyoti",
        "/feat/solar-rejuvenation-player-core", "/trait/class", "/trait/div", "/trait/strix",
        "/rule/recall-knowledge-rules-2638", "/item/writing-set-player-core",
        "/item/kusarigama-tian-xia-character-guide-weapon-weapon-291",
        "/spell/biting-words-impossible-magic-spell-spell-2636",
        "/item/memento-mori-staff-impossible-magic-equipment-equipment-5166",
    }
    if keep - destinations:
        errors.append(f"missing required records: {sorted(keep - destinations)}")
    def check_targets(record):
        # The creature template builds these links from codes at render time.
        if record.get("kind") == "Creature":
            for code in record["data"].get("languages", []):
                if f"/language/{code}" not in destinations:
                    errors.append(f"{record['name']} links to missing /language/{code}")
        for match in ROUTE.finditer(str(record)):
            ref = match[0].replace("/table-roll/", "/table/")
            if ref.split("/")[1] in routes and ref not in destinations and not ref.endswith(EXTERNAL_SLUG_SUFFIX):
                errors.append(f"{record['name']} links to missing {ref}")

    for page in pages["pages.json"]:
        check_targets(page)

    expected = sum(sum(kinds.values()) for kinds in summary.values())
    expected_tools = len(load_json(REPO / "gm-tools.json"))
    orc = tools = 0
    ids: set[str] = set()
    with zipfile.ZipFile(path) as bundle:
        names = set(bundle.namelist())
        assets = {metadata[key] for key in ("banner", "image") if metadata.get(key)}
        expected_files = {"module.json", *assets, *pages, *collections, *NOTICES, "notices/ORC-SUMMARY.json"}
        if len(names) != len(bundle.namelist()):
            errors.append("duplicate archive member")
        if names != expected_files:
            errors.append(f"unexpected or missing module files: {sorted(names ^ expected_files)}")
        for name, source in {**NOTICES, **{asset: REPO / asset for asset in assets}}.items():
            if name in names and bundle.read(name) != source.read_bytes():
                errors.append(f"module contains a stale notice or asset: {name}")
        for name, value in {"module.json": metadata, **pages, "notices/ORC-SUMMARY.json": summary}.items():
            if name in names and json.loads(bundle.read(name)) != value:
                errors.append(f"module differs from expected {name}")
        for name in sorted(names & collections.keys()):
            records = json.loads(bundle.read(name))
            if records != collections[name]:
                errors.append(f"{name} does not match the reviewed source records")
            for record in records:
                check_targets(record)
                if record.get("kind") == "Deity" or has_list(record) or "/deity/" in str(record).casefold():
                    errors.append(f"{name} contains a withheld deity or reference")
                    break
                record_id = str(record.get("id") or "")
                if not record_id or record_id in ids:
                    errors.append(f"missing or duplicate entity id in {name}")
                    break
                ids.add(record_id)
                if record.get("system") != SYSTEM_ID:
                    errors.append(f"wrong entity system in {name}: {record.get('system')!r}")
                    break
                if record.get("systemVersion") != metadata.get("systemVersion"):
                    errors.append(f"entity systemVersion differs from module.json in {name}")
                    break
                license_name = (record.get("attributes") or {}).get("license")
                if license_name == "ORC-1.0a":
                    orc += 1
                    if not str((record.get("data") or {}).get("sourceName") or "").strip():
                        errors.append(f"entity is missing its packaged source name in {name}")
                        break
                elif license_name == "Project-Code" and name == "gm-tools.json":
                    tools += 1
                else:
                    errors.append(f"unexpected entity license in {name}: {license_name!r}")
                    break
    if orc != expected:
        errors.append(f"ORC record count {orc} != expected {expected}")
    if tools != expected_tools:
        errors.append(f"GM tool record count {tools} != expected {expected_tools}")
    return {"orcRecords": orc, "toolRecords": tools, "bytes": path.stat().st_size}, errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--module", type=Path, help="also inspect a built .module archive")
    parser.add_argument("--json", action="store_true", help="emit one compact JSON line")
    args = parser.parse_args()

    try:
        verify_sources(REPO)
    except BuildError as exc:
        if args.json:
            print(json.dumps({"ok": False, "errors": [str(exc)]}))
        else:
            print(exc, file=sys.stderr)
        return 1

    errors = check_tracked_files() + check_operations_center()
    results: dict[str, str] = {}
    for script in VALIDATORS:
        ok, message = run_validator(script)
        results[script] = message
        if not ok:
            errors.append(f"{script}: {message}")
    ok, message = run_node_tests()
    results["node-tests"] = message
    if not ok:
        errors.append(f"node-tests: {message}")

    report: dict[str, Any] = {"ok": False, "checks": results}
    if args.module:
        report["module"], module_errors = inspect_module(args.module)
        errors.extend(module_errors)
    report["ok"] = not errors
    report["errors"] = errors

    if args.json:
        print(json.dumps(report, separators=(",", ":"), ensure_ascii=False))
    else:
        for name, message in results.items():
            print(f"{name}: {message}")
        if "module" in report:
            print(f"module: {json.dumps(report['module'])}")
        for error in errors:
            print(f"ERROR {error}", file=sys.stderr)
        print("OK" if report["ok"] else f"FAILED ({len(errors)} errors)")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
