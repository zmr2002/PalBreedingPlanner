#!/usr/bin/env python3
"""Normalize FModel Palworld breeding exports and report unsafe assumptions.

This stage deliberately does not emit the final Unreal CSVs.  It separates
released Pals, normal-formula child candidates, and valid special combinations
so the formula can be reviewed before recipe enumeration.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any


MONSTER_FILE = "DT_PalMonsterParameter_Common.json"
COMPOSITE_FILE = "DT_PalMonsterParameter.json"
UNIQUE_FILE = "DT_PalCombiUnique.json"


def read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8-sig") as source:
        return json.load(source)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_fmodel_table(path: Path, expected_type: str) -> tuple[dict[str, Any], dict[str, Any]]:
    document = read_json(path)
    if not isinstance(document, list) or len(document) != 1 or not isinstance(document[0], dict):
        raise ValueError(f"{path.name}: expected a one-object FModel JSON array")
    table = document[0]
    if table.get("Type") != expected_type:
        raise ValueError(f"{path.name}: expected Type={expected_type}, got {table.get('Type')!r}")
    rows = table.get("Rows", {})
    if not isinstance(rows, dict):
        raise ValueError(f"{path.name}: Rows must be an object")
    return table, rows


def enum_tail(value: Any) -> str:
    text = str(value or "")
    return text.rsplit("::", 1)[-1]


def canonical_released_pal(row_name: str, row: dict[str, Any]) -> bool:
    """Select the non-NPC row representing a released, indexed Pal tribe."""
    return bool(
        row.get("IsPal") is True
        and isinstance(row.get("ZukanIndex"), int)
        and row["ZukanIndex"] > 0
        and row_name.casefold() == enum_tail(row.get("Tribe")).casefold()
    )


def normalize_pal(row_name: str, row: dict[str, Any]) -> dict[str, Any]:
    name_text_id = str(row.get("OverrideNameTextID") or "None")
    if name_text_id == "None":
        name_text_id = f"PAL_NAME_{row_name}"
    return {
        "pal_id": row_name,
        "tribe_id": enum_tail(row.get("Tribe")),
        "name_text_id": name_text_id,
        "zukan_index": row["ZukanIndex"],
        "zukan_suffix": str(row.get("ZukanIndexSuffix") or ""),
        "combi_rank": int(row["CombiRank"]),
        "combi_duplicate_priority": int(row["CombiDuplicatePriority"]),
        "ignore_combi": bool(row["IgnoreCombi"]),
    }


def normalize_special(
    row_name: str,
    row: dict[str, Any],
    tribe_to_pal: dict[str, str],
    character_to_pal: dict[str, str],
) -> dict[str, str]:
    raw_parent_a = enum_tail(row.get("ParentTribeA"))
    raw_parent_b = enum_tail(row.get("ParentTribeB"))
    raw_child = str(row.get("ChildCharacterID") or "")
    return {
        "source_row": row_name,
        "parent_a_id": tribe_to_pal.get(raw_parent_a.casefold(), raw_parent_a),
        "parent_a_gender": enum_tail(row.get("ParentGenderA")),
        "parent_b_id": tribe_to_pal.get(raw_parent_b.casefold(), raw_parent_b),
        "parent_b_gender": enum_tail(row.get("ParentGenderB")),
        "child_id": character_to_pal.get(raw_child.casefold(), raw_child),
    }


def special_key(recipe: dict[str, str]) -> tuple[tuple[str, str], tuple[str, str], str]:
    parents = sorted(
        (
            (recipe["parent_a_id"], recipe["parent_a_gender"]),
            (recipe["parent_b_id"], recipe["parent_b_gender"]),
        )
    )
    return parents[0], parents[1], recipe["child_id"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    source_dir = args.source_dir.resolve()
    output_dir = args.output_dir.resolve()
    paths = {
        "composite": source_dir / COMPOSITE_FILE,
        "monster": source_dir / MONSTER_FILE,
        "unique": source_dir / UNIQUE_FILE,
    }
    for path in paths.values():
        if not path.is_file():
            raise FileNotFoundError(path)

    composite, composite_rows = load_fmodel_table(paths["composite"], "CompositeDataTable")
    monster, monster_rows = load_fmodel_table(paths["monster"], "DataTable")
    unique, unique_rows = load_fmodel_table(paths["unique"], "DataTable")
    if composite_rows != monster_rows:
        raise ValueError(
            f"{COMPOSITE_FILE}: merged Rows differ from {MONSTER_FILE}; "
            "the source precedence must be reviewed"
        )

    parent_paths = [entry.get("ObjectPath", "") for entry in composite.get("Properties", {}).get("ParentTables", [])]
    expected_parent = "Pal/Content/Pal/DataTable/Character/DT_PalMonsterParameter_Common.0"
    if expected_parent not in parent_paths:
        raise ValueError(f"{COMPOSITE_FILE}: expected parent table was not found")

    released = [
        normalize_pal(row_name, row)
        for row_name, row in monster_rows.items()
        if canonical_released_pal(row_name, row)
    ]
    released.sort(key=lambda pal: (pal["zukan_index"], pal["zukan_suffix"], pal["pal_id"]))
    released_ids = {pal["pal_id"] for pal in released}
    normal_candidates = [pal for pal in released if not pal["ignore_combi"]]

    tribe_to_pal: dict[str, str] = {}
    character_to_pal: dict[str, str] = {}
    for pal in released:
        tribe_key = pal["tribe_id"].casefold()
        character_key = pal["pal_id"].casefold()
        if tribe_key in tribe_to_pal and tribe_to_pal[tribe_key] != pal["pal_id"]:
            raise ValueError(f"released Tribe maps to multiple Pal IDs: {pal['tribe_id']}")
        if character_key in character_to_pal and character_to_pal[character_key] != pal["pal_id"]:
            raise ValueError(f"released Character ID differs only by case: {pal['pal_id']}")
        tribe_to_pal[tribe_key] = pal["pal_id"]
        character_to_pal[character_key] = pal["pal_id"]

    raw_specials = [
        normalize_special(row_name, row, tribe_to_pal, character_to_pal)
        for row_name, row in unique_rows.items()
    ]
    valid_specials: list[dict[str, str]] = []
    excluded_specials: list[dict[str, Any]] = []
    for recipe in raw_specials:
        missing = sorted(
            pal_id
            for pal_id in (recipe["parent_a_id"], recipe["parent_b_id"], recipe["child_id"])
            if pal_id not in released_ids
        )
        if missing:
            excluded_specials.append({**recipe, "unreleased_or_missing_ids": missing})
        else:
            valid_specials.append(recipe)

    unique_valid_specials: list[dict[str, str]] = []
    duplicate_special_rows: list[str] = []
    seen_specials: set[tuple[tuple[str, str], tuple[str, str], str]] = set()
    for recipe in valid_specials:
        key = special_key(recipe)
        if key in seen_specials:
            duplicate_special_rows.append(recipe["source_row"])
            continue
        seen_specials.add(key)
        unique_valid_specials.append(recipe)

    rank_counts = Counter(pal["combi_rank"] for pal in normal_candidates)
    duplicate_rank_groups = {
        str(rank): count for rank, count in sorted(rank_counts.items()) if count > 1
    }
    custom_priority = [
        pal
        for pal in normal_candidates
        if pal["combi_duplicate_priority"] != pal["combi_rank"] * 100
    ]
    gendered = [
        recipe
        for recipe in unique_valid_specials
        if recipe["parent_a_gender"] != "None" or recipe["parent_b_gender"] != "None"
    ]

    excluded_rows = Counter()
    for row_name, row in monster_rows.items():
        if canonical_released_pal(row_name, row):
            continue
        if row.get("IsPal") is not True:
            excluded_rows["not_pal"] += 1
        elif not isinstance(row.get("ZukanIndex"), int) or row["ZukanIndex"] <= 0:
            excluded_rows["no_released_zukan_index"] += 1
        elif row_name.casefold() != enum_tail(row.get("Tribe")).casefold():
            excluded_rows["noncanonical_npc_or_boss_row"] += 1
        else:
            excluded_rows["other"] += 1

    report = {
        "source": {
            key: {"file": path.name, "sha256": sha256(path)} for key, path in paths.items()
        },
        "counts": {
            "monster_rows_raw": len(monster_rows),
            "released_canonical_pals": len(released),
            "normal_formula_child_candidates": len(normal_candidates),
            "ignore_combi_released_pals": len(released) - len(normal_candidates),
            "special_rows_raw": len(raw_specials),
            "special_rows_released_references": len(valid_specials),
            "special_rows_normalized_unique": len(unique_valid_specials),
            "special_rows_excluded_unreleased_or_missing": len(excluded_specials),
            "special_rows_duplicate_after_normalization": len(duplicate_special_rows),
            "gender_conditioned_special_rows": len(gendered),
        },
        "excluded_monster_rows_by_reason": dict(sorted(excluded_rows.items())),
        "duplicate_normal_candidate_rank_groups": duplicate_rank_groups,
        "custom_duplicate_priority_pals": custom_priority,
        "gender_conditioned_special_recipes": gendered,
        "duplicate_special_source_rows": duplicate_special_rows,
        "excluded_special_recipes": excluded_specials,
        "formula_status": {
            "average_rank": "candidate: (rank_a + rank_b + 1) // 2",
            "nearest_rank": "supported by historical reverse-engineered implementations; current 1.0 function body not present in Modding Kit",
            "tie_break": "candidate: lowest CombiDuplicatePriority; requires game test",
            "mutation": "excluded from deterministic V1 until settings and runtime behavior are verified",
            "ready_for_final_recipe_enumeration": False,
        },
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "pals-normalized.json").write_text(
        json.dumps(released, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output_dir / "special-recipes-normalized.json").write_text(
        json.dumps(unique_valid_specials, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output_dir / "source-analysis.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report["counts"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
