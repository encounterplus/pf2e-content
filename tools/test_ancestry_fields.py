"""Exercise both the old ability representation and native ancestry fields."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build import load_collections


class AncestryFields(unittest.TestCase):
    def test_published_ancestries_only_list_actual_special_abilities(self):
        for entry in load_collections("0.9.4")["ancestries.json"]:
            for ability in entry["data"].get("abilities", []):
                self.assertNotIn(ability["name"], {
                    "Additional Languages", "Free Attribute Boost", "Free Attribute Boosts"
                }, entry["name"])

    def test_native_choices_preserve_exceptions_and_features(self):
        from publication import organize_ancestry
        for label, choice in (("Free Attribute Boost", "one"), ("Free Attribute Boosts", "two")):
            languages = "Choose from [Gnome](/language/gnome) or any accessible language."
            wings = {"name": "Wings", "text": "Jump farther."}
            data = {"attributeBoosts": ["dexterity"], "abilities": [
                {"name": label, "text": "Choose."}, wings,
                {"name": "Additional Languages", "text": languages}
            ]}
            entry = {"kind": "Ancestry", "data": data}
            organize_ancestry(entry)
            self.assertEqual(data["freeBoosts"], choice)
            self.assertEqual(data["additionalLanguages"], languages)
            self.assertEqual(data["abilities"], [wings])
            self.assertEqual(data["attributeBoosts"], ["dexterity"])
            organize_ancestry(entry)
            self.assertEqual(data["additionalLanguages"], languages)


if __name__ == "__main__":
    unittest.main()
