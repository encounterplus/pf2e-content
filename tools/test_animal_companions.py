"""Verify the companion statblocks and action links as shipped."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build import load_collections


class AnimalCompanions(unittest.TestCase):
    def test_compendium_levels_are_the_printed_option_levels(self):
        companions = load_collections("0.9.4")["animal-companions.json"]
        for entry in companions:
            with self.subTest(slug=entry["slug"]):
                level = entry["data"].get("level")
                expected = {"Giant Dragonfly": 14, "Cu Sith": 10, "Unicorn": 10}
                self.assertIs(type(level), int)
                self.assertEqual(level, expected.get(entry["name"], 1))

    def test_native_section_and_maneuvers(self):
        packs = load_collections("0.9.4")
        actions = {a["slug"]: a for a in packs["actions.json"]}
        self.assertFalse(any("animal-companion" in r["tags"] for r in packs["rules.json"]))
        companions = packs["animal-companions.json"]
        self.assertGreaterEqual(len(companions), 18)
        for r in companions:
            with self.subTest(slug=r["slug"]):
                self.assertEqual(r["kind"], "AnimalCompanion")
                data = r["data"]
                self.assertNotRegex(r["descr"], r"\*\*(Melee|Support Benefit|Advanced Maneuver)\*\*")
                self.assertIn("minion", data["traits"])
                self.assertEqual(set(data["attributes"]), set("str dex con int wis cha".split()))
                self.assertTrue(all(type(n) is int for n in data["attributes"].values()))
                self.assertNotIn("senses", data)
                for field in ("hp", "skills", "senseEntries", "supportBenefit", "attacks"):
                    self.assertTrue(data[field], field)
                for sense in data["senseEntries"]:
                    self.assertNotRegex(sense["name"], r"[\[\](),]")
                    self.assertNotIn("](", sense.get("details", ""))
                self.assertGreater(data["movement"]["walk"], 0)
                for attack in data["attacks"]:
                    self.assertEqual((attack["type"], attack["actions"]), ("melee", "one"))
                    self.assertRegex(attack["damageParts"][0]["name"], r"^1d\d+$")
                maneuver = data["advancedManeuver"]
                action = actions[maneuver["reference"].removeprefix("/action/")]
                self.assertEqual(action["name"], maneuver["name"])
                self.assertEqual(action["attributes"]["sourceId"], r["attributes"]["sourceId"])
                self.assertEqual(action["data"]["actions"], maneuver["actions"])
                self.assertIn(f"/animal-companion/{r['slug']})", action["descr"])

        mounts = [r for r in companions if r["data"].get("mount") is True]
        self.assertCountEqual([r["name"] for r in mounts],
                              ["Goblin Dog", "Riding Dragonet", "Unicorn", "Yzobu", "Yzobu"])
        self.assertTrue(any(r["slug"] == "riding-animal-companions-rules-3417"
                            for r in packs["rules.json"]))
        for r in mounts:
            self.assertNotIn("mount", r["data"].get("special", "").lower())
            if r["name"] in {"Riding Dragonet", "Yzobu"}:
                self.assertNotIn("special", r["data"])
        by_name = {r["name"]: r["data"] for r in companions}
        self.assertIn("remain Medium", by_name["Goblin Dog"]["special"])
        self.assertIn("speaks and understands", by_name["Unicorn"]["special"])
        self.assertIn("2d4 poison damage", by_name["Pufferfish"]["special"])
        self.assertIn("Demoralize", by_name["Cu Sith"]["special"])
        dragonfly = by_name["Giant Dragonfly"]
        self.assertEqual(dragonfly["hp"], 4)
        self.assertEqual(dragonfly["movement"], {"walk": 20, "fly": 60})
        self.assertEqual(dragonfly["skills"], ["stealth"])
        self.assertEqual(dragonfly.get("senseEntries"), [
            {"name": "darkvision", "reference": "/action/darkvision-monster-core"}
        ])
        self.assertEqual(by_name["Goblin Dog"]["senseEntries"], [{"name": "Normal"}])
        for name in ("Hermit Krait", "Cu Sith"):
            vision, scent = by_name[name]["senseEntries"]
            self.assertEqual(vision["name"], "low-light vision")
            self.assertEqual((scent["name"], scent["acuity"], scent["range"]),
                             ("scent", "imprecise", 30))
        self.assertEqual(by_name["Hermit Krait"]["senseEntries"][1]["reference"],
                         "/rule/scent-rules-2412")
        precise, = by_name["Tikar Urchinpad"]["senseEntries"]
        self.assertEqual((precise["acuity"], precise["range"]), ("precise", 10))
        magic = by_name["Silt Frog"]["senseEntries"][1]
        self.assertEqual((magic["name"], magic["acuity"], magic["range"]),
                         ("magic sense", "imprecise", 30))
        self.assertIn("magical auras within 30 feet", magic["details"])
        self.assertEqual(dragonfly["attributes"],
                         dict(str=3, dex=3, con=1, int=-4, wis=1, cha=0))
        self.assertEqual(dragonfly["attacks"][0]["name"], "mandible")
        self.assertEqual(dragonfly["attacks"][0]["effects"],
                         [{"name": "Grab", "reference": "/action/grab-monster-core"}])
        self.assertEqual(dragonfly["advancedManeuver"]["name"], "Dragonfly Swoop")
        self.assertEqual(dragonfly["advancedManeuver"]["actions"], "two")
        self.assertEqual(by_name["Durian Crab"]["sizes"], ["small", "medium"])
        self.assertEqual(by_name["Unicorn"]["sizes"], [])
        self.assertEqual(len(by_name["Cephalopod"]["attacks"]), 2)
        self.assertIn("reach-10", by_name["Silt Frog"]["attacks"][1]["traits"])
        self.assertEqual(len({r["data"]["advancedManeuver"]["reference"]
                              for r in companions if r["name"] == "Yzobu"}), 2)


if __name__ == "__main__":
    unittest.main()
