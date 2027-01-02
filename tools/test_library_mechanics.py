"""Check mechanical text as the player-facing views consume it."""

import json
import re
import unittest
from pathlib import Path


PACKS = Path(__file__).resolve().parents[1] / "compendium" / "packs"


def records(collection):
    for path in sorted(PACKS.glob(f"*/{collection}.json")):
        yield from json.loads(path.read_text(encoding="utf-8"))


def plain(text):
    return re.sub(r"\[([^\]]+)\]\(/[^)]+\)", r"\1", text)


class LibraryMechanics(unittest.TestCase):
    def test_ancestry_choices_and_senses(self):
        for entry in records("ancestries"):
            name, data = entry["name"], entry["data"]
            with self.subTest(ancestry=name):
                abilities = {e["name"]: e["text"] for e in data.get("abilities", [])}
                if name == "Hungerseed":
                    self.assertIn("/heritage/", abilities["Versatile Heritage"])
                    continue
                if entry["attributes"]["sourceId"] in {"cheliax", "feybound"}:
                    continue  # Separate pack review.
                self.assertNotIn("free", data["attributeBoosts"])
                key = "Free Attribute Boosts" if name in {"Human", "Orc"} else "Free Attribute Boost"
                self.assertIn("/rule/attribute-boosts-flaws-", abilities[key])
                self.assertIn("Intelligence modifier", abilities["Additional Languages"])
                if name in {"Merfolk", "Athamaru"}:
                    self.assertEqual(data["movement"]["swim"], 25)
                if name == "Dwarf":
                    self.assertIn("Darkvision", abilities)
                    self.assertIn("/item/clan-dagger-", abilities["Clan Dagger"])
                if name == "Awakened Animal":
                    self.assertNotIn("hp", data)
                    self.assertIn("10 HP", abilities["Size and Hit Points"])
                    self.assertEqual(abilities["Speed"].count("/heritage/"), 4)

    def test_damage_and_action_text_survive_conversion(self):
        invalid = re.compile(r"\b0d\d+|(?<!\w)-\d+d\d+|\((?:spell rank|item level|level)\)d\d+", re.I)
        for collection in ("spells", "actions", "feats", "items", "conditions"):
            for entry in records(collection):
                self.assertNotRegex(plain(entry["descr"]), invalid, entry["slug"])
        for action in records("actions"):
            if action["attributes"]["sourceId"] not in {"cheliax", "feybound"} and action["data"].get("actions"):
                self.assertTrue(action["descr"].startswith("**Cost** "), action["slug"])
        cases = {
            "conditions": {"Sickened": ("Fortitude", "critical success")},
            "actions": {"Buck": ("Trigger", "Reflex", "1d6"), "Swarming Assault": ("1d6", "1d4 rounds")},
            "items": {"Curare": ("Stage 1", "Stage 2", "Stage 3", "4d6"), "Engulfing Snare": ("10d8", "DC 34")},
            "feats": {"Draconic Paragon": ("Benefactor's Strike", "Dracomancer", "Kobold Breath")},
        }
        for collection, expected in cases.items():
            entries = {r["name"]: r for r in records(collection)}
            for name, parts in expected.items():
                for part in parts:
                    self.assertIn(part, plain(entries[name]["descr"]), name)

    def test_creature_ability_boundaries(self):
        dedalon = next(r for r in records("creatures") if r["name"] == "Dedalon")
        abilities = {
            entry["name"]: plain(entry["text"])
            for group in dedalon["data"]["abilities"].values() for entry in group
        }
        for name, term in {
            "Desiccation Vulnerability": "4d6 mental damage",
            "Sabotaging Desire": "2d6 mental damage",
            "Disarming Tendrils": "multiple attack penalty",
            "Change Shape": "takes on the appearance",
            "Retch Bilge Water": "13d6 poison damage",
        }.items():
            self.assertIn(term, abilities[name])

    def test_implement_benefits_are_reachable(self):
        implements = {
            f["name"]: f for f in records("feats")
            if f["attributes"]["sourceId"] == "dark-archive" and "### **Paragon Benefit**" in f["descr"]
        }
        self.assertEqual(len(implements), 9)
        for name, feat in implements.items():
            sections = re.split(r"### \*\*[^*]+\*\*", feat["descr"])
            self.assertEqual(len(sections), 5, name)
            self.assertTrue(all(s.strip() for s in sections[1:]), name)
        for item in records("items"):
            if item["attributes"]["sourceId"] == "dark-archive" and item["name"].endswith(" Implement"):
                feat = implements[item["name"].removesuffix(" Implement")]
                self.assertIn(f"(/feat/{feat['slug']})", item["descr"])

    def test_amp_and_variable_cast(self):
        spells = list(records("spells"))
        amps = [s for s in spells if s["attributes"]["sourceId"] == "dark-archive" and "**Amp**" in s["descr"]]
        self.assertEqual(len(amps), 18)
        for spell in spells:
            data = spell["data"]
            if data.get("cast") == "Single Action to Three Actions":
                self.assertEqual(data["castActions"], ["one", "two", "three"], spell["slug"])


if __name__ == "__main__":
    unittest.main()
