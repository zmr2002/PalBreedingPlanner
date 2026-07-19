#!/usr/bin/env python3
"""Generate a Palworld breeding table from normalized source data.

The caller chooses candidate or release output paths.  The build-24181527
rules have runtime evidence recorded in ``runtime-validation.json``; a new
game build must be revalidated before its output is promoted to release.
"""

from __future__ import annotations

import argparse
import csv
import json
from itertools import combinations_with_replacement
from pathlib import Path
from typing import Any


GENDER_NONE = "None"
ARTICLE_URL = (
    "https://www.lodenhu.com/post/"
    "mating-algorithm-formula-derived-through-reverse-derivation-accuracy-not-guaranteed"
)


def read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8-sig") as source:
        return json.load(source)


def species_pair(a: str, b: str) -> tuple[str, str]:
    return tuple(sorted((a, b)))  # type: ignore[return-value]


def parent_pair(
    a: str, gender_a: str, b: str, gender_b: str
) -> tuple[tuple[str, str], tuple[str, str]]:
    parents = sorted(((a, gender_a), (b, gender_b)))
    return parents[0], parents[1]


def normal_child(
    parent_a: dict[str, Any],
    parent_b: dict[str, Any],
    candidates: list[dict[str, Any]],
) -> tuple[dict[str, Any], int, list[dict[str, Any]], str]:
    target = (parent_a["combi_rank"] + parent_b["combi_rank"] + 1) // 2

    if parent_a["pal_id"] == parent_b["pal_id"]:
        self_candidate = next(
            (pal for pal in candidates if pal["pal_id"] == parent_a["pal_id"]), None
        )
        if self_candidate is not None:
            return self_candidate, target, [self_candidate], "same_species_self"

    non_b = [pal for pal in candidates if pal["zukan_suffix"] != "B"]
    parent_has_b = parent_a["zukan_suffix"] == "B" or parent_b["zukan_suffix"] == "B"
    both_ignored = parent_a["ignore_combi"] and parent_b["ignore_combi"]
    one_ignored = parent_a["ignore_combi"] != parent_b["ignore_combi"]
    max_parent_rank = max(parent_a["combi_rank"], parent_b["combi_rank"])
    dominant_non_ignored = (
        parent_b if parent_a["ignore_combi"] else parent_a
    ) if one_ignored else None

    if parent_has_b:
        pool = non_b
        pool_rule = "A_parent_has_B_suffix"
    elif both_ignored:
        # Build 24181527 runtime validation disproved the article's proposed
        # exclusion of an exact-rank child here:
        # ElecPanda(1020) + MimicDog(1740) -> SakuraSaurus(1380).
        # Both parents have IgnoreCombi=true, but the exact target remains a
        # valid non-B child.  Keep the article's non-B pool and apply this
        # locally verified correction.
        pool = non_b
        pool_rule = "B_both_IgnoreCombi_verified_exact_target_allowed"
    elif one_ignored and dominant_non_ignored["combi_rank"] >= 1700:
        probe = [
            pal
            for pal in candidates
            if not (pal["zukan_suffix"] == "B" and pal["combi_rank"] == target)
        ]
        b_distances = [
            abs(pal["combi_rank"] - target)
            for pal in probe
            if pal["zukan_suffix"] == "B"
        ]
        if not b_distances or min(b_distances) >= 20:
            pool = non_b
            pool_rule = "C_one_IgnoreCombi_high_nonignored_rank"
        else:
            pool = probe
            pool_rule = "C_fallthrough_to_probe"
    else:
        pool = [
            pal
            for pal in candidates
            if not (pal["zukan_suffix"] == "B" and pal["combi_rank"] == target)
        ]
        pool_rule = "D_base_pool"

    if pool_rule in {"C_fallthrough_to_probe", "D_base_pool"}:
        pool_non_b = [pal for pal in pool if pal["zukan_suffix"] != "B"]
        pool_b = [pal for pal in pool if pal["zukan_suffix"] == "B"]
        best_b_dist = min(
            (abs(pal["combi_rank"] - target) for pal in pool_b), default=float("inf")
        )
        best_n_dist = min(
            (abs(pal["combi_rank"] - target) for pal in pool_non_b), default=float("inf")
        )
        closest_b = [
            pal for pal in pool_b if abs(pal["combi_rank"] - target) == best_b_dist
        ]
        if best_b_dist < best_n_dist and len(closest_b) == 1:
            if one_ignored:
                if dominant_non_ignored["combi_rank"] >= 1000:
                    pool = [pal for pal in pool if pal is not closest_b[0]]
                    pool_rule = "D_remove_unique_closest_B_for_one_IgnoreCombi"
                else:
                    pool = pool_non_b
                    pool_rule = "D_nonB_for_low_rank_one_IgnoreCombi"
            else:
                pool = pool_non_b
                pool_rule = "D_nonB_for_unique_closest_B"
        else:
            tier_distance = min(abs(pal["combi_rank"] - target) for pal in pool)
            tier = [pal for pal in pool if abs(pal["combi_rank"] - target) == tier_distance]
            if (
                not one_ignored
                and tier
                and all(pal["zukan_suffix"] == "B" for pal in tier)
                and best_n_dist - tier_distance >= 10
                and max_parent_rank > 2000
            ):
                pool = pool_non_b
                pool_rule = "E_nonB_when_nearest_tier_all_B"

    if not pool:
        raise ValueError(
            f"candidate pool is empty for {parent_a['pal_id']} + {parent_b['pal_id']}"
        )
    distance = min(abs(pal["combi_rank"] - target) for pal in pool)
    nearest = [pal for pal in pool if abs(pal["combi_rank"] - target) == distance]
    if len(nearest) == 1:
        return nearest[0], target, nearest, pool_rule

    if len(nearest) != 2:
        raise ValueError(
            f"unexpected {len(nearest)}-way tie for {parent_a['pal_id']} + {parent_b['pal_id']}"
        )
    low, high = sorted(nearest, key=lambda pal: pal["combi_rank"])
    both_same_variant_type = (low["zukan_suffix"] == "B") == (high["zukan_suffix"] == "B")
    if both_same_variant_type:
        if (
            low["zukan_suffix"] == "B"
            and one_ignored
            and 650 <= max_parent_rank < 1200
            and low["combi_rank"] < target <= high["combi_rank"]
        ):
            winner = low
            tie_rule = "same_B_one_IgnoreCombi_mid_rank_choose_below_target"
        else:
            winner = high
            tie_rule = "same_variant_type_choose_higher_rank"
    else:
        non_b_tied = low if low["zukan_suffix"] != "B" else high
        if one_ignored and dominant_non_ignored["combi_rank"] > 1000:
            upper = [pal for pal in nearest if pal["combi_rank"] >= target]
            winner = max(upper or nearest, key=lambda pal: pal["combi_rank"])
            tie_rule = "mixed_one_IgnoreCombi_high_nonignored_choose_at_or_above_target"
        elif max_parent_rank >= 1500:
            winner = non_b_tied
            tie_rule = "mixed_high_parent_rank_choose_nonB"
        elif 650 <= max_parent_rank < 1100:
            winner = high
            tie_rule = "mixed_mid_parent_rank_choose_higher_rank"
        else:
            winner = non_b_tied
            tie_rule = "mixed_default_choose_nonB"
    return winner, target, nearest, f"{pool_rule};{tie_rule}"


def opposite_gender_coverage(
    recipes: list[dict[str, str]], a: str, b: str
) -> set[tuple[tuple[str, str], tuple[str, str]]]:
    coverage: set[tuple[tuple[str, str], tuple[str, str]]] = set()
    for recipe in recipes:
        coverage.add(
            parent_pair(
                recipe["parent_a_id"],
                recipe["parent_a_gender"],
                recipe["parent_b_id"],
                recipe["parent_b_gender"],
            )
        )
    return coverage


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pals", type=Path, required=True)
    parser.add_argument("--specials", type=Path, required=True)
    parser.add_argument("--output-pals-csv", type=Path, required=True)
    parser.add_argument("--output-csv", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    pals: list[dict[str, Any]] = read_json(args.pals)
    specials: list[dict[str, str]] = read_json(args.specials)
    pals_by_id = {pal["pal_id"]: pal for pal in pals}
    if len(pals_by_id) != len(pals):
        raise ValueError("normalized Pals contain duplicate pal_id values")
    candidates = [pal for pal in pals if not pal["ignore_combi"]]

    specials_by_pair: dict[tuple[str, str], list[dict[str, str]]] = {}
    for recipe in specials:
        key = species_pair(recipe["parent_a_id"], recipe["parent_b_id"])
        specials_by_pair.setdefault(key, []).append(recipe)

    recipes: list[dict[str, str]] = []
    tie_cases: list[dict[str, Any]] = []
    decision_rule_counts: dict[str, int] = {}
    partial_gender_overrides: list[dict[str, Any]] = []
    normal_count = 0
    special_count = 0

    ordered_ids = sorted(pals_by_id)
    for a, b in combinations_with_replacement(ordered_ids, 2):
        pair_specials = specials_by_pair.get(species_pair(a, b), [])
        for special in pair_specials:
            pa, pb = parent_pair(
                special["parent_a_id"],
                special["parent_a_gender"],
                special["parent_b_id"],
                special["parent_b_gender"],
            )
            recipes.append(
                {
                    "ChildId": special["child_id"],
                    "ParentAId": pa[0],
                    "ParentAGender": pa[1],
                    "ParentBId": pb[0],
                    "ParentBGender": pb[1],
                    "IsSpecial": "true",
                }
            )
            special_count += 1

        suppress_normal = False
        if pair_specials:
            if any(
                recipe["parent_a_gender"] == GENDER_NONE
                and recipe["parent_b_gender"] == GENDER_NONE
                for recipe in pair_specials
            ):
                suppress_normal = True
            elif a != b:
                expected = {
                    parent_pair(a, "Male", b, "Female"),
                    parent_pair(a, "Female", b, "Male"),
                }
                covered = opposite_gender_coverage(pair_specials, a, b)
                if covered == expected:
                    suppress_normal = True
                else:
                    partial_gender_overrides.append(
                        {
                            "parent_a_id": a,
                            "parent_b_id": b,
                            "covered": sorted(covered),
                            "expected": sorted(expected),
                        }
                    )
                    suppress_normal = True

        if suppress_normal:
            continue

        winner, target, nearest, decision_rule = normal_child(
            pals_by_id[a], pals_by_id[b], candidates
        )
        decision_rule_counts[decision_rule] = decision_rule_counts.get(decision_rule, 0) + 1
        recipes.append(
            {
                "ChildId": winner["pal_id"],
                "ParentAId": a,
                "ParentAGender": GENDER_NONE,
                "ParentBId": b,
                "ParentBGender": GENDER_NONE,
                "IsSpecial": "false",
            }
        )
        normal_count += 1
        if len(nearest) > 1:
            tie_cases.append(
                {
                    "parent_a_id": a,
                    "parent_b_id": b,
                    "parent_a_rank": pals_by_id[a]["combi_rank"],
                    "parent_b_rank": pals_by_id[b]["combi_rank"],
                    "target_rank": target,
                    "nearest_candidates": [
                        {
                            "pal_id": pal["pal_id"],
                            "combi_rank": pal["combi_rank"],
                            "combi_duplicate_priority": pal["combi_duplicate_priority"],
                        }
                        for pal in sorted(nearest, key=lambda item: item["combi_rank"])
                    ],
                    "candidate_winner": winner["pal_id"],
                    "decision_rule": decision_rule,
                }
            )

    recipes.sort(
        key=lambda row: (
            row["ChildId"],
            row["ParentAId"],
            row["ParentAGender"],
            row["ParentBId"],
            row["ParentBGender"],
            row["IsSpecial"],
        )
    )
    for index, row in enumerate(recipes, start=1):
        row["Name"] = f"Recipe_{index:06d}"

    fieldnames = (
        "Name",
        "ChildId",
        "ParentAId",
        "ParentAGender",
        "ParentBId",
        "ParentBGender",
        "IsSpecial",
    )
    args.output_csv.parent.mkdir(parents=True, exist_ok=True)
    with args.output_csv.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(recipes)

    args.output_pals_csv.parent.mkdir(parents=True, exist_ok=True)
    with args.output_pals_csv.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(
            target,
            fieldnames=("Name", "PalId", "InternalKey", "EnglishFallbackName"),
            lineterminator="\n",
        )
        writer.writeheader()
        for index, pal in enumerate(pals, start=1):
            writer.writerow(
                {
                    "Name": f"Pal_{index:04d}",
                    "PalId": pal["pal_id"],
                    "InternalKey": pal["pal_id"],
                    # Candidate-only placeholder. Final generation will use localization data.
                    "EnglishFallbackName": pal["pal_id"],
                }
            )

    # Prefer low-index parents when presenting possible manual tests.
    tie_cases.sort(
        key=lambda case: (
            max(
                pals_by_id[case["parent_a_id"]]["zukan_index"],
                pals_by_id[case["parent_b_id"]]["zukan_index"],
            ),
            case["parent_a_id"],
            case["parent_b_id"],
        )
    )
    report = {
        "status": "v1_formula_validated_for_build_24181527",
        "rule_source": ARTICLE_URL,
        "assumptions": {
            "target_rank": "(rank_a + rank_b + 1) // 2",
            "normal_child_pool": "released canonical Pals with IgnoreCombi=false",
            "nearest_rule": "minimum absolute CombiRank distance",
            "pool_and_tie_rules": (
                "LodenHu 2026-07-11 reverse-derived rules with build 24181527 "
                "runtime-verified corrections"
            ),
            "special_rule": "released DT_PalCombiUnique rows override the normal formula",
        },
        "verified_corrections": [
            {
                "rule": "both IgnoreCombi parents retain an exact-target non-B child",
                "evidence": "ElecPanda + MimicDog -> SakuraSaurus",
                "game_version": "v1.0.1",
                "steam_build_id": "24181527",
            }
        ],
        "counts": {
            "pals": len(pals),
            "normal_child_candidates": len(candidates),
            "recipes_total": len(recipes),
            "normal_recipes": normal_count,
            "special_recipes": special_count,
            "tie_parent_pairs": len(tie_cases),
            "partial_gender_overrides": len(partial_gender_overrides),
        },
        "selected_tie_test_cases": tie_cases[:20],
        "all_tie_test_cases": tie_cases,
        "decision_rule_counts": dict(sorted(decision_rule_counts.items())),
        "partial_gender_overrides": partial_gender_overrides,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["counts"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
