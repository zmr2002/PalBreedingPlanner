#!/usr/bin/env python3
"""Select low-index parent pairs that distinguish layered and simple rules."""

from __future__ import annotations

import argparse
import json
from itertools import combinations_with_replacement
from pathlib import Path
from typing import Any

from generate_candidate_recipes import normal_child, species_pair


def read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8-sig") as source:
        return json.load(source)


def simple_child(
    parent_a: dict[str, Any],
    parent_b: dict[str, Any],
    candidates: list[dict[str, Any]],
) -> dict[str, Any]:
    target = (parent_a["combi_rank"] + parent_b["combi_rank"] + 1) // 2
    distance = min(abs(pal["combi_rank"] - target) for pal in candidates)
    nearest = [pal for pal in candidates if abs(pal["combi_rank"] - target) == distance]
    return max(nearest, key=lambda pal: (pal["combi_rank"], pal["pal_id"]))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pals", type=Path, required=True)
    parser.add_argument("--specials", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    pals: list[dict[str, Any]] = read_json(args.pals)
    specials: list[dict[str, str]] = read_json(args.specials)
    by_id = {pal["pal_id"]: pal for pal in pals}
    candidates = [pal for pal in pals if not pal["ignore_combi"]]
    special_pairs = {
        species_pair(recipe["parent_a_id"], recipe["parent_b_id"])
        for recipe in specials
    }
    categories: dict[str, list[dict[str, Any]]] = {
        "parent_has_B_suffix": [],
        "both_IgnoreCombi": [],
        "one_IgnoreCombi": [],
        "nearest_all_B_fallback": [],
        "mixed_B_nonB_tie": [],
    }

    for a_id, b_id in combinations_with_replacement(sorted(by_id), 2):
        if species_pair(a_id, b_id) in special_pairs:
            continue
        a, b = by_id[a_id], by_id[b_id]
        layered, target, nearest, rule = normal_child(a, b, candidates)
        simple = simple_child(a, b, candidates)
        if layered["pal_id"] == simple["pal_id"]:
            continue
        case = {
            "parent_a_id": a_id,
            "parent_b_id": b_id,
            "parent_a_zukan": a["zukan_index"],
            "parent_b_zukan": b["zukan_index"],
            "parent_a_rank": a["combi_rank"],
            "parent_b_rank": b["combi_rank"],
            "target_rank": target,
            "layered_result": layered["pal_id"],
            "simple_result": simple["pal_id"],
            "decision_rule": rule,
            "final_nearest": [pal["pal_id"] for pal in nearest],
        }
        if a["zukan_suffix"] == "B" or b["zukan_suffix"] == "B":
            categories["parent_has_B_suffix"].append(case)
        if a["ignore_combi"] and b["ignore_combi"]:
            categories["both_IgnoreCombi"].append(case)
        elif a["ignore_combi"] != b["ignore_combi"]:
            categories["one_IgnoreCombi"].append(case)
        if rule.startswith("E_"):
            categories["nearest_all_B_fallback"].append(case)
        if ";mixed_" in rule:
            categories["mixed_B_nonB_tie"].append(case)

    def sort_key(case: dict[str, Any]) -> tuple[int, int, str, str]:
        return (
            max(case["parent_a_zukan"], case["parent_b_zukan"]),
            case["parent_a_zukan"] + case["parent_b_zukan"],
            case["parent_a_id"],
            case["parent_b_id"],
        )

    selected = {
        category: sorted(cases, key=sort_key)[:20]
        for category, cases in categories.items()
    }
    report = {
        "purpose": "Pairs where LodenHu layered rules and a simple nearest-rank rule predict different children",
        "category_counts": {key: len(value) for key, value in categories.items()},
        "selected_low_index_cases": selected,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["category_counts"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
