#!/usr/bin/env python3
"""Generate deterministic Lua runtime data from a frozen release snapshot."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


PAL_FIELDS = ("Name", "PalId", "InternalKey", "EnglishFallbackName")
RECIPE_FIELDS = (
    "Name",
    "ChildId",
    "ParentAId",
    "ParentAGender",
    "ParentBId",
    "ParentBGender",
    "IsSpecial",
)
VALID_GENDERS = {"None", "Male", "Female"}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def lua_quote(value: str) -> str:
    escaped = (
        value.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
        .replace("\t", "\\t")
    )
    return f'"{escaped}"'


def read_csv(path: Path, required_fields: tuple[str, ...]) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if tuple(reader.fieldnames or ()) != required_fields:
            raise ValueError(
                f"{path.name}: expected columns {required_fields}, got {reader.fieldnames}"
            )
        return [
            {key: (value or "").strip() for key, value in row.items()}
            for row in reader
        ]


def load_pals(path: Path) -> dict[str, tuple[str, str]]:
    pals: dict[str, tuple[str, str]] = {}
    for line_number, row in enumerate(read_csv(path, PAL_FIELDS), start=2):
        pal_id = row["PalId"]
        internal_key = row["InternalKey"]
        fallback_name = row["EnglishFallbackName"]
        if not pal_id or not internal_key or not fallback_name:
            raise ValueError(f"{path.name}:{line_number}: a required value is empty")
        if pal_id in pals:
            raise ValueError(f"{path.name}:{line_number}: duplicate PalId {pal_id}")
        pals[pal_id] = (internal_key, fallback_name)
    if not pals:
        raise ValueError(f"{path.name}: no Pal rows found")
    return pals


Recipe = tuple[str, str, str, str, bool]


def load_recipes(
    path: Path, pals: dict[str, tuple[str, str]]
) -> dict[str, list[Recipe]]:
    buckets: dict[str, list[Recipe]] = defaultdict(list)
    seen: set[tuple[str, Recipe]] = set()
    for line_number, row in enumerate(read_csv(path, RECIPE_FIELDS), start=2):
        child_id = row["ChildId"]
        parent_a = row["ParentAId"]
        parent_b = row["ParentBId"]
        gender_a = row["ParentAGender"]
        gender_b = row["ParentBGender"]
        special_text = row["IsSpecial"].lower()
        for field, value in (
            ("ChildId", child_id),
            ("ParentAId", parent_a),
            ("ParentBId", parent_b),
            ("ParentAGender", gender_a),
            ("ParentBGender", gender_b),
        ):
            if not value:
                raise ValueError(f"{path.name}:{line_number}: {field} is empty")
        for pal_id in (child_id, parent_a, parent_b):
            if pal_id not in pals:
                raise ValueError(
                    f"{path.name}:{line_number}: unknown PalId reference {pal_id}"
                )
        if gender_a not in VALID_GENDERS or gender_b not in VALID_GENDERS:
            raise ValueError(f"{path.name}:{line_number}: invalid gender value")
        if special_text not in {"true", "false"}:
            raise ValueError(f"{path.name}:{line_number}: IsSpecial must be true or false")
        recipe: Recipe = (
            parent_a,
            gender_a,
            parent_b,
            gender_b,
            special_text == "true",
        )
        key = (child_id, recipe)
        if key in seen:
            raise ValueError(f"{path.name}:{line_number}: duplicate recipe {key}")
        seen.add(key)
        buckets[child_id].append(recipe)
    if not buckets:
        raise ValueError(f"{path.name}: no recipe rows found")
    return {
        child_id: sorted(recipes)
        for child_id, recipes in sorted(buckets.items())
    }


def parse_case_parent(value: str) -> tuple[str, str]:
    if ":" not in value:
        return value, "None"
    pal_id, gender = value.rsplit(":", 1)
    if gender not in VALID_GENDERS:
        raise ValueError(f"runtime validation case has invalid gender: {value}")
    return pal_id, gender


def validate_runtime_cases(
    path: Path, recipes_by_child: dict[str, list[Recipe]]
) -> list[str]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    validated: list[str] = []
    for case in payload.get("tests", []):
        case_id = str(case.get("case_id", "")).strip()
        child_id = str(
            case.get("corrected_predicted_child_id")
            or case.get("predicted_child_id")
            or ""
        ).strip()
        parents = case.get("parents") or case.get("intended_parents") or []
        if not case_id or not child_id or len(parents) != 2:
            raise ValueError(f"{path.name}: incomplete runtime validation case {case_id}")
        parent_a, gender_a = parse_case_parent(str(parents[0]))
        parent_b, gender_b = parse_case_parent(str(parents[1]))
        candidates = recipes_by_child.get(child_id, [])
        direct = (parent_a, gender_a, parent_b, gender_b)
        reverse = (parent_b, gender_b, parent_a, gender_a)
        found = any(recipe[:4] in {direct, reverse} for recipe in candidates)
        if not found:
            raise ValueError(
                f"{path.name}: case {case_id} was not found in child bucket {child_id}"
            )
        validated.append(case_id)
    if not validated:
        raise ValueError(f"{path.name}: no runtime validation cases found")
    return validated


def render_lua(
    pals: dict[str, tuple[str, str]],
    recipes_by_child: dict[str, list[Recipe]],
    game_version: str,
    steam_build_id: str,
) -> str:
    lines = [
        "-- Generated from the frozen release data. Do not edit manually.",
        "return {",
        "  schema_version = 1,",
        f"  game_version = {lua_quote(game_version)},",
        f"  steam_build_id = {lua_quote(steam_build_id)},",
        "  pals = {",
    ]
    for pal_id, (internal_key, fallback_name) in sorted(pals.items()):
        lines.append(
            "    ["
            + lua_quote(pal_id)
            + "] = {"
            + lua_quote(internal_key)
            + ", "
            + lua_quote(fallback_name)
            + "},"
        )
    lines.extend(("  },", "  recipes_by_child = {"))
    for child_id, recipes in recipes_by_child.items():
        lines.append(f"    [{lua_quote(child_id)}] = {{")
        for parent_a, gender_a, parent_b, gender_b, is_special in recipes:
            lines.append(
                "      {"
                + ", ".join(
                    (
                        lua_quote(parent_a),
                        lua_quote(gender_a),
                        lua_quote(parent_b),
                        lua_quote(gender_b),
                        "true" if is_special else "false",
                    )
                )
                + "},"
            )
        lines.append("    },")
    lines.extend(("  },", "}", ""))
    return "\n".join(lines)


def generate(
    input_dir: Path,
    output_dir: Path,
    game_version: str,
    steam_build_id: str,
    runtime_validation_path: Path | None = None,
) -> dict[str, Any]:
    pals_path = input_dir / "Pals.csv"
    recipes_path = input_dir / "BreedingRecipes.csv"
    validation_path = runtime_validation_path or input_dir / "runtime-validation.json"
    pals = load_pals(pals_path)
    recipes_by_child = load_recipes(recipes_path, pals)
    validated_cases = validate_runtime_cases(validation_path, recipes_by_child)

    output_dir.mkdir(parents=True, exist_ok=True)
    lua_path = output_dir / "breeding_data.lua"
    lua_path.write_text(
        render_lua(pals, recipes_by_child, game_version, steam_build_id),
        encoding="utf-8",
        newline="\n",
    )
    recipe_count = sum(len(recipes) for recipes in recipes_by_child.values())
    special_count = sum(
        1 for recipes in recipes_by_child.values() for recipe in recipes if recipe[4]
    )
    manifest = {
        "schema_version": 1,
        "game_version": game_version,
        "steam_build_id": steam_build_id,
        "counts": {
            "pals": len(pals),
            "child_buckets": len(recipes_by_child),
            "recipes": recipe_count,
            "special_recipes": special_count,
            "validated_runtime_cases": len(validated_cases),
        },
        "validated_case_ids": validated_cases,
        "source_sha256": {
            "Pals.csv": sha256_file(pals_path),
            "BreedingRecipes.csv": sha256_file(recipes_path),
            "runtime-validation.json": sha256_file(validation_path),
        },
        "output": "breeding_data.lua",
        "output_sha256": sha256_file(lua_path),
    }
    manifest_path = output_dir / "breeding_data.manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return manifest


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input-dir", type=Path, default=root / "data" / "release" / "24181527"
    )
    parser.add_argument(
        "--output-dir", type=Path, default=root / "generated" / "lua"
    )
    parser.add_argument("--game-version", default="v1.0.1")
    parser.add_argument("--steam-build-id", default="24181527")
    parser.add_argument("--runtime-validation", type=Path)
    args = parser.parse_args()
    manifest = generate(
        args.input_dir,
        args.output_dir,
        args.game_version,
        args.steam_build_id,
        args.runtime_validation,
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
