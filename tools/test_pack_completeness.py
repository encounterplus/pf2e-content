"""Mechanical invariants from the reviewed Cheliax and Feybound sources."""

import json
import re
import unittest
from pathlib import Path

from publication import add_ancestry_tip, route


PACKS = Path(__file__).resolve().parents[1] / "compendium" / "packs"
BOOKS = ("cheliax", "feybound")


def records(collection):
    for book in BOOKS:
        path = PACKS / book / f"{collection}.json"
        if path.exists():
            yield from json.loads(path.read_text(encoding="utf-8"))


class PackCompleteness(unittest.TestCase):
    def test_mechanical_introductions(self):
        for ancestry in records("ancestries"):
            self.assertFalse(ancestry["data"]["summary"])
            add_ancestry_tip(ancestry)
            self.assertTrue(ancestry["data"]["summary"], ancestry["name"])
        for entry in records("archetypes"):
            intro, feats = entry["descr"].split("- [", 1)
            self.assertNotIn("**Prerequisites**", intro)
            self.assertIn("Dedication](/feat/", feats)
            if entry["name"] == "Hellbound Aspirant":
                self.assertNotIn("Invoke Infernal Bargain", intro)
                self.assertNotIn("half your level", intro)
                dedication = next(x for x in records("feats") if x["name"] == "Hellbound Aspirant Dedication")
                self.assertIn("Invoke Infernal Bargain", dedication["descr"])
            elif entry["name"] == "Wild Hunter":
                self.assertIn("**Access**", intro)

    def test_upgrades_replace_inherited_values(self):
        items = {r["name"]: r for r in records("items")}
        cases = [
            ("Blood Red Bludgeon (Greater)", "+2 striking", "+1 striking"),
            ("Blood Red Bludgeon (Greater)", "1d8", "1d4"),
            ("Tulgey Wood Breastplate (Greater)", "+2 resilient", "+1 wooden"),
            ("Iron Horseshoe (Greater)", "3 rounds", "1 round"),
            ("Grave Gown (Greater)", "4d8", "2d8"),
            ("Grave Gown (Major)", "7d8", "2d8"),
            ("Nemesis Shawl (Greater)", "15d6", "13d6"),
            ("Nemesis Shawl (Greater)", "DC 38", "DC 34"),
            ("Jester's Bell (Greater)", "resistance 5", "resistance 2"),
            ("Jester's Bell (Major)", "resistance 10", "resistance 2"),
        ]
        for name, expected, obsolete in cases:
            with self.subTest(item=name):
                item = items[name]
                if name.startswith(("Grave Gown", "Nemesis Shawl")):
                    activation = item["data"]["activations"][0]
                    for field in ("text", "effect"):
                        self.assertIn(expected, activation[field])
                else:
                    self.assertIn(expected, item["descr"])
                self.assertNotIn(obsolete, json.dumps(item))
        self.assertIn("+1 striking", items["Blood Red Bludgeon"]["descr"])
        self.assertIn("1d4", items["Blood Red Bludgeon"]["descr"])
        self.assertNotIn("1d8", str(items["Blood Red Bludgeon (Greater)"]["data"]))
        for tier, dc in (("Greater", 23), ("Major", 27)):
            bell = items[f"Jester's Bell ({tier})"]
            self.assertIn(f"is {dc}.", bell["descr"])
            self.assertNotIn("resistance", bell["data"]["activation"]["text"])
        for element, damage in (("Fire", "fire"), ("Air", "electricity"), ("Water", "cold")):
            robe = items[f"Armorskin Robes Of {element}"]
            self.assertIn(f"resistance 5 to [{damage}]", robe["descr"])
            effect = robe["data"]["activations"][0]["effect"]
            self.assertNotIn(f"resistance 5 to {damage}", effect)
            self.assertIn("While activated", effect)
        self.assertIn("24 hours", items["Eversweep (Greater)"]["descr"])

    def test_ancestry_choices_are_visible_and_linked(self):
        languages = {
            "Bugbear": "chthonian draconic elven jotun kholo orcish",
            "Fetchling": "aklo draconic dziriak necril sakvroth",
            "Strix": "diabolic draconic jotun gnomish",
            "Faun": "elven gnomish goblin halfling jotun",
            "Gremlin": "aklo gnomish goblin jotun kholo sakvroth",
            "Nymph": "elven empyrean gnomish muan sakvroth thalassic",
            "Sprite": "draconic elven empyrean gnomish goblin jotun",
        }
        ancestries = {entry["name"]: entry["data"] for entry in records("ancestries")}
        self.assertEqual(ancestries.keys(), languages.keys())
        for name, data in ancestries.items():
            with self.subTest(ancestry=name):
                abilities = {e["name"]: e["text"] for e in data["abilities"]}
                self.assertEqual(len(abilities), len(data["abilities"]))
                self.assertNotIn("free", data["attributeBoosts"])
                self.assertIn("/rule/attribute-boosts-flaws-", abilities["Free Attribute Boost"])
                choices = abilities["Additional Languages"]
                self.assertIn("Intelligence modifier", choices)
                self.assertCountEqual(re.findall(r"\(/language/([^)]+)\)", choices), languages[name].split())
        wings = next(e["text"] for e in ancestries["Strix"]["abilities"] if e["name"] == "Wings")
        for action in ("leap", "high-jump", "long-jump", "stride"):
            self.assertEqual(wings.count(f"(/action/{action}-player-core)"), 1)
        self.assertIn("(/rule/athletics-skill-player-core)", wings)

    def test_actions_have_grants_and_visible_costs(self):
        grants = "\n".join(
            entry["descr"] for collection in ("backgrounds", "heritages", "rules")
            for entry in records(collection)
        )
        for action in records("actions"):
            with self.subTest(action=action["name"]):
                self.assertIn(f"]({route(action)})", grants)
                self.assertIn("**Cost**", action["descr"])
        for spell in records("spells"):
            data = spell["data"]
            if " or " in data["cast"]:
                self.assertEqual(len(data["castActions"]), len(data["cast"].split(" or ")))

    def test_creature_sections_and_defense_exceptions(self):
        creatures = {entry["name"]: entry["data"] for entry in records("creatures")}
        for name, data in creatures.items():
            with self.subTest(creature=name):
                for group in data["abilities"].values():
                    for ability in group:
                        self.assertNotRegex(ability["text"], r"\*\*(Languages|Skills|Perception|Cha|AC)\*\*")
                for key in ("resistances", "weaknesses"):
                    names = [s.replace("_", "-").removesuffix("-damage") for s in data[key]]
                    self.assertEqual(len(names), len(set(names)))
                resist = data["resistances"]
                if "physical" in resist:
                    self.assertIn("except", str(resist["physical"]))
                    self.assertFalse({"bludgeoning", "piercing", "slashing"} & resist.keys())
        self.assertIn("25", creatures["Jabberwock"]["hp"]["details"])
        self.assertIn("vorpal", creatures["Jabberwock"]["hp"]["details"])
        self.assertIn("22 during blood rage", creatures["Sangoi"]["ac"]["details"])

    def test_equipment_and_vehicle_mechanics(self):
        for item in records("items"):
            with self.subTest(item=item["name"]):
                self.assertNotRegex(item["descr"], r"\*\*(Bulk|Price|Usage)\*\*")
                if "consumable" in item["data"]["traits"]:
                    self.assertEqual(item["data"]["category"], "consumable")
        vehicles = {e["name"]: e["data"]["abilities"] for e in records("vehicles")}
        self.assertEqual([a["name"] for a in vehicles["Sea Fort"]],
                         ["Extend Blockade", "Hunker Down", "Raise Ramparts"])
        self.assertEqual([a["name"] for a in vehicles["Shadow Chaser"]], ["Air Bubble", "Submerge"])


if __name__ == "__main__":
    unittest.main()
