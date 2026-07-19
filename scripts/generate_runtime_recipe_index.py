#!/usr/bin/env python3
"""Generate a Blueprint-friendly child-to-recipes runtime index.

The canonical BreedingRecipes.csv remains the auditable source.  This index
stores one DataTable row per child so Blueprint can do an O(1) row lookup
instead of scanning all 41k recipes whenever the player selects a target.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path


FIELD_SEPARATOR = "|"
RECIPE_SEPARATOR = ";"
ENCODED_FIELDS = (
    "ParentAId",
    "ParentAGender",
    "ParentBId",
    "ParentBGender",
    "IsSpecial",
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recipes", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    buckets: dict[str, list[str]] = defaultdict(list)
    with args.recipes.open("r", encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))

    for line_number, row in enumerate(rows, start=2):
        child_id = row.get("ChildId", "").strip()
        if not child_id:
            raise ValueError(f"BreedingRecipes.csv:{line_number}: ChildId is empty")
        values = [row.get(field, "").strip() for field in ENCODED_FIELDS]
        if any(not value for value in values):
            raise ValueError(
                f"BreedingRecipes.csv:{line_number}: an encoded field is empty"
            )
        if any(
            FIELD_SEPARATOR in value or RECIPE_SEPARATOR in value
            for value in (child_id, *values)
        ):
            raise ValueError(
                f"BreedingRecipes.csv:{line_number}: value contains a reserved separator"
            )
        buckets[child_id].append(FIELD_SEPARATOR.join(values))

    duplicate_tokens: list[dict[str, str]] = []
    for child_id, recipes in buckets.items():
        seen: set[str] = set()
        for recipe in recipes:
            if recipe in seen:
                duplicate_tokens.append({"child_id": child_id, "recipe": recipe})
            seen.add(recipe)
    if duplicate_tokens:
        raise ValueError(f"runtime index contains {len(duplicate_tokens)} duplicate recipes")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(
            target,
            fieldnames=("Name", "EncodedRecipes", "RecipeCount"),
            lineterminator="\n",
        )
        writer.writeheader()
        for child_id in sorted(buckets):
            recipes = buckets[child_id]
            writer.writerow(
                {
                    "Name": child_id,
                    "EncodedRecipes": RECIPE_SEPARATOR.join(recipes),
                    "RecipeCount": len(recipes),
                }
            )

    encoded_lengths = [
        len(RECIPE_SEPARATOR.join(recipes)) for recipes in buckets.values()
    ]
    report = {
        "valid": True,
        "source_recipe_rows": len(rows),
        "child_buckets": len(buckets),
        "encoded_recipe_rows": sum(len(recipes) for recipes in buckets.values()),
        "field_separator": FIELD_SEPARATOR,
        "recipe_separator": RECIPE_SEPARATOR,
        "maximum_recipes_in_one_bucket": max(map(len, buckets.values()), default=0),
        "maximum_encoded_characters_in_one_bucket": max(encoded_lengths, default=0),
        "duplicate_encoded_recipes": 0,
    }
    if report["encoded_recipe_rows"] != report["source_recipe_rows"]:
        raise ValueError("runtime index row total does not match canonical recipe total")
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
