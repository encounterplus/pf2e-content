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
PACKS = REPO / "compendium" / "packs"
SYSTEM_ID = "pf2e"
VALIDATORS = (
    "validate_public_orc_compendium.py",
    "test_compendium_conversion.py",
    "test_creature_editability.py",
    "test_creature_spellcasting.py",
    "test_hazard_vehicle_mechanics.py",
    "test_reference_tables.py",
    "test_spell_area_templates.py",
)
REQUIRED_NOTICES = (
    "ORC-NOTICE.md",
    "COMMUNITY-USE-NOTICE.md",
    "CONTENT-LICENSES.md",
    "notices/ORC-SOURCES.json",
    "notices/ORC-SUMMARY.json",
)


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def pack_slugs(filename: str) -> set[str]:
    return {
        str(record.get("slug") or "")
        for path in sorted(PACKS.glob(f"*/{filename}"))
        for record in load_json(path)
    }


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
    expected = sum(sum(kinds.values()) for kinds in load_json(REPO / "compendium" / "summary.json").values())
    expected_tools = len(load_json(REPO / "gm-tools.json"))
    orc = tools = 0
    ids: set[str] = set()
    with zipfile.ZipFile(path) as bundle:
        names = set(bundle.namelist())
        junk = sorted(
            name for name in names
            if "__MACOSX" in name or Path(name).name.startswith("._") or Path(name).name == ".DS_Store"
        )
        if junk:
            errors.append(f"module archive contains macOS junk: {junk[:3]}")
        for required in ("module.json", "pages.json", "groups.json", *REQUIRED_NOTICES):
            if required not in names:
                errors.append(f"module archive missing {required}")
        module = json.loads(bundle.read("module.json")) if "module.json" in names else {}
        for name in sorted(n for n in names if n.endswith(".json") and "/" not in n):
            if name in {"module.json", "pages.json", "groups.json"}:
                continue
            for record in json.loads(bundle.read(name)):
                record_id = str(record.get("id") or "")
                if not record_id or record_id in ids:
                    errors.append(f"missing or duplicate entity id in {name}")
                    break
                ids.add(record_id)
                if record.get("system") != SYSTEM_ID:
                    errors.append(f"wrong entity system in {name}: {record.get('system')!r}")
                    break
                if record.get("systemVersion") != module.get("systemVersion"):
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

    errors = check_operations_center()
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
