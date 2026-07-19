from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class LuaRuntimeContractTests(unittest.TestCase):
    def test_generated_lua_matches_manifest_counts(self) -> None:
        generated = (ROOT / "generated" / "lua" / "breeding_data.lua").read_text(
            encoding="utf-8"
        )
        manifest = json.loads(
            (ROOT / "generated" / "lua" / "breeding_data.manifest.json").read_text(
                encoding="utf-8"
            )
        )
        recipe_lines = sum(1 for line in generated.splitlines() if line.startswith("      {"))
        pal_lines = sum(1 for line in generated.splitlines() if line.startswith("    [\"") and "] = {" in line)
        self.assertEqual(recipe_lines, manifest["counts"]["recipes"])
        self.assertEqual(
            pal_lines,
            manifest["counts"]["pals"] + manifest["counts"]["child_buckets"],
        )

    def test_runtime_uses_fixed_bridge_names(self) -> None:
        main = (ROOT / "src" / "lua" / "main.lua").read_text(encoding="utf-8")
        for required in (
            "BreedingPlanner_QueryTarget",
            "BreedingPlanner_ClearRecipeRows",
            "BreedingPlanner_AddRecipeRow",
            "BreedingPlanner_FinishRecipeRows",
            "ToggleBreedingPlanner",
            "Key.F8",
            "/Game/Mods/BreedingPlanner/ModActor.ModActor_C",
            "/Game/Mods/BreedingPlanner/WBP_BreedingPlanner.WBP_BreedingPlanner_C",
        ):
            self.assertIn(required, main)
        self.assertNotIn("EncodedRecipes", main)
        self.assertNotIn("AddRecipeFromEncodedString", main)

    def test_query_module_has_no_unreal_dependency(self) -> None:
        query = (ROOT / "src" / "lua" / "breeding_query.lua").read_text(
            encoding="utf-8"
        )
        for unreal_api in (
            "FindAllOf",
            "FindFirstOf",
            "RegisterCustomEvent",
            "RegisterKeyBind",
            "ExecuteInGameThread",
        ):
            self.assertNotIn(unreal_api, query)


if __name__ == "__main__":
    unittest.main()
