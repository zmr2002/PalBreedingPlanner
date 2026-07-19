#!/usr/bin/env python3
"""Validate V1 Pal breeding CSVs before importing them into Unreal."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path


PAL_COLUMNS = ("Name", "PalId", "InternalKey", "EnglishFallbackName")
RECIPE_COLUMNS = (
    "Name",
    "ChildId",
    "ParentAId",
    "ParentAGender",
    "ParentBId",
    "ParentBGender",
    "IsSpecial",
)
VALID_GENDERS = {"None", "Male", "Female"}


def read_csv(path: Path, required_columns: tuple[str, ...]) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        actual = tuple(reader.fieldnames or ())
        missing = [column for column in required_columns if column not in actual]
        if missing:
            raise ValueError(f"{path.name}: missing columns: {', '.join(missing)}")
        return [dict(row) for row in reader]


def require_nonempty(rows: list[dict[str, str]], columns: tuple[str, ...], label: str, errors: list[str]) -> None:
    for line_number, row in enumerate(rows, start=2):
        for column in columns:
            if not (row.get(column) or "").strip():
                errors.append(f"{label}.csv:{line_number}: {column} is empty")


def duplicate_values(rows: list[dict[str, str]], column: str) -> set[str]:
    values = [row[column].strip() for row in rows if row.get(column, "").strip()]
    return {value for value, count in Counter(values).items() if count > 1}


def is_boolean(value: str) -> bool:
    return value.strip().lower() in {"true", "false"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pals", type=Path, required=True)
    parser.add_argument("--recipes", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    errors: list[str] = []
    pals = read_csv(args.pals, PAL_COLUMNS)
    recipes = read_csv(args.recipes, RECIPE_COLUMNS)

    if not pals:
        errors.append("Pals.csv: contains no data rows")
    if not recipes:
        errors.append("BreedingRecipes.csv: contains no data rows")

    require_nonempty(pals, PAL_COLUMNS, "Pals", errors)
    require_nonempty(recipes, RECIPE_COLUMNS, "BreedingRecipes", errors)

    for column in ("Name", "PalId", "InternalKey"):
        for value in sorted(duplicate_values(pals, column)):
            errors.append(f"Pals.csv: duplicate {column}: {value}")
    for value in sorted(duplicate_values(recipes, "Name")):
        errors.append(f"BreedingRecipes.csv: duplicate Name: {value}")

    pal_ids = {row["PalId"].strip() for row in pals if row.get("PalId", "").strip()}
    recipe_keys: dict[tuple[str, tuple[str, str], tuple[str, str]], list[int]] = {}
    special_flags: dict[tuple[str, tuple[str, str], tuple[str, str]], set[str]] = {}

    for line_number, row in enumerate(recipes, start=2):
        child = row["ChildId"].strip()
        parent_a = row["ParentAId"].strip()
        parent_b = row["ParentBId"].strip()
        gender_a = row["ParentAGender"].strip()
        gender_b = row["ParentBGender"].strip()
        for field, pal_id in (("ChildId", child), ("ParentAId", parent_a), ("ParentBId", parent_b)):
            if pal_id and pal_id not in pal_ids:
                errors.append(f"BreedingRecipes.csv:{line_number}: {field} references unknown PalId: {pal_id}")
        if not is_boolean(row["IsSpecial"]):
            errors.append(f"BreedingRecipes.csv:{line_number}: IsSpecial must be true or false")
        for field, gender in (("ParentAGender", gender_a), ("ParentBGender", gender_b)):
            if gender not in VALID_GENDERS:
                errors.append(
                    f"BreedingRecipes.csv:{line_number}: {field} must be None, Male, or Female"
                )
        if row["IsSpecial"].strip().lower() == "false" and (gender_a != "None" or gender_b != "None"):
            errors.append(
                f"BreedingRecipes.csv:{line_number}: normal formula recipes cannot require gender"
            )
        parents = sorted(((parent_a, gender_a), (parent_b, gender_b)))
        key = (child, parents[0], parents[1])
        recipe_keys.setdefault(key, []).append(line_number)
        special_flags.setdefault(key, set()).add(row["IsSpecial"].strip().lower())

    for key, lines in sorted(recipe_keys.items()):
        if len(lines) > 1:
            errors.append(f"BreedingRecipes.csv: duplicate parent pair for child {key[0]} at rows {', '.join(map(str, lines))}")
    for key, flags in sorted(special_flags.items()):
        if len(flags) > 1:
            errors.append(f"BreedingRecipes.csv: special/general conflict for child {key[0]}, parents {key[1]} + {key[2]}")

    report = {
        "valid": not errors,
        "pals": len(pals),
        "recipes": len(recipes),
        "special_recipes": sum(row.get("IsSpecial", "").strip().lower() == "true" for row in recipes),
        "errors": errors,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["valid"] else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, csv.Error) as exc:
        print(f"validation failed: {exc}", file=sys.stderr)
        raise SystemExit(2)
