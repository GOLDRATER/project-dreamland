"""Unit and deep stress tests for CompositionalMCTSDiscoverer, DreamCoderLibraryLearner, and MOP ID repair."""

from __future__ import annotations

import pytest

from dreamland.ast_mdl import ConceptLibrary
from dreamland.open_collider import (
    CompositionalMCTSDiscoverer,
    DreamCoderLibraryLearner,
    allocate_next_mop_id,
    extract_max_mop_id,
    extract_max_plan_id,
    reconcile_v90_kinematic_mop_ids,
)


def test_reconcile_v90_kinematic_mop_ids_eliminates_collisions() -> None:
    mixed_ops = [
        {"operator_id": "MOP_45_SD_TRI_ORGAN_FAULT_WEDGE"},
        {"operator_id": "MOP_46_SD_FAULT_CURVATURE_LOCALIZER"},
        {"operator_id": "MOP_47_BYZANTINE_SYNDROME_ENERGY_ISOLATOR"},
        {"operator_id": "MOP_45_SO3_HAT_LAGRANGE_ENERGY_PARTITION"},
        {"operator_id": "MOP_46_SO3_CAYLEY_RODRIGUES_ISOMETRY"},
        {"operator_id": "MOP_47_STEREO_DUAL_BASELINE_CROSS_INVARIANT"},
    ]
    reconciled, rep = reconcile_v90_kinematic_mop_ids(mixed_ops)
    assert rep["mop_id_monotonicity_repaired"] is True
    assert rep["remaining_collisions"] == {}
    ids = [o["operator_id"] for o in reconciled]
    assert "MOP_45_SD_TRI_ORGAN_FAULT_WEDGE" in ids
    assert "MOP_62_SO3_HAT_LAGRANGE_ENERGY_PARTITION" in ids
    assert "MOP_63_SO3_CAYLEY_RODRIGUES_ISOMETRY" in ids
    assert "MOP_64_STEREO_DUAL_BASELINE_CROSS_INVARIANT" in ids
    assert allocate_next_mop_id(ids, "NEW_MACRO", min_floor=65) == "MOP_65_NEW_MACRO"


def test_extract_max_plan_and_mop_ids() -> None:
    assert extract_max_mop_id(["MOP_12_A", "MOP_64_B", "MOP_67_C"]) == 67
    assert extract_max_plan_id(
        [{"plan_id": "PLAN-55", "title": "PLAN-63_OPEN_HORIZON_V10"}]
    ) == 63


def test_mcts_discovers_hidden_quadratic_circle_law_blindly() -> None:
    # Exact Pythagorean triples scaled: col_0^2 + col_1^2 == col_2^2
    triples = [
        (3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (20, 21, 29),
        (9, 40, 41), (12, 35, 37), (11, 60, 61), (13, 84, 85), (16, 63, 65),
        (28, 45, 53), (33, 56, 65), (36, 77, 85), (39, 80, 89),
    ]
    cols = {
        "col_0": [str(a) for a, _, _ in triples],
        "col_1": [str(b) for _, b, _ in triples],
        "col_2": [str(c) for _, _, c in triples],
    }
    res = CompositionalMCTSDiscoverer(max_depth=2, max_nodes=120).discover_from_table(
        dataset_id="pythag_blind",
        columns=cols,
    )
    assert res["abstained"] is False
    assert res["discovered_count"] >= 1
    assert res["discovered_candidates"][0]["holdout_max_abs_err"] == 0.0
    assert res["enr_zero_leakage_verified"] is True


def test_mcts_rejects_algebraic_tautologies_and_abstains_on_noise() -> None:
    import hashlib

    cols = {
        f"col_{c}": [
            str((int(hashlib.sha256(f"{r}:{c}".encode()).hexdigest()[:6], 16) % 9973) - 4986)
            for r in range(20)
        ]
        for c in range(6)
    }
    res = CompositionalMCTSDiscoverer(max_depth=2, max_nodes=120).discover_from_table(
        dataset_id="pure_hash_noise",
        columns=cols,
    )
    assert res["abstained"] is True
    assert res["discovered_count"] == 0
    assert res["abstention_reason"] == "NO_EXACT_COMPRESSIBLE_INVARIANT"


def test_mcts_respects_custom_512_dim_svd_eigen_prior() -> None:
    cols = {
        "col_0": [str(i) for i in range(1, 16)],
        "col_1": [str(2 * i + 1) for i in range(1, 16)],
        "col_2": [str(i * (2 * i + 1)) for i in range(1, 16)],
    }
    res = CompositionalMCTSDiscoverer(max_nodes=100).discover_from_table(
        dataset_id="svd_prior_check",
        columns=cols,
        hippocampus_prior=lambda op: 1.8 if op == "PRODUCT" else 0.2,
    )
    assert res["search_stats"]["svd_priors"]["PRODUCT"] > res["search_stats"]["svd_priors"]["RATIO"]
    assert res["abstained"] is False


def test_dreamcoder_library_learner_mints_monotonic_mop_65_plus() -> None:
    lib = ConceptLibrary()
    learner = DreamCoderLibraryLearner(min_occurrences=2, min_node_size=3, min_compression_bits=2.0)
    out = learner.compress_and_crystallize(
        expressions=[
            "(col_0 ** 2) + (col_1 ** 2) == (col_2 ** 2)",
            "(col_3 ** 2) + (col_4 ** 2) == (col_5 ** 2)",
            "((col_0 ** 2) + (col_1 ** 2)) - (col_3 ** 2) == 0",
        ],
        existing_operator_ids=["MOP_64_STEREO_DUAL_BASELINE_CROSS_INVARIANT"],
        library=lib,
        max_new_operators=2,
        min_mop_floor=65,
    )
    assert out["ok"] is True
    assert len(out["minted_operators"]) >= 1
    assert out["minted_operators"][0].operator_id.startswith("MOP_65_")
    assert out["total_compression_gain_bits"] > 0.0
    assert out["max_mop_id"] >= 65


@pytest.mark.deep
def test_deep_mcts_discovers_3d_hyperbolic_conservation_across_48_rows() -> None:
    from fractions import Fraction

    cols = {"col_0": [], "col_1": [], "col_2": [], "col_3": []}
    for k in range(1, 49):
        a = Fraction(k, 3)
        b = Fraction(k + 2, 5)
        c = Fraction(k - 4, 7)
        d = a * b + c * c
        cols["col_0"].append(str(a))
        cols["col_1"].append(str(b))
        cols["col_2"].append(str(c))
        cols["col_3"].append(str(d))
    res = CompositionalMCTSDiscoverer(max_depth=2, max_nodes=240).discover_from_table(
        dataset_id="deep_hyperbolic",
        columns=cols,
    )
    assert res["abstained"] is False
    assert res["discovered_candidates"][0]["holdout_max_abs_err"] == 0.0


@pytest.mark.deep
def test_deep_mcts_abstains_across_five_independent_prng_seeds() -> None:
    import hashlib

    for seed in (101, 202, 303, 404, 505):
        cols = {
            f"col_{c}": [
                str((int(hashlib.sha256(f"{seed}|{r}|{c}".encode()).hexdigest()[:6], 16) % 10007) - 5003)
                for r in range(28)
            ]
            for c in range(6)
        }
        res = CompositionalMCTSDiscoverer(max_depth=2, max_nodes=240, seed=seed).discover_from_table(
            dataset_id=f"deep_noise_{seed}",
            columns=cols,
        )
        assert res["abstained"] is True, f"False positive on seed={seed}: {res['discovered_candidates']}"
