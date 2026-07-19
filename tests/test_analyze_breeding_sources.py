from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from analyze_breeding_sources import (  # noqa: E402
    canonical_released_pal,
    normalize_special,
    special_key,
)
from generate_candidate_recipes import normal_child  # noqa: E402


class SourceAnalysisTests(unittest.TestCase):
    def test_canonical_row_accepts_case_only_tribe_difference(self) -> None:
        row = {
            "IsPal": True,
            "ZukanIndex": 5,
            "Tribe": "EPalTribeID::Blueplatypus",
        }
        self.assertTrue(canonical_released_pal("BluePlatypus", row))

    def test_nonindexed_internal_row_is_not_released(self) -> None:
        row = {
            "IsPal": True,
            "ZukanIndex": -1,
            "Tribe": "EPalTribeID::InternalPal",
        }
        self.assertFalse(canonical_released_pal("InternalPal", row))

    def test_special_parent_tribe_maps_to_character_id(self) -> None:
        row = {
            "ParentTribeA": "EPalTribeID::Blueplatypus",
            "ParentGenderA": "EPalGenderType::None",
            "ParentTribeB": "EPalTribeID::Penguin",
            "ParentGenderB": "EPalGenderType::None",
            "ChildCharacterID": "BluePlatypus_Fire",
        }
        recipe = normalize_special(
            "1",
            row,
            {"blueplatypus": "BluePlatypus", "penguin": "Penguin"},
            {"blueplatypus_fire": "BluePlatypus_Fire"},
        )
        self.assertEqual(recipe["parent_a_id"], "BluePlatypus")
        self.assertEqual(recipe["child_id"], "BluePlatypus_Fire")

    def test_gender_directions_remain_distinct(self) -> None:
        male_cat = {
            "parent_a_id": "CatMage",
            "parent_a_gender": "Male",
            "parent_b_id": "FoxMage",
            "parent_b_gender": "Female",
            "child_id": "FoxMage_Dark",
        }
        female_cat = {
            "parent_a_id": "CatMage",
            "parent_a_gender": "Female",
            "parent_b_id": "FoxMage",
            "parent_b_gender": "Male",
            "child_id": "CatMage_Fire",
        }
        self.assertNotEqual(special_key(male_cat), special_key(female_cat))

    def test_normal_child_chooses_higher_rank_for_equal_non_b_distance(self) -> None:
        parent_a = {
            "pal_id": "ParentA",
            "combi_rank": 100,
            "zukan_suffix": "",
            "ignore_combi": False,
        }
        parent_b = {
            "pal_id": "ParentB",
            "combi_rank": 110,
            "zukan_suffix": "",
            "ignore_combi": False,
        }
        candidates = [
            {
                "pal_id": "Lower",
                "combi_rank": 100,
                "combi_duplicate_priority": 1,
                "zukan_suffix": "",
            },
            {
                "pal_id": "Higher",
                "combi_rank": 110,
                "combi_duplicate_priority": 99999,
                "zukan_suffix": "",
            },
        ]
        winner, target, nearest, rule = normal_child(parent_a, parent_b, candidates)
        self.assertEqual(target, 105)
        self.assertEqual(len(nearest), 2)
        self.assertEqual(winner["pal_id"], "Higher")
        self.assertIn("choose_higher_rank", rule)

    def test_both_ignored_parents_keep_exact_target_non_b_child(self) -> None:
        """Regression test from build 24181527 game result.

        ElecPanda + MimicDog produced SakuraSaurus, disproving the article's
        proposed exact-target exclusion for two IgnoreCombi parents.
        """
        parent_a = {
            "pal_id": "ElecPanda",
            "combi_rank": 1020,
            "zukan_suffix": "",
            "ignore_combi": True,
        }
        parent_b = {
            "pal_id": "MimicDog",
            "combi_rank": 1740,
            "zukan_suffix": "",
            "ignore_combi": True,
        }
        candidates = [
            {
                "pal_id": "SakuraSaurus",
                "combi_rank": 1380,
                "combi_duplicate_priority": 138000,
                "zukan_suffix": "",
            },
            {
                "pal_id": "BlueberryFairy",
                "combi_rank": 1390,
                "combi_duplicate_priority": 139000,
                "zukan_suffix": "",
            },
        ]
        winner, target, nearest, rule = normal_child(parent_a, parent_b, candidates)
        self.assertEqual(target, 1380)
        self.assertEqual([pal["pal_id"] for pal in nearest], ["SakuraSaurus"])
        self.assertEqual(winner["pal_id"], "SakuraSaurus")
        self.assertIn("verified_exact_target_allowed", rule)


if __name__ == "__main__":
    unittest.main()
