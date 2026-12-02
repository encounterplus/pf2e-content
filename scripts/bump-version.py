#!/usr/bin/env python3
"""Set the module version in manifest.json and module.json.

Also rewrites the manifest's download URL for the new version.

Usage:
  python3 scripts/bump-version.py 1.0.1            # edit files only
  python3 scripts/bump-version.py 1.0.1 --commit   # + git commit
  python3 scripts/bump-version.py 1.0.1 --tag      # + git commit + annotated tag

Then push the tag: git push origin main && git push origin 1.0.1
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]


def fail(message: str) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(1)


def set_field(path: Path, key: str, value: str) -> None:
    """Edit one string field in place, keeping the file's own formatting."""
    text = path.read_text(encoding="utf-8")
    updated, count = re.subn(rf'("{key}"\s*:\s*")[^"]*(")', rf"\g<1>{value}\g<2>", text, count=1)
    if count != 1:
        fail(f"{path.name}: no {key!r} field")
    path.write_text(updated, encoding="utf-8")


def main() -> None:
    args = sys.argv[1:]
    if not args or not re.fullmatch(r"\d+\.\d+\.\d+", args[0]):
        fail("usage: scripts/bump-version.py <major.minor.patch> [--commit|--tag]")
    version, mode = args[0], (args[1] if len(args) > 1 else "")
    if mode not in {"", "--commit", "--tag"}:
        fail(f"unknown option: {mode}")

    manifest_path, module_path = REPO / "manifest.json", REPO / "module.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    old_version, old_download = manifest["version"], str(manifest["download"])
    marker = old_download.find("/releases/download/")
    if marker == -1:
        fail(f"cannot find the repository URL in manifest.json download {old_download!r}")
    download = f"{old_download[:marker]}/releases/download/{version}/{manifest['id']}.module"

    set_field(manifest_path, "version", version)
    set_field(manifest_path, "download", download)
    set_field(module_path, "version", version)

    print(f"{old_version} -> {version}")
    print(f"  download: {download}")

    git = lambda *command: subprocess.run(["git", *command], cwd=REPO, check=True)  # noqa: E731
    if mode in {"--commit", "--tag"}:
        git("add", "manifest.json", "module.json")
        git("commit", "-m", f"Bump version to {version}")
    if mode == "--tag":
        git("tag", "-a", version, "-m", version)
        print(f"\nNext: git push origin HEAD && git push origin {version}")
    elif not mode:
        print(f"\nNext: review, commit, then tag {version} and push.")


if __name__ == "__main__":
    main()
