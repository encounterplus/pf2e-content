"""Printed pointers should navigate to the relevant topic in the module."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build import load_collections


class PageLinks(unittest.TestCase):
    def test_attribute_pointer_opens_the_creation_rules_not_later_level_boosts(self):
        packs = load_collections("0.9.4")
        rules = {x["slug"]: x for x in packs["rules.json"]}
        choice = rules["attribute-boosts-flaws-rules-2079"]
        self.assertIn("](/rule/character-creation-rules-2027)", choice["descr"])
        self.assertNotIn("page 19", choice["descr"])
        self.assertIn("Alternate Ancestry Boosts", choice["descr"])
        self.assertEqual(choice["sources"][0]["page"], 41)
        for heading in ("## Attribute Boosts", "## Attribute Flaws"):
            self.assertIn(heading, rules["character-creation-rules-2027"]["descr"])

    def test_cross_book_and_missing_target(self):
        from page_links import link_pages
        row = {"attributes": {"sourceId": "monster-core-2"}, "name": "Urglid",
               "slug": "urglid", "kind": "Creature",
               "data": {"details": "See Burial on page 96 of GM Core. See page 999."}}
        target = {"kind": "Rule", "slug": "burial-rules-2825", "name": "Burial",
                  "attributes": {"sourceId": "gm-core"}}
        packs = {"rules.json": [target], "creatures.json": [row]}
        link_pages(packs)
        self.assertIn("](/rule/burial-rules-2825)", row["data"]["details"])
        self.assertIn("page 999", row["data"]["details"])
        link_pages(packs)
        self.assertEqual(row["data"]["details"].count("/rule/burial-rules-2825"), 1)


if __name__ == "__main__":
    unittest.main()
