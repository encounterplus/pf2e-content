"""Check the navigable text actually emitted to Encounter+."""

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build import load_collections


class DisplayLinks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packs = load_collections("0.9.4")
        cls.items = {row["name"]: row for row in cls.packs["items.json"]}

    def test_creature_type_in_ability_and_editor(self):
        creatures = {row["name"]: row for row in self.packs["creatures.json"]}
        for name, ability in [("Manananggal", "Separated Body"), ("Atrixyl", "Resonating Kick")]:
            if name == "Atrixyl" and name not in creatures:
                continue
            groups = creatures[name]["data"]["abilities"]
            entry = next(a for group in groups.values() for a in group if a["name"] == ability)
            for field in ("text", "description"):
                self.assertIn("[aberration](/trait/aberration)", entry[field])
                self.assertNotIn("[[", entry[field])

    def test_qualified_free_text_defense(self):
        dirigible = next(x for x in self.packs["vehicles.json"] if x["name"] == "Battle Dirigible")
        self.assertEqual(dirigible["data"]["weaknesses"], "[fire](/trait/fire) 15 until broken")

    def test_ambiguous_or_self_references_stay_plain(self):
        potion = self.items["Invisibility Potion"]["descr"]
        self.assertNotIn("/item/invisibility-gm-core", potion)
        self.assertIn("/spell/invisibility-player-core", potion)
        dragon = next(x for x in self.packs["creatures.json"] if x["name"] == "Adamantine Dragon (Adult)")
        self.assertNotIn("The [dragon](/trait/dragon)", str(dragon["data"]["abilities"]))
        leshy = next(x for x in self.packs["creatures.json"] if x["name"] == "Fungus Leshy")
        self.assertNotIn("[giant](/trait/giant) mushroom", str(leshy["data"]["abilities"]))

    def test_linked_ability_fields_still_match_editor(self):
        from creature_editor_data import parse_ability_editor_fields
        for creature in self.packs["creatures.json"]:
            for group in creature["data"].get("abilities", {}).values():
                for ability in group or []:
                    fields = parse_ability_editor_fields(ability.get("text") or "")
                    for key, value in fields.items():
                        self.assertEqual(ability.get(key), value, (creature["name"], ability["name"]))

    def test_lava_activation_and_description_open_matching_level(self):
        for item in self.items.values():
            if not item["name"].startswith("Eternal Eruption"):
                continue
            level = item["data"]["level"]
            suffix = "" if level == 5 else f" (Level {level})"
            self.assertEqual(item["name"], "Eternal Eruption" + suffix)
            lava = self.items["Frozen Lava" + suffix]
            self.assertEqual(lava["data"]["level"], level)
            activation = item["data"]["activations"][0]
            for text in (item["descr"], activation["text"], activation["effect"]):
                self.assertIn(f"](/item/{lava['slug']})", text)
                self.assertNotIn(f"](/item/{item['slug']})", text)

    def test_level_navigation_preserves_separate_shop_entries(self):
        potion = self.items["Healing Potion (Minor)"]
        slugs = re.findall(r"\]\(/item/(healing-potion-[^)]+)\)", potion["descr"])
        self.assertEqual(slugs, [f"healing-potion-{grade}-gm-core"
                                 for grade in ("lesser", "moderate", "greater", "major")])


if __name__ == "__main__":
    unittest.main()
