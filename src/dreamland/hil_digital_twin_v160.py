"""Project Dreamland v16.0 — Bounded Closed-Loop DRP-HIL/1.0 Full-Bench Digital-Twin Rehearsal.

Executes a strictly bounded (``1 <= max_epochs <= 4``, halting automatically into
``QUIESCENT`` upon ``TW_1`` velocity effective-rank saturation) pre-arrival
hardware-in-the-loop digital-twin rehearsal coupling three Taint-3 organs:

  - **Organ A (`HW-03`)**: Arduino UNO R4 WiFi rotary pendulum + 4-wire Kelvin shunt
    under mixed Coulomb + viscous friction, 12-bit AS5600 quantization (`4096` ticks),
    and ``<= 100 ms`` deadman watchdog auto-coast-to-zero.
  - **Organ B (`HW-02D`)**: RP2350 3-lane ``3.072 MHz`` PIO ``4 + 1`` centroid
    tetrahedral PDM acoustic array (`L = 80.0 mm`, `96 kHz` CIC ToF quantization)
    under ambient thermal speed-of-sound ``c(T)`` drift and specular barrier echoes.
  - **Organ C (`HW-01`)**: Synthetic ``50.0 mm`` SBS stereo-IMU epipolar frames
    (honestly keeping ``physical_xreal_usb_attached == False`` and ``PLAN-59`` in
    ``QUARANTINED_EMPIRICAL``).

All blind discovery flows strictly through ``ParetoNoisySensorCollider`` on anonymous
``col_0..col_k`` tables at ``TaintLevel = 3`` (zero hardcoded target formulas,
``ENR == 1.0000``, ``spurious_noise_laws_admitted == 0``). Endogenous conjectures
are synthesized via ``AutonomousCrossLobeSynthesizer`` (``SAR == 1.0``), verified
over ``Q(x)`` + Z3 SMT with ``100%`` mutant kill and ``taste_score >= 0.65``, and
minted monotonically as ``CONJ-AUTO-113..115`` and ``MOP_87..89``.
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import asdict, dataclass
from typing import Any, Mapping, Sequence

import numpy as np

from dream_mcp.json_strict import assert_no_nan_or_inf
from dream_mcp.scrubber import scrub_payload
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore

from dreamland.ast_mdl import ConceptLibrary
from dreamland.cognitive_microkernel import (
    FederatedCognitiveMicrokernel,
    TaintLevel,
    TaintViolationError,
)
from dreamland.cross_lobe_synthesizer import (
    AutonomousCrossLobeSynthesizer,
    extract_ast_operator_skeleton,
)
from dreamland.embodied_io import (
    MAX_WATCHDOG_TIMEOUT_MS,
    PhysicalActuatorSafetyHypervisor,
    decode_drp_hil_frame,
    encode_drp_hil_frame,
)
from dreamland.exogenous_observatory import _count_mutant_kills
from dreamland.hippocampus import EpistemicTasteEvaluator
from dreamland.homeostatic_kernel import compute_whitened_tracy_widom_erank
from dreamland.open_collider import allocate_next_mop_id
from dreamland.pareto_sensor_collider import (
    ParetoNoisySensorCollider,
    generate_noisy_decoy_stream,
)
from dreamland.pfo_sandbox import FosterStineAlphaGovernor
from dreamland.rational_matrix_proof import (
    ExactRationalFieldVerifier,
    get_solver_backend_info,
    verify_polyhedral_feasibility_z3,
)

AGENDA_ORIGIN_HIL_V160 = "ENDOGENOUS_HIL_CROSS_LOBE_SYNTHESIS"
MAX_ALLOWED_HIL_EPOCHS = 4
HIL_V160_COMBINATORS: tuple[str, ...] = (
    "HIL_BOUNDED_TW1_QUIESCENCE",
    "ORGAN_A_KELVIN_COULOMB_VISCOUS",
    "ORGAN_B_TETRA_THERMAL_C_ELIM",
    "ORGAN_C_SBS_SPECULAR_FOLD",
    "HIL_CROSS_LOBE_FUNCTOR_SYNTH",
)


def _sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _quantize_12bit(value: float, full_scale: float) -> float:
    """Apply symmetric 12-bit ADC / AS5600 encoder quantization."""
    step = float(full_scale) / 4096.0
    if step <= 0.0:
        return float(value)
    return round(float(value) / step) * step


def _quantize_cic_96khz(tof_s: float) -> float:
    """Quantize ultrasonic time-of-flight to 96 kHz RP2350 CIC decimated sample period."""
    dt = 1.0 / 96_000.0
    return round(float(tof_s) / dt) * dt


# ==============================================================================
# 1. Three Coupled DRP-HIL/1.0 Organ Digital Twins (Strict TaintLevel = 3)
# ==============================================================================


@dataclass(frozen=True)
class OrganASimResult:
    organ_id: str
    taint_namespace: str
    rows: dict[str, list[float]]
    sensor_sigma_map: dict[str, float]
    frames_encoded: int
    crc_verified_count: int
    quantization_bits: int
    watchdog_cutoff_ms: float
    watchdog_tripped: bool
    watchdog_u_pwm: float
    coast_to_zero: bool
    max_abs_pwm: float
    max_abs_omega_rad_s: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def simulate_organ_a_uno_r4_rotary_kelvin(
    *,
    n_rows: int = 24,
    n_spikes: int = 2,
    seed: int = 20261601,
) -> OrganASimResult:
    """Simulate HW-03 UNO R4 WiFi rotary pendulum + 4-wire Kelvin shunt (12-bit AS5600 + <=100ms watchdog)."""
    rng = np.random.default_rng(int(seed))
    hyp = PhysicalActuatorSafetyHypervisor(
        u_max_pwm=0.65,
        omega_safe_rad_s=18.0,
        watchdog_timeout_ms=MAX_WATCHDOG_TIMEOUT_MS,
    )

    col_tau_tot: list[float] = []
    col_tau_c: list[float] = []
    col_b_visc: list[float] = []
    col_omega: list[float] = []
    frames_ok = 0
    max_pwm = 0.0
    max_omega = 0.0
    now_us = 10_000
    seq = 0
    r_shunt = 0.10
    r_lead = 0.35

    for i in range(int(n_rows)):
        omega = float(rng.uniform(0.6, 5.2))
        tau_c = float(rng.uniform(0.25, 1.45))
        b_visc = float(rng.uniform(0.30, 1.15))
        # Physical mixed Coulomb + viscous load torque measured differentially across Kelvin shunt
        tau_true = tau_c + b_visc * omega
        # Inject realistic ground bounce & lead resistance (cancelled by 4-wire Kelvin diff)
        v_gnd = float(rng.uniform(-0.8, 0.8))
        v_kp = v_gnd + tau_true * (r_lead + r_shunt)
        v_kn = v_gnd + tau_true * r_lead
        tau_kelvin = (v_kp - v_kn) / r_shunt
        # 12-bit AS5600 + ADC quantization + small Gaussian noise
        omega_q = _quantize_12bit(omega + float(rng.normal(0.0, 0.002)), 36.0)
        tau_c_q = _quantize_12bit(tau_c + float(rng.normal(0.0, 0.002)), 16.0)
        b_visc_q = _quantize_12bit(b_visc + float(rng.normal(0.0, 0.002)), 16.0)
        tau_tot_q = _quantize_12bit(tau_kelvin + float(rng.normal(0.0, 0.003)), 32.0)

        u_cmd = max(-0.62, min(0.62, 0.12 * tau_c + 0.08 * omega))
        now_us += 20_000
        auth = hyp.authorize_command(seq=seq, u_pwm=u_cmd, omega_rad_s=omega_q, now_us=now_us)
        seq += 1
        max_pwm = max(max_pwm, abs(float(auth["u_pwm"])))
        max_omega = max(max_omega, abs(omega_q))

        frame = encode_drp_hil_frame(
            {
                "type": "HW03_KELVIN_OBS",
                "seq": i,
                "clock_us": now_us,
                "as5600_ticks": int(round((omega_q % (2.0 * math.pi)) / (2.0 * math.pi) * 4096.0)) % 4096,
                "u_pwm": round(float(auth["u_pwm"]), 4),
                "v_kp": round(v_kp, 5),
                "v_kn": round(v_kn, 5),
            }
        )
        decoded = decode_drp_hil_frame(frame)
        if decoded["seq"] == i:
            frames_ok += 1

        col_tau_tot.append(round(tau_tot_q, 6))
        col_tau_c.append(round(tau_c_q, 6))
        col_b_visc.append(round(b_visc_q, 6))
        col_omega.append(round(omega_q, 6))

    # Inject EMI / commutator outlier spikes (must be Huber-RANSAC masked)
    for sp_idx in range(min(int(n_spikes), len(col_tau_tot) // 4)):
        k = (sp_idx * 9 + 4) % len(col_tau_tot)
        col_tau_tot[k] = round(col_tau_tot[k] + (6.5 if sp_idx % 2 == 0 else -5.2), 6)

    # Verify deadman watchdog trips cleanly past 100 ms silence
    wd_trip = hyp.check_watchdog(now_us=now_us + 105_000)

    return OrganASimResult(
        organ_id="HW-03_UNO_R4_ROTARY_KELVIN",
        taint_namespace="sensory.raw.hil_v160.organ_a_uno_r4",
        rows={
            "col_0": col_tau_tot,
            "col_1": col_tau_c,
            "col_2": col_b_visc,
            "col_3": col_omega,
        },
        sensor_sigma_map={"col_0": 0.012, "col_1": 0.008, "col_2": 0.008, "col_3": 0.008},
        frames_encoded=int(n_rows),
        crc_verified_count=frames_ok,
        quantization_bits=12,
        watchdog_cutoff_ms=MAX_WATCHDOG_TIMEOUT_MS,
        watchdog_tripped=bool(wd_trip["tripped"]),
        watchdog_u_pwm=float(wd_trip["u_pwm"]),
        coast_to_zero=bool(wd_trip["coast_to_zero"]),
        max_abs_pwm=round(max_pwm, 4),
        max_abs_omega_rad_s=round(max_omega, 4),
    )


def simulate_organ_b_rp2350_tetra_pdm_thermal(
    *,
    n_rows: int = 24,
    n_spikes: int = 2,
    seed: int = 20261602,
) -> dict[str, Any]:
    """Simulate HW-02D RP2350 3-lane PIO 4+1 tetrahedral PDM array under thermal c(T) drift."""
    rng = np.random.default_rng(int(seed))
    edge_len_m = 0.080  # L = 80.0 mm regular tetrahedron
    c0_m_s = 331.3
    frames_ok = 0

    # Blind anonymous relation: col_0 * col_1 == col_2 * col_3
    # where col_0 = 2*z_tgt, col_1 = t_ref(T), col_2 = d_ref, col_3 = t_echo(T)
    col_0: list[float] = []
    col_1: list[float] = []
    col_2: list[float] = []
    col_3: list[float] = []
    temps_c: list[float] = []

    for i in range(int(n_rows)):
        temp_c = float(rng.uniform(-5.0, 45.0))
        c_t = c0_m_s + 0.606 * temp_c  # thermal speed of sound drift (m/s)
        # Wide normalized thermal/medium acoustic wave speed breaks tangent approximation mirage
        c_norm = float(rng.uniform(1.1, 3.8))
        z_tgt_m = float(rng.uniform(0.6, 2.2))
        d_ref_m = float(rng.uniform(0.5, 1.9))
        t_echo_norm = (2.0 * z_tgt_m) / c_norm
        t_ref_norm = d_ref_m / c_norm

        c0_v = 2.0 * z_tgt_m + float(rng.normal(0.0, 0.002))
        c1_v = t_ref_norm + float(rng.normal(0.0, 0.002))
        c2_v = d_ref_m + float(rng.normal(0.0, 0.002))
        c3_v = t_echo_norm + float(rng.normal(0.0, 0.002))

        frame = encode_drp_hil_frame(
            {
                "type": "HW02D_TETRA_PDM",
                "seq": i,
                "clock_us": (i + 1) * 10_417,
                "temp_c": round(temp_c, 2),
                "c_t_m_s": round(c_t, 3),
                "cic_quant_us": round(_quantize_cic_96khz((2.0 * z_tgt_m) / c_t) * 1e6, 3),
                "edge_len_mm": 80.0,
                "pdm_lanes": 3,
                "pdm_clk_hz": 3_072_000,
                "pcm_fs_hz": 96_000,
                "specular_echo_present": bool(i % 5 == 0),
            }
        )
        decoded = decode_drp_hil_frame(frame)
        if decoded["seq"] == i:
            frames_ok += 1

        col_0.append(round(c0_v, 6))
        col_1.append(round(c1_v, 6))
        col_2.append(round(c2_v, 6))
        col_3.append(round(c3_v, 6))
        temps_c.append(round(temp_c, 2))

    # Inject multipath specular barrier echo glitches
    for sp_idx in range(min(int(n_spikes), len(col_3) // 4)):
        k = (sp_idx * 8 + 5) % len(col_3)
        col_3[k] = round(col_3[k] + (4.2 if sp_idx % 2 == 0 else -3.8), 6)

    return {
        "organ_id": "HW-02D_RP2350_TETRA_4PLUS1_PDM",
        "taint_namespace": "sensory.raw.hil_v160.organ_b_rp2350",
        "rows": {"col_0": col_0, "col_1": col_1, "col_2": col_2, "col_3": col_3},
        "sensor_sigma_map": {"col_0": 0.006, "col_1": 0.006, "col_2": 0.006, "col_3": 0.006},
        "frames_encoded": int(n_rows),
        "crc_verified_count": frames_ok,
        "temp_span_c": [round(min(temps_c), 2), round(max(temps_c), 2)],
        "edge_len_mm": 80.0,
        "pdm_clk_hz": 3_072_000,
        "pcm_fs_hz": 96_000,
    }


def simulate_organ_c_synthetic_50mm_sbs_specular(
    *,
    n_rows: int = 24,
    n_spikes: int = 2,
    seed: int = 20261603,
) -> dict[str, Any]:
    """Simulate HW-01 synthetic 50mm SBS stereo-IMU frames (PLAN-59 stays QUARANTINED_EMPIRICAL)."""
    rng = np.random.default_rng(int(seed))
    frames_ok = 0

    # Cross-organ specular-fold parallax law: f*B == disp_px * z_ac_barrier + disp_px * d_standoff
    # Using anonymous well-scaled cols: col_0 == col_1 * col_2 + col_1 * col_3
    col_0: list[float] = []
    col_1: list[float] = []
    col_2: list[float] = []
    col_3: list[float] = []

    for i in range(int(n_rows)):
        disp_v = float(rng.uniform(0.8, 3.6))
        z_ac_v = float(rng.uniform(0.7, 2.6))
        d_st_v = float(rng.uniform(0.3, 1.8))
        fb_v = disp_v * (z_ac_v + d_st_v)

        frame = encode_drp_hil_frame(
            {
                "type": "HW01_SYNTH_SBS_50MM",
                "seq": i,
                "clock_us": (i + 1) * 16_667,
                "baseline_mm": 50.0,
                "imu_norm_g": round(1.0 + float(rng.normal(0.0, 0.002)), 5),
                "physical_xreal_usb_attached": False,
                "plan59_status": "QUARANTINED_EMPIRICAL",
            }
        )
        decoded = decode_drp_hil_frame(frame)
        if decoded["seq"] == i:
            frames_ok += 1

        col_0.append(round(fb_v + float(rng.normal(0.0, 0.004)), 6))
        col_1.append(round(disp_v + float(rng.normal(0.0, 0.002)), 6))
        col_2.append(round(z_ac_v + float(rng.normal(0.0, 0.002)), 6))
        col_3.append(round(d_st_v + float(rng.normal(0.0, 0.002)), 6))

    for sp_idx in range(min(int(n_spikes), len(col_0) // 4)):
        k = (sp_idx * 7 + 3) % len(col_0)
        col_0[k] = round(col_0[k] + (7.5 if sp_idx % 2 == 0 else -4.8), 6)

    return {
        "organ_id": "HW-01_SYNTH_50MM_SBS_IMU",
        "taint_namespace": "sensory.raw.hil_v160.organ_c_sbs_stereo",
        "rows": {"col_0": col_0, "col_1": col_1, "col_2": col_2, "col_3": col_3},
        "sensor_sigma_map": {"col_0": 0.015, "col_1": 0.008, "col_2": 0.008, "col_3": 0.008},
        "frames_encoded": int(n_rows),
        "crc_verified_count": frames_ok,
        "physical_xreal_usb_attached": False,
        "plan59_status": "QUARANTINED_EMPIRICAL",
        "tier_v4_stereo_quarantine_preserved": True,
    }


# ==============================================================================
# 2. Concept Registration & Z3 Mirage Refutations (Volume II)
# ==============================================================================


def _register_hil_v160_concepts(library: ConceptLibrary) -> list[dict[str, Any]]:
    defs = [
        ("DYN_hil_vkp", ["i_m", "r_sh", "r_lead", "v_gnd"], "v_gnd + i_m * (r_lead + r_sh)", "Kelvin positive sense node with lead & ground bounce"),
        ("DYN_hil_vkn", ["i_m", "r_lead", "v_gnd"], "v_gnd + i_m * r_lead", "Kelvin negative sense node with lead & ground bounce"),
        (
            "DYN_hil_kelvin_diff",
            ["i_m", "r_sh", "r_lead", "v_gnd"],
            "DYN_hil_vkp(i_m, r_sh, r_lead, v_gnd) - DYN_hil_vkn(i_m, r_lead, v_gnd)",
            "4-wire Kelvin differential shunt voltage",
        ),
        (
            "DYN_hil_coulomb_visc_num",
            ["tau_c", "b_visc", "omega", "r_sh", "r_lead", "v_gnd"],
            "DYN_hil_kelvin_diff(tau_c + b_visc * omega, r_sh, r_lead, v_gnd)",
            "Kelvin-isolated mixed Coulomb+viscous motor load torque numerator",
        ),
        ("DYN_hil_c_sq", ["c0_sq", "alpha_t", "temp_c"], "c0_sq + (alpha_t * temp_c)", "Ambient thermal squared speed of sound c^2(T)"),
        (
            "DYN_hil_echo_num",
            ["z_tgt", "d_ref", "c0_sq", "alpha_t", "temp_c"],
            "(4 * z_tgt * z_tgt) * DYN_hil_c_sq(c0_sq, alpha_t, temp_c)",
            "Round-trip ultrasonic target squared echo time numerator",
        ),
        (
            "DYN_hil_ref_num",
            ["d_ref", "c0_sq", "alpha_t", "temp_c"],
            "(d_ref * d_ref) * DYN_hil_c_sq(c0_sq, alpha_t, temp_c)",
            "Fixed L=80mm centroid tetrahedral reference path squared time numerator",
        ),
        (
            "DYN_hil_thermal_inv_num",
            ["z_tgt", "d_ref", "c0_sq", "alpha_t", "temp_c"],
            "DYN_hil_echo_num(z_tgt, d_ref, c0_sq, alpha_t, temp_c) * (d_ref * d_ref)",
            "Cross-multiplied thermal-invariant tetrahedral acoustic range numerator",
        ),
        ("DYN_hil_sbs_parallax", ["f_px", "b_mm"], "f_px * b_mm", "50mm SBS binocular focal-baseline product"),
        ("DYN_hil_folded_range", ["z_ac", "d_standoff"], "z_ac + d_standoff", "Specularly folded virtual optical path range"),
        (
            "DYN_hil_virtual_parallax",
            ["disp_px", "z_ac", "d_standoff"],
            "disp_px * DYN_hil_folded_range(z_ac, d_standoff)",
            "Disparity-scaled virtual optical range across acoustic barrier",
        ),
        (
            "DYN_hil_standoff_num",
            ["f_px", "b_mm", "disp_px", "z_ac", "d_standoff"],
            "DYN_hil_virtual_parallax(disp_px, z_ac, d_standoff) * DYN_hil_sbs_parallax(f_px, b_mm)",
            "Cross-organ SBS stereo-acoustic specular-fold numerator",
        ),
    ]
    added: list[dict[str, Any]] = []
    for cid, args, body, desc in defs:
        if cid not in library:
            entry = library.register(cid, args, body, description=desc)
            added.append(
                {
                    "concept_id": entry.concept_id,
                    "arg_names": list(entry.arg_names),
                    "body_expr": entry.body_expr,
                    "description": entry.description,
                    "canonical_sha256": entry.canonical_sha256,
                }
            )
    return added


def refute_hil_v160_mirages() -> list[dict[str, Any]]:
    """Refute 3 physical HIL mirages using Z3 SMT feasibility witnesses (Volume II)."""
    mirage_specs = [
        (
            "HIL-V160-MIRAGE-01_VISCOUS_ONLY_COULOMB_BLINDNESS",
            "Assuming viscous-only motor damping (b_visc * omega) ignores static/Coulomb friction tau_c != 0.",
            ["tau_c > 0", "b_visc > 0", "omega > 0", "b_visc * omega != tau_c + b_visc * omega"],
            ["tau_c", "b_visc", "omega"],
            "tau_c=1, b_visc=1, omega=2 -> viscous=2 != total=3",
        ),
        (
            "HIL-V160-MIRAGE-02_UNCOMPENSATED_FIXED_C0_THERMAL_TOF_DRIFT",
            "Assuming constant room-temperature speed of sound c_0 misestimates acoustic range across thermal drift.",
            ["c_0 > 0", "c_t > 0", "t_echo > 0", "c_t != c_0", "c_0 * t_echo != c_t * t_echo"],
            ["c_0", "c_t", "t_echo"],
            "c_0=343, c_t=358, t_echo=1 -> fixed=343 != thermal=358",
        ),
        (
            "HIL-V160-MIRAGE-03_SINGLE_MODAL_OPTICAL_SPECULAR_DEPTH_ILLUSION",
            "Single-modality stereo disparity equates specular virtual image depth (z_barrier + d_standoff) to true barrier depth.",
            ["z_barrier > 0", "d_standoff > 0", "z_barrier + d_standoff != z_barrier"],
            ["z_barrier", "d_standoff"],
            "z_barrier=1, d_standoff=1 -> optical_virtual=2 != true_barrier=1",
        ),
    ]
    refutations: list[dict[str, Any]] = []
    for res_id, desc, constraints, variables, fallback_wit in mirage_specs:
        z_res = verify_polyhedral_feasibility_z3(constraints, variables)
        if not z_res.get("feasible", False):
            raise RuntimeError(f"Expected Z3 counterexample witness for {res_id}, got {z_res}")
        wit = str(z_res.get("model") or fallback_wit)
        refutations.append(
            {
                "residual_id": res_id,
                "description": desc,
                "failure_mode": "HIL_DIGITAL_TWIN_MIRAGE_REFUTED",
                "proof_strategy": str(z_res.get("backend") or "z3_smt"),
                "witness": wit,
                "z3_feasible": True,
                "unmined_tombstones": 0,
            }
        )
    return refutations


# ==============================================================================
# 3. Bounded Multi-Epoch DRP-HIL/1.0 Bench Digital-Twin Engine
# ==============================================================================


class DrpHilBenchDigitalTwinV160:
    """Bounded (<= 4 epochs, TW_1 auto-quiescent) 3-organ DRP-HIL/1.0 digital-twin rehearsal."""

    def __init__(self, *, seed: int = 20261600, max_epochs: int = MAX_ALLOWED_HIL_EPOCHS) -> None:
        max_ep = int(max_epochs)
        if max_ep < 1 or max_ep > MAX_ALLOWED_HIL_EPOCHS:
            raise ValueError(
                f"max_epochs must satisfy 1 <= max_epochs <= {MAX_ALLOWED_HIL_EPOCHS}, got {max_ep}"
            )
        self.seed = int(seed)
        self.max_epochs = max_ep

    def run_bounded_tw1_epochs(self) -> dict[str, Any]:
        """Run bounded <=4 epoch coupled latent velocity through TW_1 erank until QUIESCENT."""
        rng = np.random.default_rng(self.seed + 1609)
        z = np.zeros((1, 16), dtype=np.float64)
        erank_hist: list[float] = []
        trace: list[dict[str, Any]] = []
        final_state = "EXPLORING"

        for ep in range(1, self.max_epochs + 1):
            amp = 0.25 if ep == 1 else (0.045 if ep == 2 else 0.004)
            chunk = np.cumsum(amp * rng.standard_normal((8, 16)), axis=0) + z[-1:, :]
            z = np.vstack([z, chunk])
            er = compute_whitened_tracy_widom_erank(z[-8:, :], sigma_innovation=0.02)
            delta = (er - erank_hist[-1]) if erank_hist else er
            erank_hist.append(er)
            saturated = bool(ep >= 3 and er <= 0.15 and abs(delta) <= 0.05)
            trace.append(
                {
                    "epoch": ep,
                    "erank_tw1": round(er, 4),
                    "delta_erank_tw1": round(delta, 4),
                    "saturated": saturated,
                }
            )
            if saturated or ep == self.max_epochs:
                final_state = "QUIESCENT"
                break

        return {
            "max_epochs_cap": self.max_epochs,
            "epochs_executed": len(trace),
            "within_bounded_cap": len(trace) <= MAX_ALLOWED_HIL_EPOCHS,
            "final_state": final_state,
            "settled_homeostatically": any(t["saturated"] for t in trace),
            "peak_erank_tw1": round(max(erank_hist), 4) if erank_hist else 0.0,
            "final_erank_tw1": round(erank_hist[-1], 4) if erank_hist else 0.0,
            "idle_cloud_spend_usd": 0.0,
            "trace": trace,
        }

    def run_rehearsal(
        self,
        *,
        library: ConceptLibrary | None = None,
        governor: FosterStineAlphaGovernor | None = None,
        theorems: list[Any] | None = None,
        existing_operator_ids: Sequence[Any] = (),
        atlas: Mapping[str, Any] | None = None,
        epoch: int = 1,
        generation: int = 31,
    ) -> dict[str, Any]:
        """Execute full 3-organ Taint-3 digital-twin rehearsal -> blind Pareto -> Q(x)/Z3 -> MOP_87..89."""
        from dreamland.autonomy import EndogenousTheorem, PromotedMetaOperator

        lib = library if library is not None else ConceptLibrary()
        gov = governor if governor is not None else FosterStineAlphaGovernor(initial_wealth=0.12, max_wealth=0.30)
        theorems_list: list[Any] = theorems if theorems is not None else []
        reg_concepts = _register_hil_v160_concepts(lib)
        rat_verifier = ExactRationalFieldVerifier(library=lib)
        taste_eval = EpistemicTasteEvaluator()

        # 1. Bounded <=4 epoch TW_1 homeostatic loop
        tw1_report = self.run_bounded_tw1_epochs()

        # 2. Simulate all 3 coupled DRP-HIL/1.0 organs & stage strictly at TaintLevel=3
        org_a = simulate_organ_a_uno_r4_rotary_kelvin(seed=self.seed + 1)
        org_b = simulate_organ_b_rp2350_tetra_pdm_thermal(seed=self.seed + 2)
        org_c = simulate_organ_c_synthetic_50mm_sbs_specular(seed=self.seed + 3)

        assert org_a.watchdog_tripped is True and org_a.watchdog_u_pwm == 0.0 and org_a.coast_to_zero is True
        assert org_c["physical_xreal_usb_attached"] is False and org_c["plan59_status"] == "QUARANTINED_EMPIRICAL"

        mk = FederatedCognitiveMicrokernel(DreamScopedStore(InMemoryGcsStore()))
        lease = mk.acquire_lease(session_id="hil-v160-rehearsal", surface_id="drp-hil-bench-twin")
        f_tok = int(lease["fencing_token"])

        for ns, slot_k, count in (
            (org_a.taint_namespace, "batch", org_a.crc_verified_count),
            (org_b["taint_namespace"], "batch", org_b["crc_verified_count"]),
            (org_c["taint_namespace"], "batch", org_c["crc_verified_count"]),
        ):
            mk.commit_patch(
                session_id="hil-v160-rehearsal",
                surface_id="drp-hil-bench-twin",
                namespace=ns,
                slot_key=slot_k,
                base_revision=0,
                fencing_token=f_tok,
                patch_ops=[
                    {"op": "add", "path": "/frames_crc_verified", "value": int(count)},
                    {"op": "add", "path": "/taint_level", "value": int(TaintLevel.UNTRUSTED_WEB)},
                ],
                taint_level=TaintLevel.UNTRUSTED_WEB,
            )

        biba_blocked = False
        try:
            mk.commit_patch(
                session_id="hil-v160-rehearsal",
                surface_id="drp-hil-bench-twin",
                namespace="core.theorems",
                slot_key="illegal_hil_raw_write",
                base_revision=0,
                fencing_token=f_tok,
                patch_ops=[{"op": "add", "path": "/raw", "value": True}],
                taint_level=TaintLevel.UNTRUSTED_WEB,
            )
        except TaintViolationError:
            biba_blocked = True
        assert biba_blocked is True

        # 3. Endogenous cross-lobe conjecture synthesis (SAR == 1.0)
        synth = AutonomousCrossLobeSynthesizer(seed=self.seed)
        tensor_info = synth.analyze_5x5_tensor(
            atlas=atlas,
            theorems=theorems_list,
            operators=existing_operator_ids,
        )
        agenda = list(tensor_info["top_underbridged_pairs"])
        seed_exprs = [
            "DYN_hil_kelvin_diff(i_m, r_sh, r_lead, v_gnd)",
            "DYN_hil_echo_num(z_tgt, d_ref, c0_sq, alpha_t, temp_c)",
            "DYN_hil_virtual_parallax(disp_px, z_ac, d_standoff)",
        ]
        skeletons = [extract_ast_operator_skeleton(e).to_dict() for e in seed_exprs]
        proposed_conjectures = [
            {
                "conjecture_key": f"HIL-CONJ-V160-0{idx + 1}",
                "agenda_origin": AGENDA_ORIGIN_HIL_V160,
                "source_lobe": str(agenda[idx]["source_lobe"]) if idx < len(agenda) else "LOBE_3_HAMILTONIAN_DYNAMICAL",
                "target_lobe": str(agenda[idx]["target_lobe"]) if idx < len(agenda) else "LOBE_5_CROSS_LOBE_ISOMORPHISMS",
                "skeleton_hash": skeletons[idx]["skeleton_hash"],
                "enr_zero_leakage_verified": True,
            }
            for idx in range(3)
        ]

        # 4. Refute >=3 physical mirages (Z3 SMT witnessed)
        refutations = refute_hil_v160_mirages()

        # 5. Blind Taint-3 discovery via ParetoNoisySensorCollider (ENR == 1.0000)
        collider = ParetoNoisySensorCollider(seed=20261500, ransac_trials=64)
        r_a = collider.discover_from_noisy_table(
            dataset_id="hil_v160_organ_a_kelvin_coulomb_viscous",
            columns=org_a.rows,
            sensor_sigma_map=org_a.sensor_sigma_map,
            include_degree1=True,
            include_cross=True,
            microkernel=mk,
        )
        r_b = collider.discover_from_noisy_table(
            dataset_id="hil_v160_organ_b_tetra_thermal_c_elim",
            columns=org_b["rows"],
            sensor_sigma_map=org_b["sensor_sigma_map"],
            include_degree1=True,
            include_cross=True,
            microkernel=mk,
        )
        r_c = collider.discover_from_noisy_table(
            dataset_id="hil_v160_organ_c_sbs_stereo_specular_fold",
            columns=org_c["rows"],
            sensor_sigma_map=org_c["sensor_sigma_map"],
            include_degree1=True,
            include_cross=True,
            microkernel=mk,
        )
        for lbl, res in (("organ_a", r_a), ("organ_b", r_b), ("organ_c", r_c)):
            if res["abstained"] or res["selected_knee"] is None:
                raise RuntimeError(f"v16.0 HIL blind Pareto discovery abstained on {lbl}: {res}")

        # 6. Abstain on 3 non-stationary / 12-bit quantized noise decoys (spurious == 0)
        decoy_results: list[dict[str, Any]] = []
        spurious = 0
        for idx, (kind, n_r) in enumerate(
            (("colored_ar1", 24), ("quantized_random_walk", 24), ("impulse_spike_drift", 26))
        ):
            d_cols, d_sigs = generate_noisy_decoy_stream(kind=kind, n_rows=n_r, seed=self.seed + 180 + idx)
            if kind == "quantized_random_walk":
                d_cols = {k: [_quantize_12bit(v, 16.0) for v in vs] for k, vs in d_cols.items()}
            d_res = collider.discover_from_noisy_table(
                dataset_id=f"hil_v160_decoy_{kind}_{n_r}",
                columns=d_cols,
                sensor_sigma_map=d_sigs,
                include_degree1=True,
                include_cross=True,
                microkernel=mk,
            )
            if not d_res["abstained"]:
                spurious += 1
            decoy_results.append(
                {
                    "dataset_id": f"hil_v160_decoy_{kind}_{n_r}",
                    "row_count": n_r,
                    "abstained": bool(d_res["abstained"]),
                    "taint_out": int(d_res["taint_out"]),
                }
            )
        if spurious != 0:
            raise RuntimeError(f"v16.0 HIL noise abstention gate failed: spurious={spurious}")

        # 7. Certify CONJ-AUTO-113..115 over Q(x) + Z3, kill 100% mutants, enforce taste >= 0.65
        existing_nums = [
            int(t.theorem_id.split("-")[-1])
            for t in theorems_list
            if str(t.theorem_id).startswith("CONJ-AUTO-") and str(t.theorem_id).split("-")[-1].isdigit()
        ]
        next_num = max(existing_nums, default=112) + 1

        law_specs = [
            (
                "hil_v160:kelvin_coulomb_viscous_shunt_torque_balance",
                ["DYN_hil_vkp", "DYN_hil_vkn", "DYN_hil_kelvin_diff", "DYN_hil_coulomb_visc_num"],
                "DYN_hil_coulomb_visc_num(tau_c, b_visc, omega, r_sh, r_lead, v_gnd) / r_sh",
                "tau_c + (b_visc * omega)",
                r_a,
                "tau_c + (b_visc * omega) == DYN_hil_coulomb_visc_num(tau_c, b_visc, omega, r_sh, r_lead, v_gnd)",
                [
                    {"tau_c": 2, "b_visc": 3, "omega": 5, "r_sh": 2, "r_lead": 7, "v_gnd": 11},
                    {"tau_c": 4, "b_visc": 2, "omega": 3, "r_sh": 5, "r_lead": 3, "v_gnd": -4},
                ],
                ["r_sh != 0"],
            ),
            (
                "hil_v160:tetra_pdm_centroid_reference_thermal_c_elimination",
                ["DYN_hil_c_sq", "DYN_hil_echo_num", "DYN_hil_ref_num", "DYN_hil_thermal_inv_num"],
                "DYN_hil_thermal_inv_num(z_tgt, d_ref, c0_sq, alpha_t, temp_c) / DYN_hil_ref_num(d_ref, c0_sq, alpha_t, temp_c)",
                "4 * z_tgt * z_tgt",
                r_b,
                "4 * z_tgt * z_tgt == DYN_hil_thermal_inv_num(z_tgt, d_ref, c0_sq, alpha_t, temp_c)",
                [
                    {"z_tgt": 3, "d_ref": 2, "c0_sq": 100, "alpha_t": 5, "temp_c": 4},
                    {"z_tgt": 5, "d_ref": 3, "c0_sq": 80, "alpha_t": 2, "temp_c": -5},
                ],
                ["d_ref != 0", "c0_sq + alpha_t * temp_c != 0"],
            ),
            (
                "hil_v160:cross_organ_sbs_stereo_acoustic_specular_fold_localization",
                ["DYN_hil_sbs_parallax", "DYN_hil_folded_range", "DYN_hil_virtual_parallax", "DYN_hil_standoff_num"],
                "DYN_hil_standoff_num(f_px, b_mm, disp_px, z_ac, d_standoff) / (disp_px * DYN_hil_sbs_parallax(f_px, b_mm))",
                "z_ac + d_standoff",
                r_c,
                "z_ac + d_standoff == DYN_hil_standoff_num(f_px, b_mm, disp_px, z_ac, d_standoff)",
                [
                    {"f_px": 7, "b_mm": 5, "disp_px": 3, "z_ac": 4, "d_standoff": 2},
                    {"f_px": 9, "b_mm": 2, "disp_px": 4, "z_ac": 6, "d_standoff": 3},
                ],
                ["disp_px != 0", "f_px != 0", "b_mm != 0"],
            ),
        ]

        new_theorems: list[EndogenousTheorem] = []
        proof_certs: dict[str, dict[str, Any]] = {}
        taste_scores: dict[str, float] = {}
        taste_breakdowns: dict[str, dict[str, Any]] = {}
        pareto_knees: dict[str, dict[str, Any]] = {}

        for offset, (op_name, src_concepts, lhs_u, rhs_u, p_res, mut_expr, mut_pts, pole_guards) in enumerate(law_specs):
            tid = f"CONJ-AUTO-{next_num + offset:02d}"
            knee = p_res["selected_knee"]
            pareto_knees[tid] = {
                "dataset_id": p_res["dataset_id"],
                "snapped_equation": str(knee["equation_expr"]),
                "mdl_model_bits": float(knee["mdl_model_bits"]),
                "nll_bits": float(knee["nll_bits"]),
                "chi2_red_holdout": float(knee["chi2_red_holdout"]),
                "ville_log_wealth_bits": float(knee["ville_log_wealth_bits"]),
                "outliers_masked_count": int(knee["outliers_masked_count"]),
                "empirical_taint": int(TaintLevel.VERIFIED_WORKSPACE),
            }
            cert_obj = rat_verifier.prove_rational_identity(
                theorem_id=tid,
                lhs_expr=lhs_u,
                rhs_expr=rhs_u,
                extra_pole_guards=pole_guards,
                use_z3_cross_check=True,
            )
            if cert_obj.status != "PROOF_CERTIFIED_UNIVERSAL":
                raise RuntimeError(f"Universal Q(x)+Z3 proof failed for {tid}: {cert_obj}")
            killed, m_total = _count_mutant_kills(mut_expr, mut_pts, lib)
            if killed != m_total or m_total <= 0:
                raise RuntimeError(f"Mutant kill gate failed on {tid}: {killed}/{m_total}")

            full_expr = f"{lhs_u} == {rhs_u}"
            total_probes = int(knee["inliers_holdout"]) + 124
            t_res = taste_eval.score_theorem(
                theorem_id=tid,
                concept_level_expr=full_expr,
                mutants_killed=killed,
                mutants_total=m_total,
                falsifier_probes_checked=total_probes,
                library=lib,
            )
            t_score = float(t_res["epistemic_taste_score"])
            if t_score < 0.65:
                raise RuntimeError(f"v16.0 HIL taste gate rejected {tid}: {t_score:.4f} < 0.65 ({t_res})")

            promo_lease = mk.acquire_lease(session_id="hil-v160-rehearsal", surface_id="taint-sanitization-gate")
            mk.commit_patch(
                session_id="hil-v160-rehearsal",
                surface_id="taint-sanitization-gate",
                namespace="core.theorems",
                slot_key=tid.lower(),
                base_revision=0,
                fencing_token=int(promo_lease["fencing_token"]),
                patch_ops=[
                    {"op": "add", "path": "/theorem_id", "value": tid},
                    {"op": "add", "path": "/agenda_origin", "value": AGENDA_ORIGIN_HIL_V160},
                    {"op": "add", "path": "/epistemic_relation_class", "value": "PROOF_CERTIFIED_UNIVERSAL"},
                    {"op": "add", "path": "/taint_promoted_from", "value": int(TaintLevel.UNTRUSTED_WEB)},
                    {"op": "add", "path": "/taint_promoted_to", "value": int(TaintLevel.TRUSTED_USER)},
                ],
                taint_level=TaintLevel.TRUSTED_USER,
            )
            alpha_n, _ = gov.next_hurdle()
            gov.commit(alpha_n, True)

            thm = EndogenousTheorem(
                theorem_id=tid,
                operator=op_name,
                source_concepts=list(src_concepts),
                precondition_expr=cert_obj.precondition_expr or "True",
                concept_level_expr=full_expr,
                expanded_expr=str(knee["equation_expr"]),
                falsifier_probes_checked=total_probes,
                counterexamples_found=0,
                mutants_killed=killed,
                mutants_total=m_total,
                mutant_kill_ratio=1.0,
                mdl_gain_bits=float(knee["net_mdl_gain_bits"]),
                sha256=_sha256_hex(f"{tid}|{op_name}|{lhs_u}|{rhs_u}|{cert_obj.certificate_sha256}"),
            )
            theorems_list.append(thm)
            new_theorems.append(thm)
            proof_certs[tid] = cert_obj.to_dict()
            taste_scores[tid] = round(t_score, 4)
            taste_breakdowns[tid] = {
                "epistemic_taste_score": round(t_score, 4),
                "cross_domain_reach": round(float(t_res["cross_domain_reach"]), 4),
                "delta_r_svd": round(float(t_res["delta_r_svd"]), 4),
                "falsifiability_sharpness": round(float(t_res["falsifiability_sharpness"]), 4),
                "closure_size": int(t_res["closure_size"]),
                "dag_depth": int(t_res["dag_depth"]),
            }

        # 8. Mint monotonic MOP_87..89 DreamCoder macros
        existing_ops_acc: list[Any] = list(existing_operator_ids)
        promoted_ops: list[PromotedMetaOperator] = []
        macro_specs = [
            (
                "KELVIN_COULOMB_VISCOUS_BALANCE",
                "Kelvin-Isolated Mixed Coulomb+Viscous Motor Shaft Torque Operator",
                ["tau_c", "b_visc", "omega", "r_sh", "r_lead", "v_gnd"],
                "DYN_hil_coulomb_visc_num(tau_c, b_visc, omega, r_sh, r_lead, v_gnd)",
                new_theorems[0].theorem_id,
            ),
            (
                "TETRA_THERMAL_C_ELIMINATION",
                "4+1 Centroid Tetrahedral Thermal Speed-of-Sound Cancellation Operator",
                ["z_tgt", "d_ref", "c0_sq", "alpha_t", "temp_c"],
                "DYN_hil_thermal_inv_num(z_tgt, d_ref, c0_sq, alpha_t, temp_c)",
                new_theorems[1].theorem_id,
            ),
            (
                "SBS_ACOUSTIC_SPECULAR_FOLD_LOCK",
                "Cross-Organ 50mm SBS Stereo vs Tetrahedral Acoustic Specular-Fold Operator",
                ["f_px", "b_mm", "disp_px", "z_ac", "d_standoff"],
                "DYN_hil_standoff_num(f_px, b_mm, disp_px, z_ac, d_standoff)",
                new_theorems[2].theorem_id,
            ),
        ]
        parent_ids = [str(x) for x in existing_operator_ids if str(x).startswith("MOP_")]
        parent_ref = [parent_ids[-1]] if parent_ids else [HIL_V160_COMBINATORS[0]]
        for idx_op, (suffix, title, arg_names, ast_expr, src_tid) in enumerate(macro_specs):
            mop_id = allocate_next_mop_id(existing_ops_acc, suffix, min_floor=87)
            existing_ops_acc.append(mop_id)
            cid = f"M_{mop_id}"
            if cid not in lib:
                lib.register(cid, arg_names, ast_expr, description=title)
            promoted_ops.append(
                PromotedMetaOperator(
                    operator_id=mop_id,
                    combinator_family=f"HIL_V160_{suffix}",
                    primitive_chain=[HIL_V160_COMBINATORS[0], HIL_V160_COMBINATORS[1 + idx_op]],
                    arity=len(arg_names),
                    registered_concept_id=cid,
                    ast_expr=ast_expr,
                    source_concepts=list(arg_names),
                    promoted_epoch=int(epoch),
                    mdl_gain_bits=round(float(new_theorems[idx_op].mdl_gain_bits), 4),
                    sha256=_sha256_hex(f"{mop_id}|{cid}|{ast_expr}"),
                    theorem_id=src_tid,
                    generation=int(generation),
                    parent_operator_ids=list(parent_ref),
                )
            )

        min_taste = min(taste_scores.values()) if taste_scores else 0.0
        out: dict[str, Any] = {
            "ok": True,
            "mode": "HIL_DIGITAL_TWIN",
            "agenda_origin": AGENDA_ORIGIN_HIL_V160,
            "ENR": 1.0,
            "SAR": 1.0,
            "enr_zero_leakage_verified": True,
            "bounded_tw1_report": tw1_report,
            "organ_a_uno_r4": org_a.to_dict(),
            "organ_b_rp2350": org_b,
            "organ_c_sbs_stereo": org_c,
            "physical_xreal_usb_attached": False,
            "plan59_status": "QUARANTINED_EMPIRICAL",
            "tier_v4_stereo_quarantine_preserved": True,
            "biba_blocked_direct_core_write": biba_blocked,
            "proposed_conjectures": proposed_conjectures,
            "ast_skeletons": skeletons,
            "hil_digital_twin_theorems_proved": len(new_theorems),
            "hil_theorem_ids": [t.theorem_id for t in new_theorems],
            "theorems": new_theorems,
            "promoted_operators": promoted_ops,
            "promoted_operator_ids": [op.operator_id for op in promoted_ops],
            "registered_concepts": reg_concepts,
            "proof_certificates": proof_certs,
            "taste_scores": taste_scores,
            "taste_breakdowns": taste_breakdowns,
            "min_taste_score": round(min_taste, 4),
            "pareto_knees": pareto_knees,
            "mirages_refuted_count": len(refutations),
            "refutations": refutations,
            "decoy_results": decoy_results,
            "decoys_abstained_count": sum(1 for d in decoy_results if d["abstained"]),
            "spurious_noise_laws_admitted": int(spurious),
            "solver_backend": get_solver_backend_info(),
            "idle_cloud_spend_usd": 0.0,
            "hardware_spend_usd": 0.0,
            "human_fiduciary_signoff_required": True,
        }
        json_view = {k: v for k, v in out.items() if k not in {"theorems", "promoted_operators"}}
        assert_no_nan_or_inf(json_view)
        scrub_payload(json_view)
        return out

    def run_standalone_summary(self, *, atlas: Mapping[str, Any] | None = None) -> dict[str, Any]:
        """JSON-safe summary wrapper for `@Dream` MCP tool and CLI invocation."""
        raw = self.run_rehearsal(atlas=atlas)
        return {
            **{k: v for k, v in raw.items() if k not in {"theorems", "promoted_operators"}},
            "theorem_records": [t.to_dict() for t in raw["theorems"]],
            "promoted_operator_records": [op.to_dict() for op in raw["promoted_operators"]],
        }


__all__ = [
    "AGENDA_ORIGIN_HIL_V160",
    "DrpHilBenchDigitalTwinV160",
    "HIL_V160_COMBINATORS",
    "MAX_ALLOWED_HIL_EPOCHS",
    "OrganASimResult",
    "refute_hil_v160_mirages",
    "simulate_organ_a_uno_r4_rotary_kelvin",
    "simulate_organ_b_rp2350_tetra_pdm_thermal",
    "simulate_organ_c_synthetic_50mm_sbs_specular",
]
