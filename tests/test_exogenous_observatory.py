"""Unit and deep stress tests for blind Taint-3 ExogenousBenchmarkObservatory."""

from __future__ import annotations

import pytest

from dreamland.ast_mdl import ConceptLibrary
from dreamland.bitemporal_ledger import BiTemporalChronosLedger
from dreamland.exogenous_observatory import (
    ExogenousBenchmarkObservatory,
    generate_euler_asymmetric_top_table,
    generate_kepler_orbital_table,
    generate_lorentz_minkowski_table,
    generate_noise_decoy_table,
)
from dreamland.pfo_sandbox import FosterStineAlphaGovernor


@pytest.fixture(scope="module")
def v10_obs_result() -> dict[str, object]:
    obs = ExogenousBenchmarkObservatory(seed=20261000, n_rows=24)
    return obs.execute_observatory(
        library=ConceptLibrary(),
        governor=FosterStineAlphaGovernor(),
        ledger=BiTemporalChronosLedger(),
        theorems=[],
        existing_operator_ids=["MOP_64_STEREO_DUAL_BASELINE_CROSS_INVARIANT"],
    )


@pytest.mark.deep
def test_observatory_discovers_3_blind_laws_and_abstains_on_all_decoys(
    v10_obs_result: dict[str, object],
) -> None:
    assert v10_obs_result["exogenous_blind_laws_proved_count"] == 3
    assert v10_obs_result["physical_mirages_refuted_count"] >= 3
    assert v10_obs_result["noise_decoy_streams_abstained_count"] == 3
    assert v10_obs_result["spurious_noise_laws_admitted"] == 0
    assert v10_obs_result["enr_zero_leakage_verified"] is True


@pytest.mark.deep
def test_observatory_all_laws_meet_taste_055_and_biba_promotion(
    v10_obs_result: dict[str, object],
) -> None:
    assert v10_obs_result["all_taste_above_055"] is True
    assert float(v10_obs_result["min_taste_score"]) >= 0.55  # type: ignore[arg-type]
    assert v10_obs_result["biba_blocked_direct_core_write"] is True
    promotions = v10_obs_result["taint_promotions"]
    assert isinstance(promotions, list) and len(promotions) == 3
    for p in promotions:
        assert p["taint_in"] == 3 and p["taint_out"] == 0


@pytest.mark.deep
def test_observatory_mints_monotonic_mop_65_plus_and_preserves_plan_59(
    v10_obs_result: dict[str, object],
) -> None:
    dc = v10_obs_result["dreamcoder_compression"]
    assert isinstance(dc, dict)
    assert dc["max_mop_id"] >= 65
    assert all(oid.startswith(("MOP_65_", "MOP_66_", "MOP_67_", "MOP_68_")) for oid in dc["minted_operator_ids"])
    assert v10_obs_result["tier_v4_stereo_quarantine_preserved"] is True


@pytest.mark.deep
def test_observatory_theorem_ids_start_at_conj_auto_89(
    v10_obs_result: dict[str, object],
) -> None:
    thms = v10_obs_result["theorems"]
    assert isinstance(thms, list)
    ids = [t.theorem_id for t in thms]
    assert ids == ["CONJ-AUTO-89", "CONJ-AUTO-90", "CONJ-AUTO-91"]
    assert all(t.mutant_kill_ratio == 1.0 for t in thms)


@pytest.mark.deep
def test_observatory_lie_matrix_quartet_all_proved(
    v10_obs_result: dict[str, object],
) -> None:
    lie = v10_obs_result["lie_matrix_certificates"]
    assert isinstance(lie, dict)
    for key in (
        "SO3_JACOBI",
        "SO3_CUBIC_RODRIGUES",
        "SO3_COMMUTATOR_CLOSURE",
        "SO3_CAYLEY_ORTHOGONALITY",
        "SO3_CAYLEY_DET",
    ):
        assert lie[key]["status"] == "PROOF_CERTIFIED_UNIVERSAL"


def test_table_generators_use_strictly_anonymous_column_names() -> None:
    for tbl in (
        generate_kepler_orbital_table(16),
        generate_euler_asymmetric_top_table(16),
        generate_lorentz_minkowski_table(16),
        generate_noise_decoy_table("sha256_hash", 16),
    ):
        assert all(k.startswith("col_") for k in tbl.keys())
        assert all(len(v) == 16 for v in tbl.values())


@pytest.mark.deep
def test_deep_observatory_reproducible_across_alternate_seeds() -> None:
    for seed in (20261099, 20261111):
        obs = ExogenousBenchmarkObservatory(seed=seed, n_rows=28)
        out = obs.execute_observatory(
            library=ConceptLibrary(),
            governor=FosterStineAlphaGovernor(),
            ledger=BiTemporalChronosLedger(),
            theorems=[],
            existing_operator_ids=["MOP_64_STEREO_DUAL_BASELINE_CROSS_INVARIANT"],
        )
        assert out["exogenous_blind_laws_proved_count"] == 3
        assert out["spurious_noise_laws_admitted"] == 0
        assert out["all_taste_above_055"] is True


@pytest.mark.deep
def test_deep_kepler_and_euler_conservation_exact_on_64_rows() -> None:
    from fractions import Fraction

    kep = generate_kepler_orbital_table(32, seed=77)
    for i in range(len(kep["col_0"])):
        x, y = Fraction(kep["col_0"][i]), Fraction(kep["col_1"][i])
        vx, vy = Fraction(kep["col_2"][i]), Fraction(kep["col_3"][i])
        assert x * vy - y * vx == Fraction(20)

    eul = generate_euler_asymmetric_top_table(64, seed=88)
    for i in range(64):
        lx, ly, lz = Fraction(eul["col_0"][i]), Fraction(eul["col_1"][i]), Fraction(eul["col_2"][i])
        assert lx * lx + ly * ly + lz * lz == Fraction(29)
