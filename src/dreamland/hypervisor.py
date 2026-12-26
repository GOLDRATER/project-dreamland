"""Metric Temporal Logic (MTL) runtime hypervisor guarding Project Dreamland wake receipts."""

from __future__ import annotations

from typing import Any

from dream_mcp.json_strict import assert_no_nan_or_inf
from dream_mcp.scrubber import ScrubberRejectionError, scrub_payload

from dreamland.ast_mdl import SandboxViolation


class MTLHypervisorViolation(SandboxViolation):
    """Raised when a Project Dreamland cycle violates any MTL safety or soundness invariant."""


class MTLRuntimeHypervisor:
    """Validates MTL-1 through MTL-5 invariants before morning wake receipt promotion."""

    def __init__(
        self,
        *,
        min_compute_savings_pct: float = 50.0,
        min_mutation_kill_ratio: float = 0.90,
        max_core_forgetting_fro: float = 1e-10,
    ) -> None:
        self.min_compute_savings_pct = float(min_compute_savings_pct)
        self.min_mutation_kill_ratio = float(min_mutation_kill_ratio)
        self.max_core_forgetting_fro = float(max_core_forgetting_fro)

    def verify_cycle(self, receipt: dict[str, Any]) -> dict[str, bool]:
        """Assert all five MTL invariants on ``receipt`` and return per-rule pass flags."""
        # MTL-5: Strict finite JSON and Track A firewall cleanliness
        try:
            assert_no_nan_or_inf(receipt)
        except (ValueError, TypeError) as exc:
            raise MTLHypervisorViolation(f"MTL-5 Breach (non-finite JSON): {exc}") from exc
        try:
            scrub_payload(receipt)
        except ScrubberRejectionError as exc:
            raise MTLHypervisorViolation(f"MTL-5 Breach (Track A firewall): {exc}") from exc

        dyn = receipt.get("homeostatic_dynamics")
        if not isinstance(dyn, dict):
            raise MTLHypervisorViolation("MTL-1 Breach: missing homeostatic_dynamics section")

        # MTL-1: Eventual metabolic quiescence and meaningful compute savings
        final_state = dyn.get("final_state")
        savings_pct = float(dyn.get("compute_savings_pct", 0.0))
        if final_state != "QUIESCENT":
            raise MTLHypervisorViolation(f"MTL-1 Breach: final_state={final_state!r} != 'QUIESCENT'")
        if savings_pct < self.min_compute_savings_pct:
            raise MTLHypervisorViolation(
                f"MTL-1 Breach: compute_savings_pct={savings_pct:.2f} < {self.min_compute_savings_pct:.2f}"
            )

        # MTL-2: Spectral noise-floor suppression on naive collapse while active kernel retains rank
        telemetry = dyn.get("hourly_telemetry") or []
        naive_min_mp = float(dyn.get("naive_min_mp_erank", 999.0))
        if naive_min_mp > 0.0:
            raise MTLHypervisorViolation(
                f"MTL-2 Breach: naive_min_mp_erank={naive_min_mp:.4f} did not collapse to 0.0"
            )
        active_rows = [r for r in telemetry if r.get("state") == "CONSOLIDATE"]
        if any(float(r.get("kernel_mp_erank", 0.0)) <= 0.0 for r in active_rows):
            raise MTLHypervisorViolation(
                "MTL-2 Breach: active CONSOLIDATE kernel collapsed to zero effective rank"
            )

        # MTL-3: Soundness of consolidated discoveries and quarantine of empirical residuals
        discoveries = receipt.get("consolidated_discoveries")
        if not isinstance(discoveries, list):
            raise MTLHypervisorViolation("MTL-3 Breach: missing consolidated_discoveries list")
        for item in discoveries:
            if not isinstance(item, dict):
                raise MTLHypervisorViolation("MTL-3 Breach: malformed discovery entry")
            rid = item.get("residual_id", "<unknown>")
            status = item.get("status")
            if item.get("is_empirical_expectation") and status != "QUARANTINED_EMPIRICAL":
                raise MTLHypervisorViolation(
                    f"MTL-3 Breach: empirical residual '{rid}' had status {status!r}"
                )
            if status == "CONSOLIDATED":
                if float(item.get("witness_density", 0.0)) < 0.50:
                    raise MTLHypervisorViolation(f"MTL-3 Breach: vacuous witness density on '{rid}'")
                if int(item.get("counterexamples_found", 1)) != 0:
                    raise MTLHypervisorViolation(f"MTL-3 Breach: counterexample present on '{rid}'")
                if float(item.get("mutation_kill_ratio", 0.0)) < self.min_mutation_kill_ratio:
                    raise MTLHypervisorViolation(
                        f"MTL-3 Breach: weak mutation kill ratio on '{rid}'"
                    )
                if float(item.get("verified_mdl_gain_bits", -1.0)) < float(item.get("hurdle_bits", 0.0)):
                    raise MTLHypervisorViolation(
                        f"MTL-3 Breach: MDL gain below Alpha-Investing hurdle on '{rid}'"
                    )

        # MTL-4: Null-space LoRA orthogonality on protected core anchor subspace
        lora = receipt.get("nullspace_sleep_lora")
        if not isinstance(lora, dict):
            raise MTLHypervisorViolation("MTL-4 Breach: missing nullspace_sleep_lora section")
        core_drift = float(lora.get("nullspace_lora_core_forgetting_fro", 1.0))
        if core_drift > self.max_core_forgetting_fro:
            raise MTLHypervisorViolation(
                f"MTL-4 Breach: core forgetting {core_drift:.3e} > {self.max_core_forgetting_fro:.3e}"
            )

        return {
            "mtl_1_quiescence_and_savings": True,
            "mtl_2_mp_noise_floor_integrity": True,
            "mtl_3_pfo_soundness_and_quarantine": True,
            "mtl_4_nullspace_orthogonality": True,
            "mtl_5_strict_json_and_track_a_firewall": True,
        }
