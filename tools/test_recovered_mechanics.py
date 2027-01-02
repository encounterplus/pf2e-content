"""Check playable mechanics and their links across the restored collections."""

import json
import re
import unittest
from pathlib import Path


PACKS = Path(__file__).resolve().parents[1] / "compendium" / "packs"
GUNS = "guns-and-gears-remastered"


def records(pack, collection):
    path = PACKS / pack / f"{collection}.json"
    return {entry["name"]: entry for entry in json.loads(path.read_text(encoding="utf-8"))}


class RecoveredMechanics(unittest.TestCase):
    def test_avatar_remaster_forms(self):
        spell = records("player-core", "spells")["Avatar"]
        text = spell["descr"]
        self.assertNotIn("https:", text)
        self.assertNotIn("/deity/", text)
        books = re.split(r"(?m)^## (.+)$", text)[1:]
        counts = {"Player Core": 20, "Tian Xia World Guide": 18, "Divine Mysteries": 40,
                  "Draconic Codex": 7, "Feybound": 9}
        self.assertEqual(books[::2], list(counts))
        for title, forms in zip(books[::2], books[1::2]):
            numbers = re.findall(r"(?m)^\*\*(\d+)\. ", forms)
            self.assertEqual(list(map(int, numbers)), list(range(1, counts[title]+1)))
            self.assertGreaterEqual(forms.count("Damage"), counts[title])

    def test_level_specific_lava_damage(self):
        items = records("gm-core", "items")
        for level, dc in [(7, 25), (9, 27), (11, 30), (13, 32), (17, 39), (19, 43)]:
            consumable = items[f"Frozen Lava (Level {level})"]
            permanent = items[f"Eternal Eruption (Level {level})"]
            activation = permanent["data"]["activations"][0]["text"]
            self.assertIn("2d4 hours", activation)
            for text in [consumable["descr"], activation]:
                self.assertIn(f"{level}d6 fire on a basic Reflex DC {dc}", text)

    def test_activation_and_frequency(self):
        shield = records("battlecry", "items")["Spiked War Vambrace"]
        activations = shield["data"]["activations"]
        self.assertEqual([a["actions"] for a in activations], ["two", "one", "reaction"])
        self.assertIn("Shield Block", activations[2]["description"])
        feats = records("shining-kingdoms", "feats")
        for name in ["Ghostly Condemnation", "Klingegeist"]:
            self.assertEqual(feats[name]["data"]["frequency"], "once per day")
        self.assertEqual(feats["Soul Oubliette"]["data"]["actions"], "reaction")
        self.assertIn("50 gp", records("impossible-magic", "rituals")["Binding Wager"]["data"]["cost"])

    def test_granted_action_links(self):
        for pack, feat, slug in [
            ("rival-academies", "Ouroboric Pact", "entreat-pact"),
            ("rival-academies", "Pact of the Fey Paths", "fey-jump"),
            ("shining-kingdoms", "Headless Haunt", "remove-head"),
            ("shining-kingdoms", "Sworn Bodyguard Dedication", "designate-ally"),
        ]:
            self.assertIn(f"](/action/{slug}-{pack})", records(pack, "feats")[feat]["descr"])

    def test_action_cost_in_reference_text(self):
        jump = records("rival-academies", "actions")["Fey Jump"]
        self.assertEqual(jump["data"]["actions"], "one")
        self.assertTrue(jump["descr"].startswith("**Cost** Single Action"))
        self.assertIn("**Frequency** once per hour", jump["descr"])

    def test_combination_modes(self):
        items = records(GUNS, "items")
        self.assertEqual(items["Dragon Mouth Pistol"]["data"]["range"], 20)
        self.assertEqual(items["Magazine with 8 Pellets"]["data"]["price"], "8 sp")
        self.assertIn("10 rounds", items["Rounds (Axe Musket)"]["descr"])
        self.assertIn("1d8 slashing", items["Axe Musket"]["descr"])
        for name, item in items.items():
            if "combination" not in item["data"]["traits"]:
                continue
            with self.subTest(name=name):
                text = item["descr"]
                self.assertIn("**Melee**", text)
                self.assertIn("**Ranged**", text)
                self.assertIn("(/trait/critical-fusion)", text)
                self.assertIn("(/rule/combination-weapons-rules-1654)", text)

    def test_effect_sources(self):
        items = records(GUNS, "items")
        effects = records(GUNS, "conditions")
        for tier in ("Lesser", "Moderate", "Greater", "Major", "True"):
            name = f"Ablative Armor Plating ({tier})"
            effect = effects[f"Effect: {name}"]
            self.assertIn(f"(/condition/{effect['slug']})", items[name]["descr"])
            self.assertIn(f"(/item/{items[name]['slug']})", effect["descr"])
        feats = records(GUNS, "feats")
        self.assertEqual(feats["Spark Fist"]["data"]["actions"], "one")
        self.assertIn(f"(/feat/{feats['Spark Fist']['slug']})", effects["Effect: Spark Fist"]["descr"])
        expert = feats["Explosive Expert"]["data"]
        self.assertIn("Explosive Savant", expert["prerequisites"])
        self.assertIn("immune to splash damage", expert["benefits"])

    def test_companion_rules(self):
        rules = records("high-seas", "rules")
        for name in ("Golden Ermine", "Royal Gull", "Wildtwig"):
            self.assertIn("**Required Number of Abilities**", rules[name]["descr"])
            self.assertIn("**Granted Abilities**", rules[name]["descr"])
        self.assertIn("**Actions** 1", rules["Twinkle Tail"]["descr"])
        self.assertIn("**Actions** 2", rules["Fascinating Flutter"]["descr"])
        eidolons = records("impossible-magic", "rules")
        for name in ("Aberrant", "Demon", "Fey", "Psychopomp"):
            text = eidolons[name]["descr"]
            self.assertRegex(text, r"Con [+-]\d, Int [+-]\d, Wis [+-]\d, Cha [+-]\d")
            for stage in ("Initial", "Symbiosis", "Transcendence"):
                self.assertIn(f"**{stage}**", text)


if __name__ == "__main__":
    unittest.main()
