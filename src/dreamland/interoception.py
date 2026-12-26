"""Embodied silicon interoception, autonomic cortical expansion, and coherent field transducer gate."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any, Mapping, Sequence

import numpy as np


@dataclass(frozen=True)
class InteroceptiveVector:
    """Four-channel physical and cognitive interoceptive telemetry snapshot."""

    tick: int
    t_die_k: float
    v_droop_mv: float
    timing_slack_ratio: float
    nociceptive_stress: float
    sync_uncertainty_us: float
    phase_proprioception: float
    active_writes: int
    d_in: int
    d_core: int
    nullspace_capacity: int
    kappa_perp: float
    epistemic_flip_acuity: float

    def to_dict(self) -> dict[str, Any]:
        raw = asdict(self)
        return {
            "tick": int(raw["tick"]),
            "t_die_k": round(float(raw["t_die_k"]), 4),
            "v_droop_mv": round(float(raw["v_droop_mv"]), 4),
            "timing_slack_ratio": round(float(raw["timing_slack_ratio"]), 6),
            "nociceptive_stress": round(float(raw["nociceptive_stress"]), 6),
            "sync_uncertainty_us": round(float(raw["sync_uncertainty_us"]), 6),
            "phase_proprioception": round(float(raw["phase_proprioception"]), 6),
            "active_writes": int(raw["active_writes"]),
            "d_in": int(raw["d_in"]),
            "d_core": int(raw["d_core"]),
            "nullspace_capacity": int(raw["nullspace_capacity"]),
            "kappa_perp": round(float(raw["kappa_perp"]), 6),
            "epistemic_flip_acuity": round(float(raw["epistemic_flip_acuity"]), 6),
        }


class SiliconInteroceptor:
    """Monitors thermal/droop nociception, phase proprioception, null-space load, and flip acuity."""

    def __init__(
        self,
        *,
        d_in: int = 32,
        d_core: int = 12,
        saturation_threshold: float = 0.85,
        t_ambient_k: float = 308.0,
        t_ref_k: float = 310.0,
        v_ref_mv: float = 10.0,
        sigma_ref: float = 1.0,
        beta_droop: float = 0.16,
    ) -> None:
        if d_in <= d_core or d_core < 0:
            raise ValueError(f"Invalid dimensions: d_in={d_in}, d_core={d_core}")
        self.d_in = int(d_in)
        self.d_core = int(d_core)
        self.saturation_threshold = float(saturation_threshold)
        self.t_ambient_k = float(t_ambient_k)
        self.t_ref_k = float(t_ref_k)
        self.v_ref_mv = float(v_ref_mv)
        self.sigma_ref = float(sigma_ref)
        self.beta_droop = float(beta_droop)

        self.t_die_k = float(t_ref_k)
        self.v_droop_mv = 4.0
        self.trace: list[InteroceptiveVector] = []
        self.expansion_events: list[dict[str, Any]] = []

    @staticmethod
    def compute_timing_slack(t_die_k: float, v_droop_mv: float) -> float:
        """Compute normalized critical-path setup timing margin from die temperature and rail droop."""
        raw = 0.42 - 0.0022 * (float(t_die_k) - 300.0) - 0.0032 * float(v_droop_mv)
        return float(np.clip(raw, 0.02, 0.95))

    def expected_h0_sample_variance(
        self,
        *,
        t_die_k: float | None = None,
        v_droop_mv: float | None = None,
    ) -> float:
        """Predict null-hypothesis H_0 per-sample variance from die temperature and voltage droop."""
        tk = self.t_die_k if t_die_k is None else float(t_die_k)
        vd = self.v_droop_mv if v_droop_mv is None else float(v_droop_mv)
        thermal_term = tk / max(1e-6, self.t_ref_k)
        droop_term = self.beta_droop * ((vd / max(1e-6, self.v_ref_mv)) ** 2)
        return float((self.sigma_ref**2) * (thermal_term + droop_term))

    def observe_tick(
        self,
        *,
        tick: int,
        active_writes: int,
        compute_load: float,
        boundary_flip_prob: float = 0.0,
    ) -> InteroceptiveVector:
        """Update silicon telemetry state for one tick and record its 4-channel InteroceptiveVector."""
        load = max(0.0, min(1.0, float(compute_load)))
        if load > 0.0:
            self.t_die_k = self.t_ref_k + 52.0 * load
            self.v_droop_mv = 4.0 + 44.0 * load
        else:
            self.t_die_k = self.t_ref_k + 0.35 * (self.t_die_k - self.t_ref_k)
            self.v_droop_mv = 4.0 + 0.25 * (self.v_droop_mv - 4.0)

        slack = self.compute_timing_slack(self.t_die_k, self.v_droop_mv)
        stress = float(np.clip((self.t_die_k - self.t_ref_k) / 52.0 * 0.65 + (0.42 - slack) * 0.90, 0.0, 1.0))
        sync_unc_us = 0.35 + 0.015 * max(0.0, self.t_die_k - self.t_ref_k) + 0.008 * self.v_droop_mv
        phase_prop = float(math.exp(-sync_unc_us / 10.0))
        cap = max(1, self.d_in - self.d_core)
        kappa_perp = float(active_writes) / float(cap)
        acuity = max(0.0, min(1.0, 1.0 - 2.0 * min(0.5, max(0.0, float(boundary_flip_prob)))))

        vec = InteroceptiveVector(
            tick=int(tick),
            t_die_k=float(self.t_die_k),
            v_droop_mv=float(self.v_droop_mv),
            timing_slack_ratio=slack,
            nociceptive_stress=stress,
            sync_uncertainty_us=float(sync_unc_us),
            phase_proprioception=phase_prop,
            active_writes=int(active_writes),
            d_in=int(self.d_in),
            d_core=int(self.d_core),
            nullspace_capacity=int(cap),
            kappa_perp=kappa_perp,
            epistemic_flip_acuity=acuity,
        )
        self.trace.append(vec)
        return vec

    def check_and_expand_cortex(self, active_writes: int) -> dict[str, Any]:
        """Double cortical workspace dimension d_in when orthogonal null-space saturation hits threshold."""
        prev_d_in = self.d_in
        cap_before = max(1, prev_d_in - self.d_core)
        sat_before = float(active_writes) / float(cap_before)

        while (float(active_writes) / float(max(1, self.d_in - self.d_core))) >= self.saturation_threshold:
            self.d_in *= 2

        triggered = self.d_in > prev_d_in
        cap_after = max(1, self.d_in - self.d_core)
        sat_after = float(active_writes) / float(cap_after)
        info = {
            "nullspace_saturation_before": round(sat_before, 6),
            "cortical_expansion_triggered": bool(triggered),
            "previous_d_in": int(prev_d_in),
            "new_d_in": int(self.d_in),
            "protected_core_dim": int(self.d_core),
            "nullspace_capacity_before": int(cap_before),
            "nullspace_capacity_after": int(cap_after),
            "post_expansion_saturation": round(sat_after, 6),
        }
        if triggered:
            self.expansion_events.append(dict(info))
        return info

    def route_presence_to_metrology_deficits(
        self,
        field_gate_report: Mapping[str, Any],
        *,
        flip_probabilities: Mapping[str, float] | None = None,
        max_flip_threshold: float = 0.01,
    ) -> list[dict[str, Any]]:
        """Wire latched DirectFieldTransducerGate spikes with P(flip) > threshold into sensory deficits."""
        recall = float(field_gate_report.get("coupled_h1_presence_recall", 0.0))
        fever_far = float(field_gate_report.get("coupled_fever_false_alarm_rate", 1.0))
        gate_latched = recall >= 0.90 and fever_far == 0.0
        probs = dict(flip_probabilities) if flip_probabilities is not None else {
            "capacitive_cdc_24bit": 0.24,
            "tmr_magnetometer_3axis": 0.19,
            "ultrasonic_iq_85khz": 0.16,
            "spad_dtof_8x8": 0.22,
            "sub_pascal_barometric_infrasound": 0.14,
            "far_ir_thermal_bolometry": 0.18,
            "gnss_1pps_proper_time": 0.12,
            "coherent_rf_sdr": 0.15,
            "sleep_cortex_host": 0.20,
            "systolic_cloud_compute": 0.17,
            "closed_loop_micro_actuation": 0.13,
            "physical_calibration_standard": 0.11,
        }
        threshold = float(max_flip_threshold)
        routed: list[dict[str, Any]] = []
        for modality, p_flip in probs.items():
            fp = max(0.0, min(0.5, float(p_flip)))
            if not gate_latched or fp <= threshold:
                continue
            routed.append(
                {
                    "modality": modality,
                    "trigger_gate": "DirectFieldTransducerGate",
                    "gate_latched": True,
                    "boundary_flip_prob": round(fp, 4),
                    "flip_threshold": threshold,
                    "epistemic_flip_acuity": round(1.0 - 2.0 * fp, 4),
                    "action": "ESCALATE_TO_ORGANOGENESIS_DEFICIT",
                }
            )
        return routed


class NullSpaceFastWeightCore:
    """Couples SiliconInteroceptor saturation checks directly to Null-Space LoRA consolidation."""

    def __init__(self, interoceptor: SiliconInteroceptor) -> None:
        self.interoceptor = interoceptor

    def consolidate(
        self,
        digests: Sequence[str],
        *,
        seed: int = 42,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        """Expand cortex if saturated, then distill digests into the right-projected SVD core."""
        from dreamland.fast_weights import distill_concepts_into_null_space_core

        expansion_info = self.interoceptor.check_and_expand_cortex(len(digests))
        fw_stats = distill_concepts_into_null_space_core(
            digests,
            d_in=self.interoceptor.d_in,
            d_out=self.interoceptor.d_in,
            rank_r=4,
            seed=seed,
        )
        fw_stats["d_in"] = int(self.interoceptor.d_in)
        fw_stats["d_out"] = int(self.interoceptor.d_in)
        if float(fw_stats["dream_error_fro"]) >= 1e-11:
            raise RuntimeError(
                f"Null-space recall error {fw_stats['dream_error_fro']:.3e} exceeded 1e-11 ceiling"
            )
        if float(fw_stats["core_drift_fro"]) >= 1e-11:
            raise RuntimeError(
                f"Protected core drift {fw_stats['core_drift_fro']:.3e} exceeded 1e-11 ceiling"
            )
        return fw_stats, expansion_info

    def consolidate_sleep_rank(
        self,
        primary_digests: Sequence[str],
        *,
        colinear_family_pairs: Sequence[tuple[str, str]] = (),
        principal_subspace_dim: int = 38,
        svd_rel_tol: float = 1e-10,
        seed: int = 42,
    ) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
        """Run SVD spectral sleep rank consolidation and check saturation on compressed rank."""
        from dreamland.fast_weights import SleepRankConsolidator

        report = SleepRankConsolidator().consolidate_episodic_writes(
            primary_digests,
            colinear_family_pairs=colinear_family_pairs,
            d_in=self.interoceptor.d_in,
            d_out=self.interoceptor.d_in,
            d_core=self.interoceptor.d_core,
            principal_subspace_dim=principal_subspace_dim,
            svd_rel_tol=svd_rel_tol,
            seed=seed,
        )
        if float(report["recall_error_fro"]) >= 1e-11:
            raise RuntimeError(
                f"SVD consolidated recall error {report['recall_error_fro']:.3e} exceeded 1e-11 ceiling"
            )
        if float(report["core_drift_fro"]) >= 1e-11:
            raise RuntimeError(
                f"SVD consolidated core drift {report['core_drift_fro']:.3e} exceeded 1e-11 ceiling"
            )
        expansion_info = self.interoceptor.check_and_expand_cortex(
            int(report["compressed_effective_rank"])
        )
        fw_stats = {
            "backend": str(report["backend"]),
            "d_in": int(self.interoceptor.d_in),
            "d_out": int(self.interoceptor.d_in),
            "lora_rank": int(report["compressed_effective_rank"]),
            "protected_core_subspace_dim": int(report["d_core"]),
            "fast_weight_writes": int(report["raw_writes_count"]),
            "compressed_effective_rank": int(report["compressed_effective_rank"]),
            "rank_reduction_pct": float(report["rank_reduction_pct"]),
            "pre_sleep_dream_error_fro": float(report["pre_sleep_dream_error_fro"]),
            "dream_error_fro": float(report["recall_error_fro"]),
            "core_drift_fro": float(report["core_drift_fro"]),
            "cortical_expansion_triggered": bool(expansion_info["cortical_expansion_triggered"]),
        }
        return fw_stats, expansion_info, report


def _binary_mutual_info_bits(truth: Sequence[int], pred: Sequence[int]) -> float:
    total = len(truth)
    if total == 0:
        return 0.0
    mi = 0.0
    for h_val in (0, 1):
        p_h = sum(1 for x in truth if x == h_val) / total
        if p_h <= 0.0:
            continue
        for b_val in (0, 1):
            p_b = sum(1 for y in pred if y == b_val) / total
            if p_b <= 0.0:
                continue
            p_hb = sum(1 for x, y in zip(truth, pred) if x == h_val and y == b_val) / total
            if p_hb > 0.0:
                mi += p_hb * math.log2(p_hb / (p_h * p_b))
    return float(max(0.0, mi))


class DirectFieldTransducerGate:
    """Quadrature lock-in, phase-coherent Page-Wald CUSUM, and Schmitt-hysteresis presence gate."""

    def __init__(
        self,
        *,
        samples_per_frame: int = 64,
        carrier_cycles_per_frame: int = 5,
        baseline_phase_offset_rad: float = 0.65,
        coherence_window: int = 4,
        drift_bias: float = 3.8,
        h_on: float = 12.0,
        h_off: float = 4.0,
        w_max: float = 26.0,
    ) -> None:
        if h_on <= h_off:
            raise ValueError(f"Schmitt thresholds require h_on > h_off, got h_on={h_on}, h_off={h_off}")
        self.samples_per_frame = int(samples_per_frame)
        self.carrier_cycles_per_frame = int(carrier_cycles_per_frame)
        self.baseline_phase_offset_rad = float(baseline_phase_offset_rad)
        self.coherence_window = int(coherence_window)
        self.drift_bias = float(drift_bias)
        self.h_on = float(h_on)
        self.h_off = float(h_off)
        self.w_max = float(w_max)

        m_idx = np.arange(self.samples_per_frame, dtype=np.float64)
        self._omega = 2.0 * math.pi * float(self.carrier_cycles_per_frame) / float(self.samples_per_frame)
        self._m_idx = m_idx
        self._ref_phasor = np.exp(-1j * self._omega * m_idx)
        self._align_pos = np.exp(1j * self.baseline_phase_offset_rad)
        self._align_neg = np.exp(-1j * self.baseline_phase_offset_rad)

    def _demodulate(self, x1: np.ndarray, x2: np.ndarray) -> tuple[complex, complex]:
        scale = 2.0 / math.sqrt(float(self.samples_per_frame))
        z1 = scale * complex(np.sum(x1 * self._ref_phasor))
        z2 = scale * complex(np.sum(x2 * self._ref_phasor))
        return z1, z2

    def _step_schmitt(self, prev_bit: int, cusum_val: float) -> int:
        if prev_bit == 0 and cusum_val >= self.h_on:
            return 1
        if prev_bit == 1 and cusum_val <= self.h_off:
            return 0
        return prev_bit

    def evaluate_regimes(
        self,
        interoceptor: SiliconInteroceptor,
        *,
        wave_amplitude: float = 0.72,
        seed: int = 42,
    ) -> dict[str, Any]:
        """Evaluate interoceptively blind vs. coupled presence detection across Regimes A, B, and C."""
        rng = np.random.default_rng(seed)
        schedule = (
            [("A_VACUUM", 310.0, 4.0, 0)] * 80
            + [("B_FEVER", 362.0, 48.0, 0)] * 80
            + [("C_H1_WAVE", 318.0, 10.0, 1)] * 80
            + [("C_RELAX", 312.0, 5.0, 0)] * 40
        )

        sigma_cold_sq = interoceptor.expected_h0_sample_variance(t_die_k=310.0, v_droop_mv=4.0)
        sigma_h1_sq = interoceptor.expected_h0_sample_variance(t_die_k=318.0, v_droop_mv=10.0)
        raw_snr_db = 10.0 * math.log10((0.5 * (float(wave_amplitude) ** 2)) / max(1e-12, sigma_h1_sq))

        z1_win: list[complex] = []
        z2_win: list[complex] = []
        w_blind = 0.0
        w_coupled = 0.0
        b_blind = 0
        b_coupled = 0

        truth_all: list[int] = []
        blind_all: list[int] = []
        coupled_all: list[int] = []
        tags_all: list[str] = []

        for t_idx, (tag, t_die_k, v_droop_mv, h_true) in enumerate(schedule):
            sigma_sq = interoceptor.expected_h0_sample_variance(t_die_k=t_die_k, v_droop_mv=v_droop_mv)
            std = math.sqrt(sigma_sq)
            x1 = rng.normal(0.0, std, size=self.samples_per_frame)
            x2 = rng.normal(0.0, std, size=self.samples_per_frame)
            if h_true == 1:
                phi0 = 0.3 + 0.07 * t_idx
                x1 = x1 + wave_amplitude * np.cos(self._omega * self._m_idx + phi0)
                x2 = x2 + wave_amplitude * np.cos(
                    self._omega * self._m_idx + phi0 - self.baseline_phase_offset_rad
                )

            z1, z2 = self._demodulate(x1, x2)
            z1_win.append(z1)
            z2_win.append(z2)
            if len(z1_win) > self.coherence_window:
                z1_win.pop(0)
                z2_win.pop(0)

            cross = sum(a * np.conj(b) * self._align_neg for a, b in zip(z1_win, z2_win))
            denom = math.sqrt(sum(abs(a) ** 2 for a in z1_win) * sum(abs(b) ** 2 for b in z2_win)) + 1e-12
            coherence = float(abs(cross) / denom)

            u_coh = (z1 + z2 * self._align_pos) / math.sqrt(2.0)
            y_energy = float(abs(u_coh) ** 2)

            llr_coupled = coherence * (y_energy / (2.0 * sigma_sq)) - self.drift_bias
            llr_blind = coherence * (y_energy / (2.0 * sigma_cold_sq)) - self.drift_bias

            w_coupled = min(self.w_max, max(0.0, w_coupled + llr_coupled))
            w_blind = min(self.w_max, max(0.0, w_blind + llr_blind))

            b_coupled = self._step_schmitt(b_coupled, w_coupled)
            b_blind = self._step_schmitt(b_blind, w_blind)

            truth_all.append(int(h_true))
            blind_all.append(int(b_blind))
            coupled_all.append(int(b_coupled))
            tags_all.append(tag)

        def _rate(preds: Sequence[int], target_tag: str) -> float:
            sub = [p for p, tg in zip(preds, tags_all) if tg == target_tag]
            return float(sum(1 for p in sub if p == 1) / max(1, len(sub)))

        c_h1 = [p for p, tg in zip(coupled_all, tags_all) if tg == "C_H1_WAVE"]
        if 1 in c_h1:
            first_latch = c_h1.index(1)
            chatter_flips = sum(1 for a, b in zip(c_h1[first_latch:], c_h1[first_latch + 1 :]) if a != b)
        else:
            chatter_flips = 0

        mi_blind = _binary_mutual_info_bits(truth_all, blind_all)
        mi_coupled = _binary_mutual_info_bits(truth_all, coupled_all)

        return {
            "raw_signal_snr_db": round(raw_snr_db, 4),
            "blind_fever_false_alarm_rate": round(_rate(blind_all, "B_FEVER"), 6),
            "coupled_fever_false_alarm_rate": round(_rate(coupled_all, "B_FEVER"), 6),
            "coupled_vacuum_false_alarm_rate": round(_rate(coupled_all, "A_VACUUM"), 6),
            "coupled_h1_presence_recall": round(_rate(coupled_all, "C_H1_WAVE"), 6),
            "post_latch_chatter_flips": int(chatter_flips),
            "relaxation_unlatched_cleanly": bool(coupled_all[-1] == 0),
            "blind_mutual_info_bits": round(mi_blind, 6),
            "coupled_mutual_info_bits": round(mi_coupled, 6),
            "schmitt_thresholds": {"h_on": self.h_on, "h_off": self.h_off},
        }
