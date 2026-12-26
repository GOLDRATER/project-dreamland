"""Isometric d_in=128 -> 512 / d_core=12 -> 32 cortical expansion tests (Project Dreamland v9.0)."""

from __future__ import annotations

import numpy as np
import pytest

from dreamland.at_dream import AtDreamSovereignEngine, AtomicOverlayStore, QRSVDHippocampusOverlay
from dreamland.cortical_512 import (
    EXT_D_CORE,
    EXT_D_IN,
    EXT_NULL_SPACE_CAPACITY,
    IsometricCorticalExpander,
    V81_D_CORE,
    V81_D_IN,
    V90_D_CORE,
    V90_D_IN,
    V90_NULL_SPACE_CAPACITY,
)
from dreamland.hippocampus import EpistemicHippocampusBridge, project_hippocampus_query_from_sidecars
from dream_mcp.store import InMemoryGcsStore


def _make_v81_sample(rank: int = 58, seed: int = 7) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    u128, _ = np.linalg.qr(rng.standard_normal((V81_D_IN, V81_D_CORE)), mode="reduced")
    p128 = np.eye(V81_D_IN) - (u128 @ u128.T)
    b128 = rng.standard_normal((V81_D_IN, rank)) * 0.25
    a128 = rng.standard_normal((rank, V81_D_IN)) @ p128
    e128 = rng.standard_normal((V81_D_IN, 24)) * 0.2
    return u128, b128, a128, e128


def test_cortical_512_constants_exact() -> None:
    assert (V81_D_IN, V81_D_CORE) == (128, 12)
    assert (V90_D_IN, V90_D_CORE) == (512, 32)
    assert V90_NULL_SPACE_CAPACITY == 480
    assert (EXT_D_IN, EXT_D_CORE, EXT_NULL_SPACE_CAPACITY) == (384, 20, 364)


def test_expander_rejects_invalid_target_dims() -> None:
    with pytest.raises(ValueError):
        IsometricCorticalExpander(target_d_in=128, target_d_core=32)
    with pytest.raises(ValueError):
        IsometricCorticalExpander(target_d_in=512, target_d_core=12)


def test_expander_rejects_mismatched_v81_shapes() -> None:
    u128, b128, a128, _ = _make_v81_sample()
    exp = IsometricCorticalExpander()
    with pytest.raises(ValueError):
        exp.lift_from_v81(u_core_128=u128[:64, :], b_r_128=b128, a_r_128=a128)
    with pytest.raises(ValueError):
        exp.lift_from_v81(u_core_128=u128, b_r_128=b128[:, :-2], a_r_128=a128)


def test_block_diagonal_core_orthonormality_and_null_space_rank() -> None:
    u128, b128, a128, e128 = _make_v81_sample()
    res = IsometricCorticalExpander().lift_from_v81(
        u_core_128=u128,
        b_r_128=b128,
        a_r_128=a128,
        lift_e_128=e128,
        novel_concept_blobs=["so3_mode_1", "so3_mode_2", "stereo_mode_3"],
    )
    assert res.u_core_512.shape == (512, 32)
    assert np.allclose(res.u_core_512[:128, :12], u128, atol=1e-13)
    assert np.allclose(res.u_core_512[:128, 12:], 0.0, atol=1e-15)
    assert np.allclose(res.u_core_512[128:, :12], 0.0, atol=1e-15)
    ortho_err = float(np.linalg.norm((res.u_core_512.T @ res.u_core_512) - np.eye(32), ord="fro"))
    assert ortho_err < 1e-13
    assert res.telemetry["null_space_modes_capacity"] == 480


def test_historical_singular_values_and_recall_scores_preserved() -> None:
    u128, b128, a128, e128 = _make_v81_sample()
    res = IsometricCorticalExpander().lift_from_v81(
        u_core_128=u128,
        b_r_128=b128,
        a_r_128=a128,
        lift_e_128=e128,
        novel_concept_blobs=["m1", "m2", "m3"],
    )
    assert res.telemetry["max_historical_sv_diff"] < 1e-12
    assert res.telemetry["historical_recall_max_abs_diff"] < 1e-12
    assert res.telemetry["isometric_embedding_drift_fro"] < 1e-11
    assert res.telemetry["effective_svd_rank"] == 61
    assert res.telemetry["isometric_invariance_verified"] is True


def test_lift_is_deterministic_across_repeated_calls() -> None:
    u128, b128, a128, e128 = _make_v81_sample()
    r1 = IsometricCorticalExpander(seed=20260900).lift_from_v81(
        u_core_128=u128, b_r_128=b128, a_r_128=a128, lift_e_128=e128, novel_concept_blobs=["a", "b", "c"]
    )
    r2 = IsometricCorticalExpander(seed=20260900).lift_from_v81(
        u_core_128=u128, b_r_128=b128, a_r_128=a128, lift_e_128=e128, novel_concept_blobs=["a", "b", "c"]
    )
    assert np.allclose(r1.u_core_512, r2.u_core_512, atol=0.0)
    assert np.allclose(r1.a_r_512, r2.a_r_512, atol=0.0)
    assert np.allclose(r1.b_r_512, r2.b_r_512, atol=0.0)


def test_contrastive_lift_and_theorem_keys_stay_orthogonal_to_u_core_512() -> None:
    u128, b128, a128, e128 = _make_v81_sample()
    rng = np.random.default_rng(13)
    p128 = np.eye(128) - (u128 @ u128.T)
    c128 = p128 @ rng.standard_normal((128, 24))
    k128 = p128 @ rng.standard_normal(128)
    res = IsometricCorticalExpander().lift_from_v81(
        u_core_128=u128,
        b_r_128=b128,
        a_r_128=a128,
        lift_e_128=e128,
        contrastive_lift_perp_128=c128,
        theorem_keys_128=[k128],
    )
    assert res.contrastive_lift_perp_512 is not None
    assert float(np.linalg.norm(res.u_core_512.T @ res.contrastive_lift_perp_512, ord="fro")) < 1e-12
    assert res.theorem_keys_512[0].shape == (512,)
    assert float(np.linalg.norm(res.u_core_512.T @ res.theorem_keys_512[0])) < 1e-12


def test_novel_modes_occupy_only_extension_subspace_384() -> None:
    u128, b128, a128, _ = _make_v81_sample(rank=58)
    res = IsometricCorticalExpander().lift_from_v81(
        u_core_128=u128, b_r_128=b128, a_r_128=a128, novel_concept_blobs=["x", "y", "z", "w"]
    )
    assert res.b_r_512.shape == (512, 62)
    assert np.allclose(res.b_r_512[:128, 58:], 0.0, atol=1e-15)
    assert np.allclose(res.a_r_512[58:, :128], 0.0, atol=1e-15)


def test_qrsvd_overlay_initializes_and_hydrates_512_32_directly() -> None:
    ov = QRSVDHippocampusOverlay(d_in=512, d_out=512, d_core=32, max_rank=64)
    assert ov.U_core.shape == (512, 32)
    assert ov.P_perp.shape == (512, 512)
    assert ov.merged_core_drift_fro() < 1e-11

    u128, b128, a128, _ = _make_v81_sample(rank=58)
    res = IsometricCorticalExpander().lift_from_v81(
        u_core_128=u128, b_r_128=b128, a_r_128=a128, novel_concept_blobs=["m1", "m2", "m3"]
    )
    ov_resize = QRSVDHippocampusOverlay(d_in=128, d_out=128, d_core=12)
    ov_resize.hydrate_base_svd_core(res.b_r_512, res.a_r_512, u_core=res.u_core_512, raw_writes_count=248)
    assert (ov_resize.d_in, ov_resize.d_out, ov_resize.d_core) == (512, 512, 32)
    assert ov_resize.effective_svd_rank() == 61
    assert ov_resize.merged_core_drift_fro() < 1e-11


def test_qrsvd_hydrate_rejects_resize_without_u_core() -> None:
    u128, b128, a128, _ = _make_v81_sample()
    res = IsometricCorticalExpander().lift_from_v81(u_core_128=u128, b_r_128=b128, a_r_128=a128)
    ov = QRSVDHippocampusOverlay(d_in=128, d_out=128, d_core=12)
    with pytest.raises(ValueError):
        ov.hydrate_base_svd_core(res.b_r_512, res.a_r_512)


def test_sidecar_projection_reports_9_tools_and_zero_leakage_at_512(
    v90_standalone_bundle: dict[str, object],
) -> None:
    out = v90_standalone_bundle["out"]
    assert isinstance(out, dict)
    svd_doc = out["svd_core_doc"]
    assert svd_doc["d_in"] == 512 and svd_doc["d_core"] == 32
    proj = project_hippocampus_query_from_sidecars(
        "Cayley Rodrigues 3D rotation norm conservation",
        svd_core_doc=svd_doc,
        capsule_doc=out["wake_capsule"],
        live_overlay_doc=out["live_overlay_doc"],
        top_k=5,
    )
    assert proj["core_subspace_leakage_l2"] < 1e-12
    assert proj["svd_core_telemetry"]["d_in"] == 512
    assert proj["standalone_v90_telemetry"]["null_space_modes_capacity"] == 480
    assert proj["at_dream_mcp_telemetry"]["dream_tool_count"] == 9
    assert proj["at_dream_mcp_telemetry"]["docker_dream_smoke_status"] == "PASS_DOCKER_BUILD_9_TOOLS"


def test_engine_hydrates_from_512_dim_sidecars(v90_standalone_bundle: dict[str, object]) -> None:
    store = v90_standalone_bundle["store"]
    assert isinstance(store, InMemoryGcsStore)
    eng = AtDreamSovereignEngine(overlay_store=AtomicOverlayStore(state_store=store))
    assert (eng.hippocampus.d_in, eng.hippocampus.d_core) == (512, 32)
    assert eng.hippocampus.effective_svd_rank() >= 60
    assert eng.hippocampus.merged_core_drift_fro() < 1e-11


def test_bridge_apply_isometric_expansion_512(repo_hippocampus_bridge: EpistemicHippocampusBridge) -> None:
    from dreamland.hippocampus import _clone_hippo_bridge

    bridge = _clone_hippo_bridge(repo_hippocampus_bridge)
    tel = bridge.apply_isometric_expansion_512(
        novel_concept_blobs=["kinematic_test_1", "kinematic_test_2", "kinematic_test_3"],
        target_d_in=512,
        target_d_core=32,
        min_post_rank=60,
        seed=20260900,
    )
    assert tel["d_in"] == 512
    assert tel["d_core"] == 32
    assert tel["null_space_modes_capacity"] == 480
    assert tel["isometric_embedding_drift_fro"] < 1e-11
    assert tel["effective_svd_rank"] >= 60


def test_min_post_rank_auto_pads_when_fewer_novel_blobs() -> None:
    u128, b128, a128, _ = _make_v81_sample(rank=58)
    res = IsometricCorticalExpander().lift_from_v81(
        u_core_128=u128, b_r_128=b128, a_r_128=a128, novel_concept_blobs=[], min_post_rank=62
    )
    assert res.telemetry["new_cortical_modes_added"] == 4
    assert res.telemetry["effective_svd_rank"] == 62


def test_reorthonormalizes_slightly_perturbed_u128() -> None:
    u128, b128, a128, _ = _make_v81_sample()
    u_dirty = u128 + 1e-6 * np.ones_like(u128)
    res = IsometricCorticalExpander().lift_from_v81(u_core_128=u_dirty, b_r_128=b128, a_r_128=a128)
    assert res.telemetry["u_core_orthonormality_err_fro"] < 1e-13
    assert res.telemetry["isometric_embedding_drift_fro"] < 1e-11
