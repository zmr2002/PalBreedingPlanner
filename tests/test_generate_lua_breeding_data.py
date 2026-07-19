from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from generate_lua_breeding_data import generate, lua_quote  # noqa: E402


class LuaDataGeneratorTests(unittest.TestCase):
    def test_lua_quote_escapes_control_characters(self) -> None:
        self.assertEqual(lua_quote('A\\B"C\n'), '"A\\\\B\\"C\\n"')

    def test_frozen_release_generation_is_deterministic(self) -> None:
        input_dir = ROOT / "data" / "release" / "24181527"
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            first_manifest = generate(
                input_dir, Path(first), "v1.0.1", "24181527"
            )
            second_manifest = generate(
                input_dir, Path(second), "v1.0.1", "24181527"
            )
            self.assertEqual(first_manifest, second_manifest)
            self.assertEqual(first_manifest["counts"]["pals"], 288)
            self.assertEqual(first_manifest["counts"]["recipes"], 41617)
            self.assertEqual(first_manifest["counts"]["special_recipes"], 184)
            self.assertEqual(first_manifest["counts"]["child_buckets"], 286)
            self.assertEqual(first_manifest["counts"]["validated_runtime_cases"], 8)
            self.assertEqual(
                (Path(first) / "breeding_data.lua").read_bytes(),
                (Path(second) / "breeding_data.lua").read_bytes(),
            )

    def test_duplicate_recipe_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            input_dir = Path(directory) / "input"
            input_dir.mkdir()
            with (input_dir / "Pals.csv").open(
                "w", encoding="utf-8", newline=""
            ) as target:
                writer = csv.writer(target, lineterminator="\n")
                writer.writerow(("Name", "PalId", "InternalKey", "EnglishFallbackName"))
                writer.writerow(("Pal_1", "A", "A", "A"))
                writer.writerow(("Pal_2", "B", "B", "B"))
            with (input_dir / "BreedingRecipes.csv").open(
                "w", encoding="utf-8", newline=""
            ) as target:
                writer = csv.writer(target, lineterminator="\n")
                writer.writerow(
                    (
                        "Name",
                        "ChildId",
                        "ParentAId",
                        "ParentAGender",
                        "ParentBId",
                        "ParentBGender",
                        "IsSpecial",
                    )
                )
                row = ("Recipe_1", "A", "A", "None", "B", "None", "false")
                writer.writerow(row)
                writer.writerow(("Recipe_2", *row[1:]))
            (input_dir / "runtime-validation.json").write_text(
                json.dumps(
                    {
                        "tests": [
                            {
                                "case_id": "sample",
                                "parents": ["A", "B"],
                                "predicted_child_id": "A",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "duplicate recipe"):
                generate(input_dir, Path(directory) / "output", "test", "1")


if __name__ == "__main__":
    unittest.main()
