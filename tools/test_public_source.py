"""Check that content changes cannot silently bypass the source inventory."""

import hashlib
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build import BuildError, verify_sources


class PublicSourceTest(unittest.TestCase):
    def test_changed_missing_and_unpacked_files_require_review(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            book = root / "compendium/packs/example"
            book.mkdir(parents=True)
            inventory = {}
            for name in ("gm-tools.json", "groups.json", "pages.json", "CONTENT-LICENSES.md",
                         "COMMUNITY-USE-NOTICE.md", "compendium/packs/example/feats.json"):
                (root / name).write_bytes(b"[]")
                inventory[name] = hashlib.sha256(b"[]").hexdigest()
            (root / "reviewed-content.json").write_text(json.dumps(inventory))
            verify_sources(root)
            for path in (book / "feats.json", root / "pages.json", root / "compendium/raw.json"):
                with self.subTest(path=path):
                    path.write_bytes(b"[{}]")
                    with self.assertRaises(BuildError):
                        verify_sources(root)
                    if path.name == "raw.json":
                        path.unlink()
                    else:
                        path.write_bytes(b"[]")
            (book / "feats.json").unlink()
            with self.assertRaises(BuildError):
                verify_sources(root)


if __name__ == "__main__":
    unittest.main()
