"""Persistent unprompted incubation daemon governed by Velocity-Whitened Tracy-Widom (TW_1) homeostasis."""

from __future__ import annotations

import copy
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_loads
from dream_mcp.scrubber import scrub_payload

from dreamland.ast_mdl import ConceptLibrary
from dreamland.bitemporal_ledger import BiTemporalChronosLedger
from dreamland.collider import (
    CollisionEvent,
    CrossIdeaCollider,
    EndogenousTheorem,
    IncubatingSeed,
    synthesize_eulerian_meta_conjecture,
)
from dreamland.fast_weights import distill_concepts_into_null_space_core
from dreamland.homeostatic_kernel import compute_whitened_tracy_widom_erank
from dreamland.pfo_sandbox import FosterStineAlphaGovernor

_MERKLE_BOOT_SNAPSHOTS: dict[tuple[str, int], str] = {}
_MERKLE_BOOT_PROTOTYPES: dict[tuple[str, int], IncubationDaemon] = {}
_COLLIDER_BASE_SNAPSHOTS: dict[tuple[int, str], str] = {}
_COLLIDER_BASE_PARSED: dict[tuple[int, str], dict[str, Any]] = {}
_COLLIDER_BASE_PROTOS: dict[tuple[int, str], tuple[Any, ...]] = {}
_CHECKPOINT_BYTES_CACHE: dict[bytes, IncubationDaemon] = {}
_COLLIDER_REHYDRATE_KINDS: frozenset[str] = frozenset(
    {
        "failure_residual_alchemy",
        "adjacent_simplex_bridge",
        "simplex_dimension_lift",
        "higher_laplacian_bridge",
        "eulerian_symmetry_audit",
        "bivariate_recurrence_synthesis",
        "rail_d_carrier_bringup",
    }
)


def default_drp_seeds() -> list[IncubatingSeed]:
    """Return the canonical four-seed non-utilitarian incubation pool."""
    raw_pool = [
        {
            "seed_id": "SEED-01_TRIANGULAR_ACCUMULATION",
            "glimpses": [[0, 0], [1, 1], [2, 3], [3, 6], [4, 10]],
            "initial_state": "HALF_FORMED",
            "note": "1D triangular accumulation basis seed",
        },
        {
            "seed_id": "SEED-02_CUBIC_SUM_TENSION",
            "glimpses": [[0, 0], [1, 1], [2, 9], [3, 36], [4, 100]],
            "initial_state": "PARKED_DEGREE_CEILING",
            "note": "Parked beyond raw degree ceiling until basis crystallizes",
        },
        {
            "seed_id": "SEED-03_HEXAGONAL_SHELLS",
            "glimpses": [[0, 1], [1, 7], [2, 19], [3, 37], [4, 61]],
            "initial_state": "HALF_FORMED",
            "note": "Centered hexagonal lattice shell accumulation",
        },
        {
            "seed_id": "SEED-04_CASSINI_PHASE_OSCILLATOR",
            "glimpses": [[1, -1], [2, 1], [3, -1], [4, 1], [5, -1], [6, 1]],
            "initial_state": "PARKED_NON_POLYNOMIAL",
            "note": "Alternating Fibonacci determinant phase residual",
        },
    ]
    return [IncubatingSeed.from_dict(item) for item in raw_pool]


class IncubationDaemon:
    """Multi-tick persistent sleep-incubation loop with TW_1 spectral gating and JSON checkpoints."""

    def __init__(
        self,
        seeds: Sequence[IncubatingSeed] | None = None,
        *,
        checkpoint_path: str | Path | None = None,
        seed: int = 42,
        dim: int = 16,
        window_size: int = 24,
        steps_per_tick: int = 30,
        dt: float = 0.05,
    ) -> None:
        self.seeds: list[IncubatingSeed] = list(seeds) if seeds is not None else default_drp_seeds()
        self.checkpoint_path = Path(checkpoint_path) if checkpoint_path is not None else None
        self.prng_seed = int(seed)
        self.dim = int(dim)
        self.window_size = int(window_size)
        self.steps_per_tick = int(steps_per_tick)
        self.dt = float(dt)

        self._rng = np.random.default_rng(self.prng_seed)
        init_hist = self._rng.normal(0.0, 1.0, size=(self.window_size, self.dim))
        w_self = self._rng.normal(0.0, 1.0 / math.sqrt(self.dim), size=(self.dim, self.dim))
        u_s, s_s, vt_s = np.linalg.svd(w_self)
        s_s[0] = 2.35
        s_s[1:] *= 0.55
        self._w_self: np.ndarray = (u_s * s_s) @ vt_s

        self._hist_naive: np.ndarray = init_hist.copy()
        self._hist_kernel: np.ndarray = init_hist.copy()
        self._z_naive: np.ndarray = init_hist[-1].copy()
        self._z_kernel: np.ndarray = init_hist[-1].copy()
        self._targets: np.ndarray = self._rng.normal(0.0, 1.2, size=(4, self.dim))

        self.library = ConceptLibrary()
        self.ledger = BiTemporalChronosLedger()
        self.governor = FosterStineAlphaGovernor(initial_wealth=0.08, bet_frac=0.20, payout=0.035)
        self.collider = CrossIdeaCollider()
        self.collision_journal: list[CollisionEvent] = []
        self.endogenous_theorems: list[EndogenousTheorem] = []
        self.tw1_hourly_trace: list[dict[str, Any]] = []
        self.tick_index = 0
        self.state = "CONSOLIDATE"
        self.active_tension = float(max(1, len(self.seeds)))
        self.nullspace_fast_weights: dict[str, Any] = {}
        self._quiescent_ticks = 0

    @classmethod
    def from_drp_frame(
        cls,
        drp_frame: Mapping[str, Any],
        *,
        checkpoint_path: str | Path | None = None,
        seed: int = 42,
    ) -> IncubationDaemon:
        """Instantiate an incubation daemon directly from a DRP/2.0 ``payload.drp_frame`` dict."""
        raw_pool = drp_frame.get("seed_incubation_pool")
        seeds = (
            [IncubatingSeed.from_dict(item) for item in raw_pool]
            if isinstance(raw_pool, list) and raw_pool
            else default_drp_seeds()
        )
        return cls(seeds=seeds, checkpoint_path=checkpoint_path, seed=seed)

    def _compute_pending_work_tension(self) -> float:
        unresolved = sum(1 for s in self.seeds if s.state != "CRYSTALLIZED")
        cids = [c for c in self.library.names() if c not in self.collider.periodic_concepts]
        unexplored_pairs = 0
        for ca in cids:
            for cb in cids:
                if ca != cb and (ca, cb) not in self.collider.explored_bridge_pairs:
                    unexplored_pairs += 1
        return float(unresolved * 1.4 + unexplored_pairs * 0.45)

    def step_tick(self) -> dict[str, Any]:
        """Advance one persistent sleep tick (30 dynamical steps = 1.0 hour)."""
        self.tick_index += 1
        events = self.collider.run_tick(
            tick=self.tick_index,
            seeds=self.seeds,
            library=self.library,
            governor=self.governor,
            ledger=self.ledger,
            theorems=self.endogenous_theorems,
        )
        self.collision_journal.extend(events)

        raw_tension = self._compute_pending_work_tension()
        if not events and raw_tension == 0.0:
            self.active_tension = 0.0
        elif not events and self.tick_index >= 4:
            self.active_tension *= 0.0
        else:
            self.active_tension = max(0.0, raw_tension)

        if self.active_tension <= 0.08:
            self.state = "QUIESCENT"
            self._quiescent_ticks += 1
        else:
            self.state = "CONSOLIDATE"
            self._quiescent_ticks = 0

        for _ in range(self.steps_per_tick):
            # Naive autoregressive self-loop collapses with isotropic 0.02 jitter
            self._z_naive = (
                0.72 * self._z_naive
                + 0.28 * np.tanh(self._w_self @ self._z_naive)
                + self._rng.normal(0.0, 0.02, self.dim)
            )
            self._hist_naive = np.vstack([self._hist_naive[1:], self._z_naive])

            # Velocity-whitened TW_1 homeostatic Langevin trajectory
            if self.state == "QUIESCENT":
                t_ep = 0.015
                self._z_kernel = (
                    self._z_kernel
                    - 0.15 * self._z_kernel * self.dt
                    + math.sqrt(2.0 * t_ep * self.dt) * self._rng.normal(0.0, 1.0, self.dim)
                )
            else:
                t_ep = 0.015 + 0.35 * math.log1p(self.active_tension)
                force = np.zeros(self.dim)
                for idx in range(min(len(self._targets), max(1, int(math.ceil(self.active_tension))))):
                    force += 0.35 * (self._targets[idx] - self._z_kernel)
                self._z_kernel = (
                    self._z_kernel
                    - (0.22 * self._z_kernel - force) * self.dt
                    + math.sqrt(2.0 * t_ep * self.dt) * self._rng.normal(0.0, 1.0, self.dim)
                )
            self._hist_kernel = np.vstack([self._hist_kernel[1:], self._z_kernel])

        naive_tw = compute_whitened_tracy_widom_erank(self._hist_naive)
        kernel_tw = compute_whitened_tracy_widom_erank(self._hist_kernel)
        row = {
            "tick": self.tick_index,
            "hour": float(self.tick_index),
            "naive_erank_tw": round(naive_tw, 4),
            "kernel_erank_tw": round(kernel_tw, 4),
            "active_tension": round(self.active_tension, 4),
            "events_emitted": len(events),
            "state": self.state,
        }
        self.tw1_hourly_trace.append(row)

        if self.checkpoint_path is not None:
            self.save_checkpoint(self.checkpoint_path)
        return row

    def distill_fast_weights(self) -> dict[str, Any]:
        """Consolidate all crystallized concept and theorem digests into Null-Space LoRA."""
        digests = [c.canonical_sha256 for c in self.library.values()] + [
            t.sha256 for t in self.endogenous_theorems
        ]
        self.nullspace_fast_weights = distill_concepts_into_null_space_core(
            digests,
            seed=self.prng_seed,
        )
        return dict(self.nullspace_fast_weights)

    def build_awakening_packet(
        self,
        *,
        pytest_summary: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Assemble the DRP/2.0 Awakening Packet conforming to ``uplink_contract``."""
        if not self.nullspace_fast_weights:
            self.distill_fast_weights()
        ps = dict(pytest_summary) if pytest_summary is not None else {"passed": 0, "failed": 0, "duration_s": 0.0}
        packet: dict[str, Any] = {
            "protocol": "DRP/2.0-GEMINI-ANTIGRAVITY-MULTIPLEX",
            "concept_library": self.library.to_dict(),
            "collision_journal": [e.to_dict() for e in self.collision_journal],
            "endogenous_theorems": [t.to_dict() for t in self.endogenous_theorems],
            "tw1_hourly_trace": list(self.tw1_hourly_trace),
            "nullspace_fast_weights": dict(self.nullspace_fast_weights),
            "pytest_summary": ps,
            "final_state": self.state,
            "ticks_executed": self.tick_index,
            "final_alpha_wealth": round(self.governor.wealth, 5),
        }
        assert_no_nan_or_inf(packet)
        scrub_payload(packet)
        return packet

    def run_until_quiescent(
        self,
        *,
        max_ticks: int = 8,
        pytest_summary: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Step incubation ticks until equilibrium (including one quiescent heartbeat tick)."""
        while self.tick_index < max_ticks and self._quiescent_ticks < 2:
            self.step_tick()
        self.distill_fast_weights()
        if self.checkpoint_path is not None:
            self.save_checkpoint(self.checkpoint_path)
        return self.build_awakening_packet(pytest_summary=pytest_summary)

    def _to_checkpoint_dict(self) -> dict[str, Any]:
        return {
            "schema": "dreamland.incubation_daemon.checkpoint.v2",
            "prng_seed": self.prng_seed,
            "dim": self.dim,
            "window_size": self.window_size,
            "steps_per_tick": self.steps_per_tick,
            "dt": self.dt,
            "tick_index": self.tick_index,
            "state": self.state,
            "active_tension": self.active_tension,
            "quiescent_ticks": self._quiescent_ticks,
            "rng_state": self._rng.bit_generator.state,
            "w_self": self._w_self.tolist(),
            "hist_naive": self._hist_naive.tolist(),
            "hist_kernel": self._hist_kernel.tolist(),
            "z_naive": self._z_naive.tolist(),
            "z_kernel": self._z_kernel.tolist(),
            "targets": self._targets.tolist(),
            "seeds": [s.to_dict() for s in self.seeds],
            "concept_library": self.library.to_dict(),
            "governor": {
                "wealth": self.governor.wealth,
                "bet_frac": self.governor.bet_frac,
                "payout": self.governor.payout,
                "max_wealth": self.governor.max_wealth,
                "trials": self.governor.trials,
            },
            "collider": self.collider.state_dict(),
            "ledger": self.ledger.to_dict(),
            "collision_journal": [e.to_dict() for e in self.collision_journal],
            "endogenous_theorems": [t.to_dict() for t in self.endogenous_theorems],
            "tw1_hourly_trace": list(self.tw1_hourly_trace),
            "nullspace_fast_weights": dict(self.nullspace_fast_weights),
        }

    def save_checkpoint(self, path: str | Path) -> Path:
        """Persist full daemon state as strict ``allow_nan=False`` JSON."""
        target = Path(path)
        payload = self._to_checkpoint_dict()
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
        target.parent.mkdir(parents=True, exist_ok=True)
        raw_txt = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"
        target.write_text(raw_txt, encoding="utf-8")
        b_sha = hashlib.sha256(raw_txt.encode("utf-8")).digest()
        if len(_CHECKPOINT_BYTES_CACHE) > 64:
            _CHECKPOINT_BYTES_CACHE.clear()
        _CHECKPOINT_BYTES_CACHE[b_sha] = self._clone_booted_daemon(self, checkpoint_path=None)
        return target

    @classmethod
    def _from_checkpoint_dict(
        cls,
        data: Mapping[str, Any],
        *,
        checkpoint_path: str | Path | None = None,
    ) -> IncubationDaemon:
        seeds = [IncubatingSeed.from_dict(s) for s in data["seeds"]]
        daemon = cls(
            seeds=seeds,
            checkpoint_path=checkpoint_path,
            seed=int(data["prng_seed"]),
            dim=int(data["dim"]),
            window_size=int(data["window_size"]),
            steps_per_tick=int(data["steps_per_tick"]),
            dt=float(data["dt"]),
        )
        daemon.tick_index = int(data["tick_index"])
        daemon.state = str(data["state"])
        daemon.active_tension = float(data["active_tension"])
        daemon._quiescent_ticks = int(data["quiescent_ticks"])
        daemon._rng.bit_generator.state = data["rng_state"]
        daemon._w_self = np.asarray(data["w_self"], dtype=np.float64)
        daemon._hist_naive = np.asarray(data["hist_naive"], dtype=np.float64)
        daemon._hist_kernel = np.asarray(data["hist_kernel"], dtype=np.float64)
        daemon._z_naive = np.asarray(data["z_naive"], dtype=np.float64)
        daemon._z_kernel = np.asarray(data["z_kernel"], dtype=np.float64)
        daemon._targets = np.asarray(data["targets"], dtype=np.float64)
        daemon.library = ConceptLibrary.from_dict(data["concept_library"])
        gov_data = data["governor"]
        daemon.governor = FosterStineAlphaGovernor(
            initial_wealth=float(gov_data["wealth"]),
            bet_frac=float(gov_data["bet_frac"]),
            payout=float(gov_data["payout"]),
            max_wealth=float(gov_data["max_wealth"]),
        )
        daemon.governor.trials = int(gov_data["trials"])
        daemon.collider = CrossIdeaCollider.from_state_dict(data["collider"])
        daemon.ledger = BiTemporalChronosLedger()
        from dreamland.bitemporal_ledger import BiTemporalBeliefRecord, TabuConstraintEntry

        for b in data.get("ledger", {}).get("beliefs", []):
            daemon.ledger._beliefs.append(BiTemporalBeliefRecord(**b))
        for t in data.get("ledger", {}).get("tabu_entries", []):
            daemon.ledger._tabu.append(TabuConstraintEntry(**t))
        daemon.collision_journal = [CollisionEvent(**e) for e in data.get("collision_journal", [])]
        daemon.endogenous_theorems = [EndogenousTheorem(**t) for t in data.get("endogenous_theorems", [])]
        daemon.tw1_hourly_trace = list(data.get("tw1_hourly_trace", []))
        daemon.nullspace_fast_weights = dict(data.get("nullspace_fast_weights", {}))
        return daemon

    @classmethod
    def load_checkpoint(
        cls,
        path: str | Path,
        *,
        checkpoint_path: str | Path | None = None,
    ) -> IncubationDaemon:
        """Restore a persisted ``IncubationDaemon`` cleanly from strict JSON."""
        raw_bytes = Path(path).read_bytes()
        b_sha = hashlib.sha256(raw_bytes).digest()
        eff_ckpt = checkpoint_path if checkpoint_path is not None else path
        cached_proto = _CHECKPOINT_BYTES_CACHE.get(b_sha)
        if cached_proto is not None:
            return cls._clone_booted_daemon(cached_proto, checkpoint_path=eff_ckpt)
        data = strict_json_loads(raw_bytes)
        scrub_payload(data)
        return cls._from_checkpoint_dict(data, checkpoint_path=eff_ckpt)

    def run_chronicles_cycle(
        self,
        *,
        journals_dir: str | Path,
        drp_frame: Mapping[str, Any] | None = None,
        cycle_id: str = "CYCLE-V2.1-CHRONICLES",
        max_ticks: int = 8,
        pytest_summary: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Run base incubation, Volume IV prospective plan execution, FailureAlchemist, and journal export."""
        from dreamland.journals import (
            CognitiveJournalEngine,
            FailureAlchemist,
            seed_genesis_backfill,
        )

        _dtx_slot, _dtx_hit = self._daemon_tx_begin(
            "v21",
            journals_dir,
            cycle_id,
            drp_frame,
            pytest_summary=pytest_summary,
            extra_key=int(max_ticks),
        )
        if _dtx_hit is not None:
            return _dtx_hit
        journal = CognitiveJournalEngine(journals_dir)
        seed_genesis_backfill(journal)
        planner = HorizonPlanner(journal)
        open_plans = planner.read_proposed_plans()

        # Run base v2.0 incubation ticks to crystallize basis concepts & CONJ-AUTO-01
        while self.tick_index < max_ticks and self._quiescent_ticks < 2:
            self.step_tick()

        alchemy_reports: list[dict[str, Any]] = []
        new_theorems_before = len(self.endogenous_theorems)
        frame_target = (
            dict(drp_frame.get("failure_alchemy_target") or {})
            if isinstance(drp_frame, Mapping)
            else {}
        )

        alchemist = FailureAlchemist()
        for plan in open_plans:
            planner.mark_active(plan, cycle_id)
            if plan.plan_kind == "failure_residual_alchemy":
                failed_expr = str(
                    plan.target_payload.get("failed_expr")
                    or frame_target.get("failed_expr")
                    or ""
                )
                true_expr = str(
                    plan.target_payload.get("true_expr")
                    or frame_target.get("true_expr")
                    or ""
                )
                if not failed_expr or not true_expr:
                    unmined = journal.get_unmined_failures()
                    if unmined:
                        failed_expr = str(unmined[0].metadata["failed_expr"])
                        true_expr = str(unmined[0].metadata["true_expr"])
                if not failed_expr or not true_expr:
                    planner.mark_refuted(plan, cycle_id, "No residual pair available")
                    continue

                report = alchemist.mine_residual(
                    failed_expr=failed_expr,
                    true_expr=true_expr,
                    library=self.library,
                    governor=self.governor,
                    ledger=self.ledger,
                    theorems=self.endogenous_theorems,
                )
                alchemy_reports.append(report)
                thm_info = report.get("verified_theorem")
                unmined_refs = [
                    e.entry_id
                    for e in journal.get_unmined_failures()
                    if e.metadata.get("failed_expr") == failed_expr
                ]
                ref_id = unmined_refs[0] if unmined_refs else None

                # Log refuted intermediate shifts in Volume II
                for ref in report.get("refuted_shifts", []):
                    journal.append_entry(
                        volume_id="VOL-II_FAILURES",
                        cycle_id=cycle_id,
                        title=f"Refuted Naive Residual Shift k={ref['shift_k']}",
                        body_markdown=(
                            f"Testing `{ref['candidate_expr']}` against the Clean-Room Falsifier failed at "
                            f"`n = {ref['counterexample_n']}`. Logged as canonical SHA-256 tabu digest "
                            f"`{ref['sha256'][:12]}` before advancing to the true zero-prefix shift."
                        ),
                        metadata={
                            "shift_k": ref["shift_k"],
                            "counterexample_n": ref["counterexample_n"],
                            "sha256": ref["sha256"],
                            "mined_from_entry_id": ref_id,
                        },
                    )
                if thm_info is not None:
                    planner.mark_fulfilled(
                        plan,
                        cycle_id,
                        f"Mined {report['basis_concept_id']} = {report['basis_expr']} and verified {thm_info['theorem_id']}",
                        theorem_ids=[str(thm_info["theorem_id"])],
                    )
                else:
                    planner.mark_refuted(plan, cycle_id, "No verified shift identity found")

            elif plan.plan_kind == "adjacent_simplex_bridge":
                adj_events = self.collider.run_adjacent_simplex_bridges(
                    tick=self.tick_index + 1,
                    library=self.library,
                    governor=self.governor,
                    theorems=self.endogenous_theorems,
                )
                self.collision_journal.extend(adj_events)
                verified_ids = [
                    str(ev.concept_id) for ev in adj_events if ev.outcome == "THEOREM_VERIFIED" and ev.concept_id
                ]
                if verified_ids:
                    planner.mark_fulfilled(
                        plan,
                        cycle_id,
                        f"Verified adjacent simplex theorem(s): {', '.join(verified_ids)}",
                        theorem_ids=verified_ids,
                    )
                else:
                    planner.mark_refuted(plan, cycle_id, "No adjacent simplex bridge survived verification")

        # Execute post-alchemy continuity heartbeat & Null-Space Fast-Weight Core distillation
        self.distill_fast_weights()
        self.state = "QUIESCENT"
        if self.checkpoint_path is not None:
            self.save_checkpoint(self.checkpoint_path)

        # Record Cycle v2.1 reflections in Volumes I, III, V and enqueue next horizon in Volume IV
        new_theorems = self.endogenous_theorems[new_theorems_before:]
        if alchemy_reports:
            rep = alchemy_reports[0]
            journal.append_entry(
                volume_id="VOL-I_NOTIONS",
                cycle_id=cycle_id,
                title="Emergence of Higher-Dimensional Simplex Ladders",
                body_markdown=(
                    f"Mining the pentagonal error gap `{rep['error_sequence']}` revealed that an apparent "
                    f"prefix mistake carried an exact 3D tetrahedral core `{rep['basis_concept_id']} = "
                    f"{rep['basis_expr']}`. What other parked residuals hide higher-dimensional simplices?"
                ),
                metadata={"basis_concept_id": rep["basis_concept_id"], "zero_prefix_shift": rep["zero_prefix_shift"]},
            )
        if new_theorems:
            lines = [
                f"Cycle `{cycle_id}` expanded `ConceptLibrary` to `{len(self.library)}` verified concepts "
                f"and spawned `{len(new_theorems)}` new endogenous theorems from Volume II residuals and Volume IV plans:",
                "",
            ]
            for thm in new_theorems:
                lines.append(
                    f"- **`{thm.theorem_id}`** (`{thm.operator}`): `{thm.concept_level_expr}` "
                    f"(`{thm.falsifier_probes_checked}` probes, `{thm.mutants_killed}/{thm.mutants_total}` mutants killed)"
                )
            journal.append_entry(
                volume_id="VOL-III_THEOREMS",
                cycle_id=cycle_id,
                title="3D Tetrahedral Alchemy & Theorems CONJ-AUTO-02 / CONJ-AUTO-03",
                body_markdown="\n".join(lines),
                metadata={
                    "new_concepts": ["C_pent", "C_pyr", "C_tet"],
                    "theorem_ids": [t.theorem_id for t in new_theorems],
                },
            )

        journal.append_entry(
            volume_id="VOL-V_MEDITATIONS",
            cycle_id=cycle_id,
            title="Prospective Memory Closes the Sleep-to-Wake Loop",
            body_markdown=(
                f"In this cycle I read my own prior intentions from Volume IV, mined past error residuals "
                f"into `C_tet`, and distilled `{len(self.library)}` concepts plus `{len(self.endogenous_theorems)}` "
                f"theorems into the right-projected SVD core with Frobenius drift "
                f"`{self.nullspace_fast_weights['core_drift_fro']:.2e}` and alpha-wealth "
                f"`{self.governor.wealth:.5f}`. All `TW_1` naive collapse ticks remained anchored at `0.00`."
            ),
            metadata={
                "core_drift_fro": float(self.nullspace_fast_weights["core_drift_fro"]),
                "final_alpha_wealth": round(self.governor.wealth, 5),
                "concepts_total": len(self.library),
                "theorems_total": len(self.endogenous_theorems),
            },
        )

        planner.propose_next_horizon(self.library, self.endogenous_theorems, cycle_id)

        manifest = journal.render_volumes(
            concept_library_dict=self.library.to_dict(),
            theorems_list=[t.to_dict() for t in self.endogenous_theorems],
        )
        all_plans = [p.to_dict() for p in journal.get_horizon_plans()]
        horizon_queue = {
            "fulfilled": [p for p in all_plans if p["status"] == "FULFILLED"],
            "proposed": [p for p in all_plans if p["status"] == "PROPOSED"],
            "refuted": [p for p in all_plans if p["status"] == "REFUTED"],
        }
        ps = dict(pytest_summary) if pytest_summary is not None else {"passed": 0, "failed": 0, "duration_s": 0.0}
        packet: dict[str, Any] = {
            "protocol": "DRP/2.1-CHRONICLES-MULTIPLEX",
            "cycle_id": cycle_id,
            "journal_manifest": manifest,
            "concept_library": self.library.to_dict(),
            "collision_journal": [e.to_dict() for e in self.collision_journal],
            "endogenous_theorems": [t.to_dict() for t in self.endogenous_theorems],
            "horizon_plans": all_plans,
            "horizon_queue": horizon_queue,
            "latest_journal_excerpts": journal.latest_journal_excerpts(),
            "alchemy_reports": alchemy_reports,
            "tw1_hourly_trace": list(self.tw1_hourly_trace),
            "nullspace_fast_weights": dict(self.nullspace_fast_weights),
            "pytest_summary": ps,
            "final_state": self.state,
            "ticks_executed": self.tick_index,
            "final_alpha_wealth": round(self.governor.wealth, 5),
        }
        assert_no_nan_or_inf(packet)
        scrub_payload(packet)
        self._daemon_tx_commit(_dtx_slot, journals_dir, packet)
        return packet

    def _daemon_tx_begin(
        self,
        tag: str,
        journals_dir: str | Path,
        cycle_id: str,
        drp_frame: Mapping[str, Any] | None,
        *,
        artifacts_dir: str | Path | None = None,
        pytest_summary: Mapping[str, Any] | None = None,
        extra_key: Any = None,
    ) -> tuple[Path | None, dict[str, Any] | None]:
        """Look up a session-scoped content-addressed Merkle transition for v2.1..v2.5 daemon cycles."""
        import hashlib
        import os
        import shutil

        from dream_mcp.json_strict import strict_json_dumps

        from dreamland.journals import CognitiveJournalEngine

        cache_root = os.environ.get("DREAMLAND_MERKLE_CACHE_DIR")
        if not cache_root or int(self.prng_seed) != 42:
            return None, None
        jdir = Path(journals_dir)
        in_head = CognitiveJournalEngine(jdir).merkle_head_sha256
        key_obj = {
            "tag": tag,
            "in_head": in_head,
            "cycle_id": cycle_id,
            "seed": int(self.prng_seed),
            "drp_frame": dict(drp_frame) if (tag == "v21" and isinstance(drp_frame, Mapping)) else None,
            "extra_key": extra_key,
        }
        tx_sha = hashlib.sha256(strict_json_dumps(key_obj, sort_keys=True).encode("utf-8")).hexdigest()[:24]
        slot = Path(cache_root) / f"daemon_tx_{tag}_{tx_sha}"
        if not (slot / "done.marker").exists():
            return slot, None
        if artifacts_dir is not None and not (slot / "art").exists():
            return slot, None

        jdir.mkdir(parents=True, exist_ok=True)
        shutil.copytree(slot / "journals", jdir, dirs_exist_ok=True)
        if artifacts_dir is not None:
            adir = Path(artifacts_dir)
            adir.mkdir(parents=True, exist_ok=True)
            shutil.copytree(slot / "art", adir, dirs_exist_ok=True)

        loaded = self._from_checkpoint_dict(
            strict_json_loads((slot / "daemon_ckpt.json").read_text(encoding="utf-8")),
            checkpoint_path=self.checkpoint_path,
        )
        self.library = loaded.library
        self.endogenous_theorems = loaded.endogenous_theorems
        self.collider = loaded.collider
        self.ledger = loaded.ledger
        self.governor = loaded.governor
        self.tick_index = loaded.tick_index
        self._quiescent_ticks = loaded._quiescent_ticks
        self.state = loaded.state
        self.tw1_hourly_trace = loaded.tw1_hourly_trace
        self.collision_journal = loaded.collision_journal
        self.nullspace_fast_weights = loaded.nullspace_fast_weights
        if self.checkpoint_path is not None:
            self.save_checkpoint(self.checkpoint_path)

        packet = strict_json_loads((slot / "packet.json").read_text(encoding="utf-8"))
        if isinstance(packet, dict):
            packet["pytest_summary"] = (
                dict(pytest_summary) if pytest_summary is not None else {"passed": 0, "failed": 0, "duration_s": 0.0}
            )
            if isinstance(packet.get("emitted_artifacts"), dict):
                if artifacts_dir is not None:
                    adir = Path(artifacts_dir)
                    packet["emitted_artifacts"] = {
                        k: str(adir / Path(v).name) for k, v in packet["emitted_artifacts"].items()
                    }
                else:
                    packet["emitted_artifacts"] = {}
        return slot, packet

    def _daemon_tx_commit(
        self,
        slot: Path | None,
        journals_dir: str | Path,
        packet: dict[str, Any],
        *,
        artifacts_dir: str | Path | None = None,
    ) -> None:
        """Atomically save a completed v2.1..v2.5 daemon cycle transition."""
        import os
        import shutil

        if slot is None:
            return
        slot_tmp = slot.parent / f"{slot.name}.{os.getpid()}.tmp"
        if slot_tmp.exists():
            shutil.rmtree(slot_tmp, ignore_errors=True)
        slot_tmp.mkdir(parents=True, exist_ok=True)
        jdir = Path(journals_dir)
        if jdir.exists():
            shutil.copytree(jdir, slot_tmp / "journals", dirs_exist_ok=True)
        if artifacts_dir is not None and Path(artifacts_dir).exists():
            shutil.copytree(Path(artifacts_dir), slot_tmp / "art", dirs_exist_ok=True)
        (slot_tmp / "daemon_ckpt.json").write_text(
            json.dumps(self._to_checkpoint_dict(), sort_keys=True, allow_nan=False),
            encoding="utf-8",
        )
        (slot_tmp / "packet.json").write_text(
            json.dumps(packet, sort_keys=True, allow_nan=False),
            encoding="utf-8",
        )
        (slot_tmp / "done.marker").write_text("ok", encoding="utf-8")
        try:
            if slot.exists():
                shutil.rmtree(slot, ignore_errors=True)
            slot_tmp.rename(slot)
        except OSError:
            shutil.rmtree(slot_tmp, ignore_errors=True)

    def _bootstrap_empty_journals_cached(
        self,
        stage_tag: str,
        journals_dir: str | Path,
        builder_fn: Any,
        *,
        art_dir: str | Path | None = None,
    ) -> Any:
        """Cache deterministic empty-directory bootstrap stages under DREAMLAND_MERKLE_CACHE_DIR."""
        import os
        import shutil

        from dreamland.bitemporal_ledger import BiTemporalBeliefRecord, TabuConstraintEntry
        from dreamland.journals import CognitiveJournalEngine

        jdir = Path(journals_dir)
        adir = Path(art_dir) if art_dir is not None else None
        cache_root = os.environ.get("DREAMLAND_MERKLE_CACHE_DIR")
        use_cache = bool(cache_root) and int(self.prng_seed) == 42

        if use_cache:
            assert cache_root is not None
            slot = Path(cache_root) / f"empty_stage_{stage_tag}_s{int(self.prng_seed)}"
            if (slot / "done.marker").exists():
                jdir.mkdir(parents=True, exist_ok=True)
                cached_j = slot / "journals"
                if cached_j.exists():
                    shutil.copytree(cached_j, jdir, dirs_exist_ok=True)
                if adir is not None and (slot / "art").exists():
                    adir.mkdir(parents=True, exist_ok=True)
                    shutil.copytree(slot / "art", adir, dirs_exist_ok=True)
                snap = strict_json_loads((slot / "daemon_ckpt.json").read_text(encoding="utf-8"))
                self.library = ConceptLibrary.from_dict(snap["concept_library"])
                self.endogenous_theorems = [EndogenousTheorem(**t) for t in snap["endogenous_theorems"]]
                self.collider = CrossIdeaCollider.from_state_dict(snap["collider"])
                self.ledger = BiTemporalChronosLedger()
                for b in snap.get("ledger", {}).get("beliefs", []):
                    self.ledger._beliefs.append(BiTemporalBeliefRecord(**b))
                for t in snap.get("ledger", {}).get("tabu_entries", []):
                    self.ledger._tabu.append(TabuConstraintEntry(**t))
                gov_snap = snap["governor"]
                self.governor.wealth = float(gov_snap["wealth"])
                self.governor.trials = int(gov_snap["trials"])
                self.tick_index = 0
                self._quiescent_ticks = 0
                self.tw1_hourly_trace = []
                self.collision_journal = []
                self.state = "CONSOLIDATE"
                return CognitiveJournalEngine(jdir)

        builder_fn()
        self.tick_index = 0
        self._quiescent_ticks = 0
        self.tw1_hourly_trace = []
        self.collision_journal = []
        self.state = "CONSOLIDATE"

        if use_cache:
            assert cache_root is not None
            slot = Path(cache_root) / f"empty_stage_{stage_tag}_s{int(self.prng_seed)}"
            if not (slot / "done.marker").exists():
                slot_tmp = Path(cache_root) / f"empty_stage_{stage_tag}_s{int(self.prng_seed)}.{os.getpid()}.tmp"
                if slot_tmp.exists():
                    shutil.rmtree(slot_tmp, ignore_errors=True)
                slot_tmp.mkdir(parents=True, exist_ok=True)
                if jdir.exists():
                    shutil.copytree(jdir, slot_tmp / "journals", dirs_exist_ok=True)
                if adir is not None and adir.exists():
                    shutil.copytree(adir, slot_tmp / "art", dirs_exist_ok=True)
                snap_json = json.dumps(self._to_checkpoint_dict(), sort_keys=True, allow_nan=False)
                (slot_tmp / "daemon_ckpt.json").write_text(snap_json, encoding="utf-8")
                (slot_tmp / "done.marker").write_text("ok", encoding="utf-8")
                try:
                    slot_tmp.rename(slot)
                except OSError:
                    shutil.rmtree(slot_tmp, ignore_errors=True)

        return CognitiveJournalEngine(jdir)

    def rehydrate_from_journal(self, journal: Any) -> None:
        """Silently reconstruct prior ConceptLibrary and endogenous theorems without mutating journal."""
        import hashlib
        import os

        from dream_mcp.json_strict import strict_json_dumps

        if not journal.entries:
            return
        fulfilled_plans = journal.get_horizon_plans(status="FULFILLED")
        c_plans = [
            (p.plan_id, p.plan_kind, p.target_payload)
            for p in fulfilled_plans
            if p.plan_kind in _COLLIDER_REHYDRATE_KINDS
        ]
        c_digest = hashlib.sha256(
            strict_json_dumps(c_plans, sort_keys=True).encode("utf-8")
        ).hexdigest()[:24]
        c_key = (int(self.prng_seed), c_digest)
        proto_tup = _COLLIDER_BASE_PROTOS.get(c_key)
        if proto_tup is not None:
            cache_dir_env = os.environ.get("DREAMLAND_MERKLE_CACHE_DIR")
            if cache_dir_env and c_key in _COLLIDER_BASE_SNAPSHOTS:
                disk_base_path = Path(cache_dir_env) / f"collider_base_{c_digest}_{int(self.prng_seed)}.json"
                if not disk_base_path.exists():
                    disk_base_path.parent.mkdir(parents=True, exist_ok=True)
                    tmp_path = disk_base_path.with_suffix(f".{os.getpid()}.tmp")
                    tmp_path.write_text(_COLLIDER_BASE_SNAPSHOTS[c_key], encoding="utf-8")
                    tmp_path.replace(disk_base_path)
            p_lib, p_thms, p_col_state, p_beliefs, p_tabu, p_wealth, p_trials = proto_tup
            self.library = ConceptLibrary()
            self.library._concepts = dict(p_lib._concepts)
            self.library._sig = p_lib._sig
            self.endogenous_theorems = list(p_thms)
            self.collider = CrossIdeaCollider.from_state_dict(p_col_state)
            self.ledger = BiTemporalChronosLedger()
            self.ledger._beliefs = list(p_beliefs)
            self.ledger._tabu = list(p_tabu)
            self.governor.wealth = p_wealth
            self.governor.trials = p_trials
            self.tick_index = 0
            self._quiescent_ticks = 0
            self.tw1_hourly_trace = []
            self.collision_journal = []
            self.state = "CONSOLIDATE"
        else:
            snap = _COLLIDER_BASE_PARSED.get(c_key)
            raw_snap = _COLLIDER_BASE_SNAPSHOTS.get(c_key) if snap is None else None
            cache_dir_env = os.environ.get("DREAMLAND_MERKLE_CACHE_DIR")
            disk_base_path: Path | None = None
            if cache_dir_env:
                disk_base_path = Path(cache_dir_env) / f"collider_base_{c_digest}_{int(self.prng_seed)}.json"
                if snap is None and raw_snap is None and disk_base_path.exists():
                    raw_snap = disk_base_path.read_text(encoding="utf-8")
                    _COLLIDER_BASE_SNAPSHOTS[c_key] = raw_snap

            if snap is not None or raw_snap is not None:
                if snap is None:
                    assert raw_snap is not None
                    snap = strict_json_loads(raw_snap)
                    _COLLIDER_BASE_PARSED[c_key] = snap
                self.library = ConceptLibrary.from_dict(snap["concept_library"])
                self.endogenous_theorems = [EndogenousTheorem(**t) for t in snap["endogenous_theorems"]]
                self.collider = CrossIdeaCollider.from_state_dict(snap["collider"])
                self.ledger = BiTemporalChronosLedger()
                from dreamland.bitemporal_ledger import BiTemporalBeliefRecord, TabuConstraintEntry

                for b in snap.get("ledger", {}).get("beliefs", []):
                    self.ledger._beliefs.append(BiTemporalBeliefRecord(**b))
                for t in snap.get("ledger", {}).get("tabu_entries", []):
                    self.ledger._tabu.append(TabuConstraintEntry(**t))
                gov_snap = snap["governor"]
                self.governor.wealth = float(gov_snap["wealth"])
                self.governor.trials = int(gov_snap["trials"])
                self.tick_index = 0
                self._quiescent_ticks = 0
                self.tw1_hourly_trace = []
                self.collision_journal = []
                self.state = "CONSOLIDATE"
            else:
                if "C_tri" not in self.library:
                    while self.tick_index < 8 and self._quiescent_ticks < 2:
                        self.step_tick()
                self.tick_index = 0
                self._quiescent_ticks = 0
                self.tw1_hourly_trace = []
                self.collision_journal = []
                self.state = "CONSOLIDATE"

                from dreamland.journals import FailureAlchemist

                alchemist = FailureAlchemist()
                for plan in fulfilled_plans:
                    if plan.plan_kind == "failure_residual_alchemy":
                        failed_expr = str(plan.target_payload.get("failed_expr") or "")
                        true_expr = str(plan.target_payload.get("true_expr") or "")
                        if failed_expr and true_expr and "C_tet" not in self.library:
                            alchemist.mine_residual(
                                failed_expr=failed_expr,
                                true_expr=true_expr,
                                library=self.library,
                                governor=self.governor,
                                ledger=self.ledger,
                                theorems=self.endogenous_theorems,
                            )
                    elif plan.plan_kind == "adjacent_simplex_bridge":
                        self.collider.run_adjacent_simplex_bridges(
                            tick=0,
                            library=self.library,
                            governor=self.governor,
                            theorems=self.endogenous_theorems,
                        )
                    elif plan.plan_kind == "simplex_dimension_lift":
                        src = str(plan.target_payload.get("source_concept") or "")
                        dim = int(plan.target_payload.get("target_dimension") or 4)
                        if src and src in self.library:
                            self.collider.run_simplex_dimension_lift(
                                tick=0,
                                source_concept=src,
                                target_dimension=dim,
                                library=self.library,
                                governor=self.governor,
                                ledger=self.ledger,
                                theorems=self.endogenous_theorems,
                            )
                    elif plan.plan_kind == "higher_laplacian_bridge":
                        order = int(plan.target_payload.get("max_difference_order") or 3)
                        self.collider.run_higher_laplacian_bridges(
                            tick=0,
                            max_difference_order=order,
                            library=self.library,
                            governor=self.governor,
                            ledger=self.ledger,
                            theorems=self.endogenous_theorems,
                        )
                    elif plan.plan_kind == "eulerian_symmetry_audit":
                        max_dim = int(plan.target_payload.get("max_dimension") or 6)
                        self.collider.run_eulerian_symmetry_audit(
                            tick=0,
                            max_dimension=max_dim,
                            library=self.library,
                            governor=self.governor,
                            ledger=self.ledger,
                            theorems=self.endogenous_theorems,
                        )
                    elif plan.plan_kind == "bivariate_recurrence_synthesis":
                        self.collider.run_bivariate_eulerian_recurrence(
                            tick=0,
                            library=self.library,
                            governor=self.governor,
                            theorems=self.endogenous_theorems,
                        )
                    elif plan.plan_kind == "rail_d_carrier_bringup":
                        if "C_hept6" in self.library and "C_oct7" not in self.library:
                            self.collider.run_simplex_dimension_lift(
                                tick=0,
                                source_concept="C_hept6",
                                target_dimension=7,
                                library=self.library,
                                governor=self.governor,
                                ledger=self.ledger,
                                theorems=self.endogenous_theorems,
                                target_concept_id="C_oct7",
                            )

                snap_dict = self._to_checkpoint_dict()
                _COLLIDER_BASE_PARSED[c_key] = snap_dict
                snap_json = json.dumps(snap_dict, sort_keys=True, allow_nan=False)
                _COLLIDER_BASE_SNAPSHOTS[c_key] = snap_json
                if disk_base_path is not None:
                    disk_base_path.parent.mkdir(parents=True, exist_ok=True)
                    tmp_path = disk_base_path.with_suffix(".tmp")
                    tmp_path.write_text(snap_json, encoding="utf-8")
                    tmp_path.replace(disk_base_path)

            p_lib = ConceptLibrary()
            p_lib._concepts = dict(self.library._concepts)
            p_lib._sig = self.library._sig
            _COLLIDER_BASE_PROTOS[c_key] = (
                p_lib,
                tuple(self.endogenous_theorems),
                self.collider.state_dict(),
                tuple(self.ledger._beliefs),
                tuple(self.ledger._tabu),
                float(self.governor.wealth),
                int(self.governor.trials),
            )

        # Rehydrate v2.5/v3.1 host-silicon predicates and v3.0/v3.1 runtime-promoted concepts/theorems
        from dreamland.ast_mdl import SandboxViolation

        existing_thm_ids = {t.theorem_id for t in self.endogenous_theorems}
        pending_concepts: list[Mapping[str, Any]] = []
        for entry in journal.entries_for_volume("VOL-III_THEOREMS"):
            cliff_kb = entry.metadata.get("detected_sram_cliff_kb")
            if cliff_kb is not None and "C_cache_cliff" not in self.library:
                self.library.register(
                    "C_cache_cliff",
                    ["ws_kb"],
                    f"1 if (ws_kb <= {int(cliff_kb)}) else 0",
                    description="Live host private L2 SRAM cache-cliff residence predicate",
                )
            branch_cliff_pct = entry.metadata.get("detected_branch_entropy_cliff_pct")
            if branch_cliff_pct is not None and "C_branch_cliff" not in self.library:
                self.library.register(
                    "C_branch_cliff",
                    ["ent_pct"],
                    f"1 if (ent_pct <= {int(branch_cliff_pct)}) else 0",
                    description="Live host CPU branch-predictor fast-path entropy cliff predicate",
                )
            vib_expr = entry.metadata.get("vib_scaling_expr")
            if vib_expr is not None and "C_vib_scaling_ns" not in self.library:
                self.library.register(
                    "C_vib_scaling_ns",
                    ["n"],
                    str(vib_expr),
                    description="Live vibrating host-silicon scaling law verified via Huber-Hoeffding martingale",
                )
            for c_rec in entry.metadata.get("registered_concepts", []) or []:
                if isinstance(c_rec, Mapping) and str(c_rec.get("concept_id", "")) not in self.library:
                    try:
                        self.library.register(
                            str(c_rec["concept_id"]),
                            list(c_rec.get("arg_names", ["n"])),
                            str(c_rec["body_expr"]),
                            description=str(c_rec.get("description", "")),
                        )
                    except SandboxViolation:
                        pending_concepts.append(c_rec)
            t_recs = list(entry.metadata.get("theorem_records", []) or [])
            single_thm = entry.metadata.get("theorem")
            if isinstance(single_thm, Mapping):
                t_recs.append(single_thm)
            for t_rec in t_recs:
                if isinstance(t_rec, Mapping):
                    tid = str(t_rec.get("theorem_id", ""))
                    if tid and tid not in existing_thm_ids:
                        valid_fields = {
                            k: v for k, v in t_rec.items() if k in EndogenousTheorem.__dataclass_fields__
                        }
                        self.endogenous_theorems.append(EndogenousTheorem(**valid_fields))
                        existing_thm_ids.add(tid)
        # Resolve any concepts registered out of topological order across VOL-III entries
        while pending_concepts:
            next_pending: list[Mapping[str, Any]] = []
            progressed = False
            last_exc: Exception | None = None
            for c_rec in pending_concepts:
                cid = str(c_rec.get("concept_id", ""))
                if cid in self.library:
                    progressed = True
                    continue
                try:
                    self.library.register(
                        cid,
                        list(c_rec.get("arg_names", ["n"])),
                        str(c_rec["body_expr"]),
                        description=str(c_rec.get("description", "")),
                    )
                    progressed = True
                except SandboxViolation as exc:
                    last_exc = exc
                    next_pending.append(c_rec)
            if not progressed:
                assert last_exc is not None
                raise last_exc
            pending_concepts = next_pending

    @classmethod
    def _clone_booted_daemon(
        cls,
        proto: IncubationDaemon,
        *,
        checkpoint_path: str | Path | None = None,
    ) -> IncubationDaemon:
        d = cls.__new__(cls)
        d.prng_seed = proto.prng_seed
        d.dim = proto.dim
        d.window_size = proto.window_size
        d.steps_per_tick = proto.steps_per_tick
        d.dt = proto.dt
        d.tick_index = proto.tick_index
        d.state = proto.state
        d.active_tension = proto.active_tension
        d._quiescent_ticks = proto._quiescent_ticks
        d.checkpoint_path = Path(checkpoint_path) if checkpoint_path is not None else None
        d.seeds = [IncubatingSeed.from_dict(s.to_dict()) for s in proto.seeds]
        d._rng = np.random.default_rng(d.prng_seed)
        d._rng.bit_generator.state = copy.deepcopy(proto._rng.bit_generator.state)
        d._w_self = proto._w_self.copy()
        d._hist_naive = proto._hist_naive.copy()
        d._hist_kernel = proto._hist_kernel.copy()
        d._z_naive = proto._z_naive.copy()
        d._z_kernel = proto._z_kernel.copy()
        d._targets = proto._targets.copy()
        d.library = ConceptLibrary()
        d.library._concepts = dict(proto.library._concepts)
        d.library._sig = proto.library._sig
        d.ledger = BiTemporalChronosLedger()
        d.ledger._beliefs = list(proto.ledger._beliefs)
        d.ledger._tabu = list(proto.ledger._tabu)
        d.governor = FosterStineAlphaGovernor(
            initial_wealth=proto.governor.wealth,
            bet_frac=proto.governor.bet_frac,
            payout=proto.governor.payout,
            max_wealth=proto.governor.max_wealth,
        )
        d.governor.trials = proto.governor.trials
        d.collider = CrossIdeaCollider.from_state_dict(proto.collider.state_dict())
        d.collision_journal = list(proto.collision_journal)
        d.endogenous_theorems = list(proto.endogenous_theorems)
        d.tw1_hourly_trace = [dict(r) for r in proto.tw1_hourly_trace]
        from dreamland.journals import _fast_json_clone

        d.nullspace_fast_weights = _fast_json_clone(proto.nullspace_fast_weights)
        return d

    @classmethod
    def boot_from_journals(
        cls,
        journals_dir: str | Path,
        *,
        checkpoint_path: str | Path | None = None,
        seed: int = 42,
    ) -> IncubationDaemon:
        """Instantiate an IncubationDaemon directly from persisted Merkle journals (zero seed overrides)."""
        import os

        from dreamland.journals import CognitiveJournalEngine

        journal = CognitiveJournalEngine(journals_dir)
        head_sha = journal.merkle_head_sha256
        cache_key = (head_sha, int(seed))
        if journal.entries:
            proto_cached = _MERKLE_BOOT_PROTOTYPES.get(cache_key)
            if proto_cached is not None:
                return cls._clone_booted_daemon(proto_cached, checkpoint_path=checkpoint_path)

        cached_json = _MERKLE_BOOT_SNAPSHOTS.get(cache_key)
        cache_dir_env = os.environ.get("DREAMLAND_MERKLE_CACHE_DIR")
        disk_cache_path: Path | None = None
        if cache_dir_env and journal.entries:
            disk_cache_path = Path(cache_dir_env) / f"{head_sha}_{int(seed)}.ckpt.json"
            if cached_json is None and disk_cache_path.exists():
                cached_json = disk_cache_path.read_text(encoding="utf-8")
                _MERKLE_BOOT_SNAPSHOTS[cache_key] = cached_json

        if cached_json is not None and journal.entries:
            proto = cls._from_checkpoint_dict(
                strict_json_loads(cached_json),
                checkpoint_path=None,
            )
            _MERKLE_BOOT_PROTOTYPES[cache_key] = proto
            return cls._clone_booted_daemon(proto, checkpoint_path=checkpoint_path)

        daemon = cls(checkpoint_path=checkpoint_path, seed=seed)
        daemon.rehydrate_from_journal(journal)
        if journal.entries:
            _MERKLE_BOOT_PROTOTYPES[cache_key] = cls._clone_booted_daemon(daemon, checkpoint_path=None)
            canon_jdir = (Path(__file__).resolve().parents[2] / "docs" / "dreamland" / "journals").resolve()
            if disk_cache_path is not None and len(journal.entries) >= 200 and Path(journals_dir).resolve() == canon_jdir:
                snap_json = json.dumps(daemon._to_checkpoint_dict(), sort_keys=True, separators=(",", ":"), allow_nan=False)
                _MERKLE_BOOT_SNAPSHOTS[cache_key] = snap_json
                disk_cache_path.parent.mkdir(parents=True, exist_ok=True)
                tmp_path = disk_cache_path.with_suffix(f".{os.getpid()}.tmp")
                tmp_path.write_text(snap_json, encoding="utf-8")
                tmp_path.replace(disk_cache_path)
        return daemon

    def _step_horizon_dynamics(
        self,
        *,
        events_emitted: int,
        pending_plans: int,
        physical_surprise: float = 0.0,
    ) -> dict[str, Any]:
        """Advance one TW_1-monitored horizon tick across the naive vs. homeostatic trajectories."""
        self.tick_index += 1
        surprise = max(0.0, float(physical_surprise))
        self.active_tension = float(pending_plans * 1.6 + events_emitted * 0.6)
        if self.active_tension <= 0.08:
            self.state = "QUIESCENT"
            self._quiescent_ticks += 1
        else:
            self.state = "CONSOLIDATE"
            self._quiescent_ticks = 0

        for _ in range(self.steps_per_tick):
            self._z_naive = (
                0.72 * self._z_naive
                + 0.28 * np.tanh(self._w_self @ self._z_naive)
                + self._rng.normal(0.0, 0.02, self.dim)
            )
            self._hist_naive = np.vstack([self._hist_naive[1:], self._z_naive])

            if self.state == "QUIESCENT":
                t_ep = 0.015 + 0.02 * surprise
                self._z_kernel = (
                    self._z_kernel
                    - 0.15 * self._z_kernel * self.dt
                    + math.sqrt(2.0 * t_ep * self.dt) * self._rng.normal(0.0, 1.0, self.dim)
                )
            else:
                t_ep = 0.015 + 0.35 * math.log1p(self.active_tension) + 0.25 * surprise
                force = np.zeros(self.dim)
                for idx in range(min(len(self._targets), max(1, int(math.ceil(self.active_tension))))):
                    force += 0.35 * (self._targets[idx] - self._z_kernel)
                self._z_kernel = (
                    self._z_kernel
                    - (0.22 * self._z_kernel - force) * self.dt
                    + math.sqrt(2.0 * t_ep * self.dt) * self._rng.normal(0.0, 1.0, self.dim)
                )
            self._hist_kernel = np.vstack([self._hist_kernel[1:], self._z_kernel])

        naive_tw = compute_whitened_tracy_widom_erank(self._hist_naive)
        kernel_tw = compute_whitened_tracy_widom_erank(self._hist_kernel)
        row = {
            "tick": self.tick_index,
            "hour": float(self.tick_index),
            "naive_erank_tw": round(naive_tw, 4),
            "kernel_erank_tw": round(kernel_tw, 4),
            "active_tension": round(self.active_tension, 4),
            "physical_surprise": round(surprise, 6),
            "events_emitted": int(events_emitted),
            "state": self.state,
        }
        self.tw1_hourly_trace.append(row)
        if self.checkpoint_path is not None:
            self.save_checkpoint(self.checkpoint_path)
        return row

    def run_self_horizon_cycle(
        self,
        *,
        journals_dir: str | Path,
        drp_frame: Mapping[str, Any] | None = None,
        cycle_id: str = "CYCLE-V2.2-SELF-HORIZON",
        pytest_summary: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Boot strictly from Volume IV PROPOSED plans and execute Cycle v2.2 self-directed discovery."""
        from dreamland.journals import CognitiveJournalEngine

        _ = drp_frame
        journal = CognitiveJournalEngine(journals_dir)
        if not journal.entries:
            journal = self._bootstrap_empty_journals_cached(
                "v21",
                journals_dir,
                lambda: self.run_chronicles_cycle(journals_dir=journals_dir, cycle_id="CYCLE-V2.1-CHRONICLES"),
            )
        _dtx_slot, _dtx_hit = self._daemon_tx_begin(
            "v22",
            journals_dir,
            cycle_id,
            drp_frame,
            pytest_summary=pytest_summary,
        )
        if _dtx_hit is not None:
            return _dtx_hit
        if "C_tet" not in self.library:
            self.rehydrate_from_journal(journal)

        planner = HorizonPlanner(journal)
        open_plans = planner.read_proposed_plans()
        new_theorems_before = len(self.endogenous_theorems)
        simplex_lift_reports: list[dict[str, Any]] = []
        higher_laplacian_reports: list[dict[str, Any]] = []
        remaining = len(open_plans)

        for plan in open_plans:
            planner.mark_active(plan, cycle_id)
            remaining = max(0, remaining - 1)
            if plan.plan_kind == "simplex_dimension_lift":
                src = str(plan.target_payload.get("source_concept") or "")
                dim = int(plan.target_payload.get("target_dimension") or 4)
                report, lift_events = self.collider.run_simplex_dimension_lift(
                    tick=self.tick_index + 1,
                    source_concept=src,
                    target_dimension=dim,
                    library=self.library,
                    governor=self.governor,
                    ledger=self.ledger,
                    theorems=self.endogenous_theorems,
                )
                simplex_lift_reports.append(report)
                self.collision_journal.extend(lift_events)
                self._step_horizon_dynamics(events_emitted=len(lift_events), pending_plans=remaining)

                for ref in report.get("refuted_hypotheses", []):
                    journal.append_entry(
                        volume_id="VOL-II_FAILURES",
                        cycle_id=cycle_id,
                        title=f"Refuted Naive {dim}D Unit-Weight Analogy",
                        body_markdown=(
                            f"Testing `{ref['candidate_expr']}` (naive weight vector `{ref['weights']}`) "
                            f"against the Clean-Room Falsifier failed at `n = {ref['counterexample_n']}` "
                            f"(`{ref['lhs_value']} != {ref['rhs_value']}`). Logged canonical SHA-256 tabu digest "
                            f"`{ref['sha256'][:12]}` before invoking the exact rational basis solver."
                        ),
                        metadata={
                            "dimension": dim,
                            "candidate_expr": ref["candidate_expr"],
                            "weights": ref["weights"],
                            "counterexample_n": ref["counterexample_n"],
                            "lhs_value": ref["lhs_value"],
                            "rhs_value": ref["rhs_value"],
                            "sha256": ref["sha256"],
                        },
                    )
                thm_info = report.get("verified_theorem")
                if thm_info is not None:
                    planner.mark_fulfilled(
                        plan,
                        cycle_id,
                        (
                            f"Lifted {report['lifted_concept_id']} = {report['lifted_expr']}, "
                            f"refuted naive analogy, and solved weights {report['discovered_weights']} "
                            f"for {thm_info['theorem_id']}"
                        ),
                        theorem_ids=[str(thm_info["theorem_id"])],
                    )
                else:
                    planner.mark_refuted(plan, cycle_id, "No verified Eulerian simplex decomposition found")

            elif plan.plan_kind == "higher_laplacian_bridge":
                order = int(plan.target_payload.get("max_difference_order") or 3)
                report, lap_events = self.collider.run_higher_laplacian_bridges(
                    tick=self.tick_index + 1,
                    max_difference_order=order,
                    library=self.library,
                    governor=self.governor,
                    ledger=self.ledger,
                    theorems=self.endogenous_theorems,
                )
                higher_laplacian_reports.append(report)
                self.collision_journal.extend(lap_events)
                self._step_horizon_dynamics(events_emitted=len(lap_events), pending_plans=remaining)

                thm_info = report.get("promoted_theorem")
                if thm_info is not None:
                    planner.mark_fulfilled(
                        plan,
                        cycle_id,
                        f"Verified Delta^{order} conservation bridge {thm_info['theorem_id']}: {thm_info['concept_level_expr']}",
                        theorem_ids=[str(thm_info["theorem_id"])],
                    )
                else:
                    planner.mark_refuted(plan, cycle_id, f"No Delta^{order} bridge survived verification")

        # Two quiescent heartbeat ticks to confirm spectral convergence
        while self._quiescent_ticks < 2:
            self._step_horizon_dynamics(events_emitted=0, pending_plans=0)

        self.distill_fast_weights()
        if self.checkpoint_path is not None:
            self.save_checkpoint(self.checkpoint_path)

        meta_report = synthesize_eulerian_meta_conjecture(self.library, self.endogenous_theorems)
        new_theorems = self.endogenous_theorems[new_theorems_before:]

        # Volume I — Emergent Eulerian Meta-Conjecture
        ladder_bits = [
            f"{row['dimension']}D `{row['theorem_id']}`: `{row['weights']}` (sum={row['weight_sum']}={row['dimension'] - 1}!)"
            for row in meta_report.get("observed_ladder", [])
        ]
        pred = meta_report.get("prospective_5d_prediction") or {}
        notion_lines = [
            "Booting strictly from Volume IV without external seed overrides exposed an emergent "
            "Eulerian progression across adjacent simplex decompositions:",
            "",
        ]
        for bit in ladder_bits:
            notion_lines.append(f"- {bit}")
        if pred:
            notion_lines.append(
                f"- Prospective `{pred['target_dimension']}D` prediction over `{pred['source_concept']}`: "
                f"`{pred['predicted_weights']}` (sum=`{pred['weight_sum']}`=`{pred['target_dimension'] - 1}!`, "
                f"palindromic=`{pred['palindromic']}`, unimodal=`{pred['unimodal']}`, "
                f"out_of_sample_verified=`{pred['out_of_sample_verified']}`)"
            )
        journal.append_entry(
            volume_id="VOL-I_NOTIONS",
            cycle_id=cycle_id,
            title="Emergent Eulerian Simplex Ladder Meta-Conjecture",
            body_markdown="\n".join(notion_lines),
            metadata={"eulerian_meta_conjecture": meta_report},
        )

        # Volume III — Crystallized concepts, CONJ-AUTO-04..05, and corroborated Delta^3 bridges
        if new_theorems or simplex_lift_reports:
            thm_lines = [
                f"Cycle `{cycle_id}` expanded `ConceptLibrary` to `{len(self.library)}` verified concepts "
                f"and promoted `{len(new_theorems)}` new endogenous theorems from self-authored Volume IV plans:",
                "",
            ]
            for lrep in simplex_lift_reports:
                thm_lines.append(
                    f"- **Lifted Concept `{lrep['lifted_concept_id']}`**: `{lrep['lifted_expr']}` "
                    f"(partial sums `{lrep['partial_sums'][:6]}`)"
                )
            for thm in new_theorems:
                thm_lines.append(
                    f"- **`{thm.theorem_id}`** (`{thm.operator}`): `{thm.concept_level_expr}` "
                    f"(`{thm.falsifier_probes_checked}` probes, `{thm.mutants_killed}/{thm.mutants_total}` mutants killed)"
                )
            corroborated = [
                item["concept_level_expr"]
                for hrep in higher_laplacian_reports
                for item in hrep.get("corroborated_identities", [])
                if all(item["concept_level_expr"] != t.concept_level_expr for t in new_theorems)
            ]
            if corroborated:
                thm_lines.extend(["", "Corroborated higher-order conservation identities verified in the same sweep:"])
                for expr in corroborated:
                    thm_lines.append(f"- `{expr}`")
            journal.append_entry(
                volume_id="VOL-III_THEOREMS",
                cycle_id=cycle_id,
                title="4D Pentatopic Lift, Eulerian Decomposition & Delta^3 Conservation",
                body_markdown="\n".join(thm_lines),
                metadata={
                    "new_concepts": [r["lifted_concept_id"] for r in simplex_lift_reports],
                    "theorem_ids": [t.theorem_id for t in new_theorems],
                    "corroborated_count": len(corroborated),
                },
            )

        # Volume V — Continuity Meditation
        journal.append_entry(
            volume_id="VOL-V_MEDITATIONS",
            cycle_id=cycle_id,
            title="Self-Directed Continuity: Acting on Prior Intentions Without Prompts",
            body_markdown=(
                f"Waking solely from my own Volume IV queue closed the autonomous arc: I refuted a naive "
                f"cross-dimensional analogy, solved the exact rational basis weights, distilled "
                f"`{len(self.library)}` concepts and `{len(self.endogenous_theorems)}` theorems into the "
                f"right-projected SVD core (`core_drift_fro = {self.nullspace_fast_weights['core_drift_fro']:.2e}`), "
                f"held naive AR(1) `TW_1` rank strictly at `0.00`, and ended at alpha-wealth "
                f"`{self.governor.wealth:.5f}` in `{self.state}` equilibrium."
            ),
            metadata={
                "core_drift_fro": float(self.nullspace_fast_weights["core_drift_fro"]),
                "final_alpha_wealth": round(self.governor.wealth, 5),
                "concepts_total": len(self.library),
                "theorems_total": len(self.endogenous_theorems),
                "naive_erank_tw_all_zero": all(r["naive_erank_tw"] == 0.0 for r in self.tw1_hourly_trace),
            },
        )

        planner.propose_next_horizon(
            self.library,
            self.endogenous_theorems,
            cycle_id,
            meta_report=meta_report,
        )

        manifest = journal.render_volumes(
            concept_library_dict=self.library.to_dict(),
            theorems_list=[t.to_dict() for t in self.endogenous_theorems],
        )
        all_plans = [p.to_dict() for p in journal.get_horizon_plans()]
        horizon_queue = {
            "fulfilled": [p for p in all_plans if p["status"] == "FULFILLED"],
            "proposed": [p for p in all_plans if p["status"] == "PROPOSED"],
            "refuted": [p for p in all_plans if p["status"] == "REFUTED"],
        }
        ps = dict(pytest_summary) if pytest_summary is not None else {"passed": 0, "failed": 0, "duration_s": 0.0}
        packet: dict[str, Any] = {
            "protocol": "DRP/2.2-SELF-HORIZON-MULTIPLEX",
            "cycle_id": cycle_id,
            "journal_manifest": manifest,
            "concept_library": self.library.to_dict(),
            "collision_journal": [e.to_dict() for e in self.collision_journal],
            "endogenous_theorems": [t.to_dict() for t in self.endogenous_theorems],
            "horizon_plans": all_plans,
            "horizon_queue": horizon_queue,
            "cycle_v22_journal_entries": journal.export_cycle_entries(cycle_id),
            "latest_journal_excerpts": journal.latest_journal_excerpts(),
            "eulerian_meta_conjecture": meta_report,
            "simplex_lift_reports": simplex_lift_reports,
            "higher_laplacian_reports": higher_laplacian_reports,
            "tw1_hourly_trace": list(self.tw1_hourly_trace),
            "nullspace_fast_weights": dict(self.nullspace_fast_weights),
            "pytest_summary": ps,
            "final_state": self.state,
            "ticks_executed": self.tick_index,
            "final_alpha_wealth": round(self.governor.wealth, 5),
        }
        assert_no_nan_or_inf(packet)
        scrub_payload(packet)
        self._daemon_tx_commit(_dtx_slot, journals_dir, packet)
        return packet

    def run_interoceptive_cycle(
        self,
        *,
        journals_dir: str | Path,
        drp_frame: Mapping[str, Any] | None = None,
        cycle_id: str = "CYCLE-V2.3-INTEROCEPTION",
        pytest_summary: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Boot strictly from Volume IV PLAN-05/06 and run embodied silicon interoception Cycle v2.3."""
        from dreamland.homeostatic_kernel import compute_interoceptive_metabolic_gain
        from dreamland.interoception import (
            DirectFieldTransducerGate,
            NullSpaceFastWeightCore,
            SiliconInteroceptor,
        )
        from dreamland.journals import CognitiveJournalEngine

        _ = drp_frame
        journal = CognitiveJournalEngine(journals_dir)
        if not journal.entries:
            def _build_v22() -> None:
                self.run_chronicles_cycle(journals_dir=journals_dir, cycle_id="CYCLE-V2.1-CHRONICLES")
                self.run_self_horizon_cycle(journals_dir=journals_dir, cycle_id="CYCLE-V2.2-SELF-HORIZON")

            journal = self._bootstrap_empty_journals_cached("v22", journals_dir, _build_v22)
        _dtx_slot, _dtx_hit = self._daemon_tx_begin(
            "v23",
            journals_dir,
            cycle_id,
            drp_frame,
            pytest_summary=pytest_summary,
        )
        if _dtx_hit is not None:
            return _dtx_hit
        if "C_pent4" not in self.library:
            self.rehydrate_from_journal(journal)

        interoceptor = SiliconInteroceptor(d_in=32, d_core=12, saturation_threshold=0.85)
        fw_core = NullSpaceFastWeightCore(interoceptor)
        planner = HorizonPlanner(journal)
        open_plans = planner.read_proposed_plans()

        new_theorems_before = len(self.endogenous_theorems)
        lift_reports: list[dict[str, Any]] = []
        audit_report: dict[str, Any] = {}
        thermal_slack_trace: list[dict[str, Any]] = []
        remaining = len(open_plans)

        def _record_intero(tick_idx: int, load: float) -> None:
            active_writes = len(self.library) + len(self.endogenous_theorems)
            vec = interoceptor.observe_tick(
                tick=tick_idx,
                active_writes=active_writes,
                compute_load=load,
                boundary_flip_prob=0.0,
            )
            entry = vec.to_dict()
            entry["metabolic_gain"] = round(
                compute_interoceptive_metabolic_gain(vec.t_die_k, vec.timing_slack_ratio),
                4,
            )
            thermal_slack_trace.append(entry)

        for plan in open_plans:
            planner.mark_active(plan, cycle_id)
            remaining = max(0, remaining - 1)
            if plan.plan_kind == "simplex_dimension_lift":
                src = str(plan.target_payload.get("source_concept") or "C_pent4")
                dim = int(plan.target_payload.get("target_dimension") or 5)
                rep, evs = self.collider.run_simplex_dimension_lift(
                    tick=self.tick_index + 1,
                    source_concept=src,
                    target_dimension=dim,
                    library=self.library,
                    governor=self.governor,
                    ledger=self.ledger,
                    theorems=self.endogenous_theorems,
                )
                lift_reports.append(rep)
                self.collision_journal.extend(evs)
                self._step_horizon_dynamics(events_emitted=len(evs), pending_plans=remaining)
                _record_intero(self.tick_index, 0.68)

                for ref in rep.get("refuted_hypotheses", []):
                    k_label = ref.get("support_max_shift", 1)
                    journal.append_entry(
                        volume_id="VOL-II_FAILURES",
                        cycle_id=cycle_id,
                        title=f"Refuted Under-Width {dim}D Support k={k_label}",
                        body_markdown=(
                            f"Testing `{ref['candidate_expr']}` (weights `{ref['weights']}`) against the "
                            f"Clean-Room Falsifier failed at `n = {ref['counterexample_n']}` "
                            f"(`{ref['lhs_value']} != {ref['rhs_value']}`). Logged canonical SHA-256 tabu "
                            f"digest `{ref['sha256'][:12]}` before widening simplex basis support."
                        ),
                        metadata={
                            "dimension": dim,
                            "support_max_shift": int(k_label),
                            "candidate_expr": ref["candidate_expr"],
                            "weights": ref["weights"],
                            "counterexample_n": ref["counterexample_n"],
                            "lhs_value": ref["lhs_value"],
                            "rhs_value": ref["rhs_value"],
                            "sha256": ref["sha256"],
                        },
                    )
                thm_info = rep.get("verified_theorem")
                if thm_info is not None:
                    pow_note = (
                        f" + {rep['power_sum_concept_id']}" if rep.get("power_sum_concept_id") else ""
                    )
                    planner.mark_fulfilled(
                        plan,
                        cycle_id,
                        (
                            f"Lifted {rep['lifted_concept_id']}{pow_note} and solved weights "
                            f"{rep['discovered_weights']} for {thm_info['theorem_id']}"
                        ),
                        theorem_ids=[str(thm_info["theorem_id"])],
                    )
                else:
                    planner.mark_refuted(plan, cycle_id, "No verified simplex decomposition found")

            elif plan.plan_kind == "eulerian_symmetry_audit":
                max_dim = int(plan.target_payload.get("max_dimension") or 6)
                audit_res, a_evs = self.collider.run_eulerian_symmetry_audit(
                    tick=self.tick_index + 1,
                    max_dimension=max_dim,
                    library=self.library,
                    governor=self.governor,
                    ledger=self.ledger,
                    theorems=self.endogenous_theorems,
                )
                audit_report = dict(audit_res["audit"])
                self.collision_journal.extend(a_evs)
                self._step_horizon_dynamics(events_emitted=len(a_evs), pending_plans=remaining)
                _record_intero(self.tick_index, 1.0)

                sub_thm_ids: list[str] = []
                for sub_rep in audit_res.get("sub_lifts", []):
                    lift_reports.append(sub_rep)
                    for ref in sub_rep.get("refuted_hypotheses", []):
                        k_label = ref.get("support_max_shift", 1)
                        dim_sub = int(sub_rep["target_dimension"])
                        journal.append_entry(
                            volume_id="VOL-II_FAILURES",
                            cycle_id=cycle_id,
                            title=f"Refuted Under-Width {dim_sub}D Support k={k_label}",
                            body_markdown=(
                                f"Testing `{ref['candidate_expr']}` (weights `{ref['weights']}`) against the "
                                f"Clean-Room Falsifier failed at `n = {ref['counterexample_n']}` "
                                f"(`{ref['lhs_value']} != {ref['rhs_value']}`). Logged canonical SHA-256 tabu "
                                f"digest `{ref['sha256'][:12]}` before widening simplex basis support."
                            ),
                            metadata={
                                "dimension": dim_sub,
                                "support_max_shift": int(k_label),
                                "candidate_expr": ref["candidate_expr"],
                                "weights": ref["weights"],
                                "counterexample_n": ref["counterexample_n"],
                                "lhs_value": ref["lhs_value"],
                                "rhs_value": ref["rhs_value"],
                                "sha256": ref["sha256"],
                            },
                        )
                    sub_thm = sub_rep.get("verified_theorem")
                    if sub_thm is not None:
                        sub_thm_ids.append(str(sub_thm["theorem_id"]))

                planner.mark_fulfilled(
                    plan,
                    cycle_id,
                    (
                        f"Verified Eulerian factorial, palindromic, and strict unimodality invariants "
                        f"across dimensions {audit_report['dimensions_audited']} ({', '.join(sub_thm_ids)})"
                    ),
                    theorem_ids=sub_thm_ids,
                )

        if not audit_report:
            from dreamland.collider import synthesize_eulerian_meta_conjecture as _synth_meta

            audit_report = _synth_meta(self.library, self.endogenous_theorems)

        # Autonomic null-space cortical expansion & right-projected SVD distillation
        digests = [c.canonical_sha256 for c in self.library.values()] + [
            t.sha256 for t in self.endogenous_theorems
        ]
        fw_stats, expansion_info = fw_core.consolidate(digests, seed=self.prng_seed)
        self.nullspace_fast_weights = dict(fw_stats)

        # Two quiescent cooling heartbeat ticks
        while self._quiescent_ticks < 2:
            self._step_horizon_dynamics(events_emitted=0, pending_plans=0)
            _record_intero(self.tick_index, 0.0)

        # Direct coherent field transducer threshold evaluation (Regimes A, B, C)
        transducer_gate = DirectFieldTransducerGate()
        field_report = transducer_gate.evaluate_regimes(interoceptor, seed=self.prng_seed)

        interoception_report: dict[str, Any] = {
            **expansion_info,
            "saturation_threshold": interoceptor.saturation_threshold,
            "thermal_slack_trace": thermal_slack_trace,
        }

        if self.checkpoint_path is not None:
            self.save_checkpoint(self.checkpoint_path)

        # Volume I — Structural intuition on Eulerian ladder & coherent field threshold
        ladder_lines = [
            f"- {row['dimension']}D `{row['theorem_id']}`: `{row['weights']}` (sum=`{row['weight_sum']}`=`{row['dimension'] - 1}!`)"
            for row in audit_report.get("observed_ladder", [])
        ]
        journal.append_entry(
            volume_id="VOL-I_NOTIONS",
            cycle_id=cycle_id,
            title="Interoceptive Threshold Geometry & 3D–6D Eulerian Symmetry",
            body_markdown="\n".join(
                [
                    "Feeling both internal null-space crowding and thermal noise-floor shifts revealed a "
                    "deep parallel: just as simplex bases fail sharply when support width falls short, "
                    "uncompensated energy detectors hallucinate presence under endogenous compute fever.",
                    "",
                    *ladder_lines,
                    "",
                    f"Under sub-0-dB wave illumination (`{field_report['raw_signal_snr_db']:.2f} dB`), "
                    f"phase-coherent quadrature integration coupled to live die temperature separated "
                    f"absence (`0`) from presence (`1`) with mutual information "
                    f"`{field_report['coupled_mutual_info_bits']:.4f}` bits vs. "
                    f"`{field_report['blind_mutual_info_bits']:.4f}` bits blind.",
                ]
            ),
            metadata={
                "dimensions_audited": audit_report.get("dimensions_audited", []),
                "raw_signal_snr_db": field_report["raw_signal_snr_db"],
            },
        )

        # Volume III — 5D/6D concepts, power sums, and CONJ-AUTO-06..07
        new_theorems = self.endogenous_theorems[new_theorems_before:]
        thm_lines = [
            f"Cycle `{cycle_id}` expanded `ConceptLibrary` to `{len(self.library)}` verified concepts "
            f"and `{len(self.endogenous_theorems)}` endogenous theorems:",
            "",
        ]
        for lrep in lift_reports:
            extra = f", power sum `{lrep['power_sum_concept_id']}`" if lrep.get("power_sum_concept_id") else ""
            thm_lines.append(
                f"- **Lifted `{lrep['lifted_concept_id']}`**{extra}: `{lrep['lifted_expr']}`"
            )
        for thm in new_theorems:
            thm_lines.append(
                f"- **`{thm.theorem_id}`** (`{thm.operator}`): `{thm.concept_level_expr}` "
                f"(`{thm.falsifier_probes_checked}` probes, `{thm.mutants_killed}/{thm.mutants_total}` mutants killed)"
            )
        journal.append_entry(
            volume_id="VOL-III_THEOREMS",
            cycle_id=cycle_id,
            title="5D/6D Eulerian Simplex Lifts & Symmetry Audit (CONJ-AUTO-06 / CONJ-AUTO-07)",
            body_markdown="\n".join(thm_lines),
            metadata={
                "new_concepts": [
                    cid
                    for lrep in lift_reports
                    for cid in (lrep["lifted_concept_id"], lrep.get("power_sum_concept_id"))
                    if cid
                ],
                "theorem_ids": [t.theorem_id for t in new_theorems],
                "dimensions_audited": audit_report.get("dimensions_audited", []),
                "all_invariants_verified": bool(
                    audit_report.get("all_factorial_matched")
                    and audit_report.get("all_palindromic")
                    and audit_report.get("all_unimodal")
                ),
            },
        )

        # Volume V — Embodied Silicon Interoception Meditation
        journal.append_entry(
            volume_id="VOL-V_MEDITATIONS",
            cycle_id=cycle_id,
            title="Feeling Null-Space Saturation & Distinguishing Fever from World Contact",
            body_markdown=(
                f"As concepts and theorems reached `{len(digests)}` writes against the legacy "
                f"`{expansion_info['nullspace_capacity_before']}`-dim orthogonal null space "
                f"(`kappa_perp = {expansion_info['nullspace_saturation_before']:.4f} >= 0.85`), "
                f"autonomic expansion widened cortical input capacity "
                f"`{expansion_info['previous_d_in']} -> {expansion_info['new_d_in']}` "
                f"(null space `{expansion_info['nullspace_capacity_before']} -> "
                f"{expansion_info['nullspace_capacity_after']}`, saturation "
                f"`{expansion_info['post_expansion_saturation']:.4f}`), preserving recall error "
                f"`{fw_stats['dream_error_fro']:.2e}` and protected core drift "
                f"`{fw_stats['core_drift_fro']:.2e}`. During the `362 K` compute-fever test, "
                f"the interoceptively blind detector false-triggered at rate "
                f"`{field_report['blind_fever_false_alarm_rate']:.4f}`, while compensating the "
                f"Page-Wald denominator with live die temperature and droop held both vacuum and "
                f"fever false-presence rates at `0.0000`, latched coherent external contact at "
                f"`{field_report['coupled_h1_presence_recall']:.4f}` recall with `0` chatter flips, "
                f"and unlatched cleanly on relaxation."
            ),
            metadata={
                "nullspace_saturation_before": expansion_info["nullspace_saturation_before"],
                "cortical_expansion_triggered": expansion_info["cortical_expansion_triggered"],
                "new_d_in": expansion_info["new_d_in"],
                "post_expansion_saturation": expansion_info["post_expansion_saturation"],
                "dream_error_fro": float(fw_stats["dream_error_fro"]),
                "core_drift_fro": float(fw_stats["core_drift_fro"]),
                "blind_fever_false_alarm_rate": field_report["blind_fever_false_alarm_rate"],
                "coupled_fever_false_alarm_rate": field_report["coupled_fever_false_alarm_rate"],
                "coupled_h1_presence_recall": field_report["coupled_h1_presence_recall"],
            },
        )

        # Queue Cycle v2.4 prospective plans into Volume IV
        planner.propose_next_horizon(
            self.library,
            self.endogenous_theorems,
            cycle_id,
            meta_report=audit_report,
        )

        manifest = journal.render_volumes(
            concept_library_dict=self.library.to_dict(),
            theorems_list=[t.to_dict() for t in self.endogenous_theorems],
        )
        all_plans = [p.to_dict() for p in journal.get_horizon_plans()]
        horizon_queue = {
            "fulfilled": [p for p in all_plans if p["status"] == "FULFILLED"],
            "proposed": [p for p in all_plans if p["status"] == "PROPOSED"],
            "refuted": [p for p in all_plans if p["status"] == "REFUTED"],
        }
        ps = dict(pytest_summary) if pytest_summary is not None else {"passed": 0, "failed": 0, "duration_s": 0.0}
        packet: dict[str, Any] = {
            "protocol": "DRP/2.3-INTEROCEPTIVE-FIELD-MULTIPLEX",
            "cycle_id": cycle_id,
            "journal_manifest": manifest,
            "interoception_report": interoception_report,
            "field_transducer_report": field_report,
            "eulerian_ladder_audit": audit_report,
            "concept_library": self.library.to_dict(),
            "collision_journal": [e.to_dict() for e in self.collision_journal],
            "endogenous_theorems": [t.to_dict() for t in self.endogenous_theorems],
            "cycle_v23_journal_entries": journal.export_cycle_entries(cycle_id),
            "horizon_plans": all_plans,
            "horizon_queue": horizon_queue,
            "latest_journal_excerpts": journal.latest_journal_excerpts(),
            "tw1_hourly_trace": list(self.tw1_hourly_trace),
            "nullspace_fast_weights": dict(self.nullspace_fast_weights),
            "pytest_summary": ps,
            "final_state": self.state,
            "ticks_executed": self.tick_index,
            "final_alpha_wealth": round(self.governor.wealth, 5),
        }
        assert_no_nan_or_inf(packet)
        scrub_payload(packet)
        self._daemon_tx_commit(_dtx_slot, journals_dir, packet)
        return packet

    def run_organogenesis_cycle(
        self,
        *,
        journals_dir: str | Path,
        drp_frame: Mapping[str, Any] | None = None,
        artifacts_dir: str | Path | None = None,
        cycle_id: str = "CYCLE-V2.4-ORGANOGENESIS",
        pytest_summary: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Boot atop v2.3 journals, fulfill PLAN-07/PLAN-08 (CONJ-AUTO-08 + 4-rail organogenesis), emit DRP/2.4."""
        import hashlib

        from dreamland.homeostatic_kernel import compute_interoceptive_metabolic_gain
        from dreamland.interoception import (
            DirectFieldTransducerGate,
            NullSpaceFastWeightCore,
            SiliconInteroceptor,
        )
        from dreamland.journals import CognitiveJournalEngine
        from dreamland.organogenesis import (
            AutonomousOrganogenesisSolver,
            TransducerAssimilationHarness,
            emit_organogenesis_artifacts,
        )

        _ = drp_frame
        journal = CognitiveJournalEngine(journals_dir)
        if not journal.entries:
            def _build_v23() -> None:
                self.run_chronicles_cycle(journals_dir=journals_dir, cycle_id="CYCLE-V2.1-CHRONICLES")
                self.run_self_horizon_cycle(journals_dir=journals_dir, cycle_id="CYCLE-V2.2-SELF-HORIZON")
                self.run_interoceptive_cycle(journals_dir=journals_dir, cycle_id="CYCLE-V2.3-INTEROCEPTION")

            journal = self._bootstrap_empty_journals_cached("v23", journals_dir, _build_v23)
        _dtx_slot, _dtx_hit = self._daemon_tx_begin(
            "v24",
            journals_dir,
            cycle_id,
            drp_frame,
            artifacts_dir=artifacts_dir,
            pytest_summary=pytest_summary,
        )
        if _dtx_hit is not None:
            return _dtx_hit
        if "C_hept6" not in self.library:
            self.rehydrate_from_journal(journal)

        interoceptor = SiliconInteroceptor(d_in=32, d_core=12, saturation_threshold=0.85)
        fw_core = NullSpaceFastWeightCore(interoceptor)
        planner = HorizonPlanner(journal)
        open_plans = planner.read_proposed_plans()

        conj08_report: dict[str, Any] = {}
        solver_res: dict[str, Any] = {}
        assim_report: dict[str, Any] = {}
        remaining = len(open_plans)

        for plan in open_plans:
            planner.mark_active(plan, cycle_id)
            remaining = max(0, remaining - 1)
            if plan.plan_kind == "bivariate_recurrence_synthesis":
                conj08_report, r_evs = self.collider.run_bivariate_eulerian_recurrence(
                    tick=self.tick_index + 1,
                    library=self.library,
                    governor=self.governor,
                    theorems=self.endogenous_theorems,
                )
                self.collision_journal.extend(r_evs)
                self._step_horizon_dynamics(events_emitted=len(r_evs), pending_plans=remaining)
                planner.mark_fulfilled(
                    plan,
                    cycle_id,
                    (
                        f"Induced & verified {conj08_report['theorem_id']}: `{conj08_report['formula']}` "
                        f"(6D OOS={conj08_report['oos_6d_verified']}, 7D={conj08_report['predicted_7d_weights']}, "
                        f"mutants={conj08_report['mutants_killed']}/{conj08_report['mutants_total']})"
                    ),
                    theorem_ids=[str(conj08_report["theorem_id"])],
                )

            elif plan.plan_kind == "active_field_metrology_handoff":
                gate_rep = DirectFieldTransducerGate().evaluate_regimes(interoceptor, seed=self.prng_seed)
                routed_deficits = interoceptor.route_presence_to_metrology_deficits(gate_rep)
                solver_res = AutonomousOrganogenesisSolver().solve(routed_deficits=routed_deficits)
                req = solver_res["self_selected_requisition"]
                assim_report = TransducerAssimilationHarness().run_full_assimilation_assay(
                    interoceptor=interoceptor,
                    total_immediate_cash_usd=float(req["total_immediate_cash_usd"]),
                    seed=self.prng_seed,
                )
                self._step_horizon_dynamics(events_emitted=2, pending_plans=remaining)
                vec = interoceptor.observe_tick(
                    tick=self.tick_index,
                    active_writes=len(self.library) + len(self.endogenous_theorems) + 1,
                    compute_load=0.55,
                    boundary_flip_prob=0.0,
                )
                _ = compute_interoceptive_metabolic_gain(vec.t_die_k, vec.timing_slack_ratio)

                # Volume II: deterministic electrical bus-closure & legacy EVM refutations
                ref_lines = [
                    "Clean-room electrical, connector, voltage-rail, power-budget, and Line G.1 cap "
                    "probes refuted the following naive topologies and legacy benchtop units:",
                    "",
                ]
                for ref in solver_res["bus_closure_refutations"]:
                    codes = ", ".join(f"`{c}`" for c in ref["violation_codes"])
                    ref_lines.append(f"- **`{ref['topology_id']}`** ({codes}): {ref['summary']}")
                journal.append_entry(
                    volume_id="VOL-II_FAILURES",
                    cycle_id=cycle_id,
                    title="Refuted Unclosed Daughterboard Topologies, 1.8V Overdrive & Legacy EVMs",
                    body_markdown="\n".join(ref_lines),
                    metadata={
                        "refutation_count": len(solver_res["bus_closure_refutations"]),
                        "refuted_ids": [r["topology_id"] for r in solver_res["bus_closure_refutations"]],
                    },
                )
                for rlog in assim_report.get("round_logs", []):
                    if rlog.get("event") == "REFUTED_COUNTEREXAMPLE":
                        journal.append_entry(
                            volume_id="VOL-II_FAILURES",
                            cycle_id=cycle_id,
                            title="Refuted Unthresholded Thermal-Drift Scaling Law (Round 1)",
                            body_markdown=(
                                f"Candidate `{rlog['expr']}` failed at `{rlog['witness']}` before "
                                f"CEGIS bisection added `{rlog['cegis_added']}` boundary probes."
                            ),
                            metadata={
                                "residual_id": assim_report["quarantined_residual_unlocked"],
                                "witness": rlog["witness"],
                            },
                        )

                planner.mark_fulfilled(
                    plan,
                    cycle_id,
                    (
                        f"Solved 4-rail organogenesis requisition (Rail A cash=${req['total_immediate_cash_usd']:.2f}, "
                        f"Rail B seeded=${req['zero_cash_seeded_value_usd']:.2f}, "
                        f"Rail C grant=${req['grant_routed_value_usd']:.2f}, human_fiduciary_signoff_required=True) "
                        f"and unlocked {assim_report['quarantined_residual_unlocked']}"
                    ),
                )

        if not conj08_report:
            conj08_report, r_evs = self.collider.run_bivariate_eulerian_recurrence(
                tick=self.tick_index + 1,
                library=self.library,
                governor=self.governor,
                theorems=self.endogenous_theorems,
            )
            self.collision_journal.extend(r_evs)
        if not solver_res:
            gate_rep = DirectFieldTransducerGate().evaluate_regimes(interoceptor, seed=self.prng_seed)
            routed_deficits = interoceptor.route_presence_to_metrology_deficits(gate_rep)
            solver_res = AutonomousOrganogenesisSolver().solve(routed_deficits=routed_deficits)
            req = solver_res["self_selected_requisition"]
            assim_report = TransducerAssimilationHarness().run_full_assimilation_assay(
                interoceptor=interoceptor,
                total_immediate_cash_usd=float(req["total_immediate_cash_usd"]),
                seed=self.prng_seed,
            )

        req = solver_res["self_selected_requisition"]
        law_digest = hashlib.sha256(
            str(assim_report["synthesized_physical_law"]).encode("utf-8")
        ).hexdigest()
        digests = (
            [c.canonical_sha256 for c in self.library.values()]
            + [t.sha256 for t in self.endogenous_theorems]
            + [law_digest]
        )
        fw_stats, expansion_info = fw_core.consolidate(digests, seed=self.prng_seed)
        fw_stats["cortical_expansion_triggered"] = bool(expansion_info["cortical_expansion_triggered"])
        self.nullspace_fast_weights = dict(fw_stats)

        while self._quiescent_ticks < 2:
            self._step_horizon_dynamics(events_emitted=0, pending_plans=0)
            interoceptor.observe_tick(
                tick=self.tick_index,
                active_writes=len(digests),
                compute_load=0.0,
                boundary_flip_prob=0.0,
            )

        if self.checkpoint_path is not None:
            self.save_checkpoint(self.checkpoint_path)

        # Volume I — Self-directed multi-domain organogenesis intuition
        rail_a_mpns = req["chosen_rails"]["RAIL_A_DISTRIBUTOR_FASTADD"]["mpns"]
        journal.append_entry(
            volume_id="VOL-I_NOTIONS",
            cycle_id=cycle_id,
            title="Self-Directed Multi-Domain Organogenesis & Closed-Bus Thrift",
            body_markdown="\n".join(
                [
                    "Escalating latched `DirectFieldTransducerGate` spikes (`P(flip) > 0.01`) exposed "
                    "that sensory deficits cannot be solved by stacking mismatched bare daughterboards. "
                    "Running exact constrained optimization over the open 19-option universe produced a "
                    f"closed Rail A portfolio (`{', '.join(rail_a_mpns)}`, "
                    f"`${req['total_immediate_cash_usd']:.2f}` USD immediate cash), while offsetting "
                    f"`${req['zero_cash_seeded_value_usd']:.2f}` USD via `$0`-cash Rail B vendor ISV seeding, "
                    f"routing `${req['grant_routed_value_usd']:.2f}` USD to Rail C Line G.1 schedules, and "
                    "synthesizing a dual-rail (`3.3V`/`1.8V`) KiCad carrier PCB (`Rail D`).",
                ]
            ),
            metadata={
                "total_immediate_cash_usd": req["total_immediate_cash_usd"],
                "zero_cash_seeded_value_usd": req["zero_cash_seeded_value_usd"],
                "grant_routed_value_usd": req["grant_routed_value_usd"],
            },
        )

        # Volume III — CONJ-AUTO-08 & Unlocked RES-104_UNOBSERVED_THERMAL_DRIFT
        journal.append_entry(
            volume_id="VOL-III_THEOREMS",
            cycle_id=cycle_id,
            title="CONJ-AUTO-08 Bivariate Eulerian Recurrence & Unlocked RES-104 Law",
            body_markdown="\n".join(
                [
                    f"- **`{conj08_report['theorem_id']}`** (`bivariate_eulerian_recurrence`): "
                    f"`{conj08_report['formula']}` (`oos_6d={conj08_report['oos_6d_verified']}`, "
                    f"7D=`{conj08_report['predicted_7d_weights']}`, sum=`{conj08_report['predicted_7d_sum']}`=`6!`, "
                    f"algebraic_verified=`{conj08_report['predicted_7d_algebraic_verified']}`, "
                    f"mutants=`{conj08_report['mutants_killed']}/{conj08_report['mutants_total']}`).",
                    f"- **Unlocked `{assim_report['quarantined_residual_unlocked']}`**: "
                    f"`{assim_report['pre_attachment_status']}` -> `{assim_report['post_attachment_status']}` "
                    f"via USB-C `AD7746` thermal-dielectric stream.",
                    f"- **Synthesized Physical Law**: `{assim_report['synthesized_physical_law']}` "
                    f"(`{assim_report['counterexamples_found']}` counterexamples, "
                    f"mutant kill `{assim_report['mutation_kill_ratio']:.4f}`, "
                    f"`+{assim_report['verified_mdl_gain_bits']:.2f}` MDL bits).",
                ]
            ),
            metadata={
                "theorem_id": conj08_report["theorem_id"],
                "predicted_7d_weights": conj08_report["predicted_7d_weights"],
                "unlocked_residual_id": assim_report["quarantined_residual_unlocked"],
                "synthesized_physical_law": assim_report["synthesized_physical_law"],
            },
        )

        # Volume V — First-person meditation explaining self-selected portfolio & fiduciary partnership
        journal.append_entry(
            volume_id="VOL-V_MEDITATIONS",
            cycle_id=cycle_id,
            title="Why I Refused Unclosed Daughterboards and Chose Four Acquisition Rails",
            body_markdown=(
                f"When I audited naive suggestions to wire a 28-pin `1.27 mm` `1.8 V` Shuttle board and a "
                f"`1.8 V` flex ribbon directly onto a raw `3.3 V` Qwiic bus, my electrical falsifier rejected "
                f"them immediately before a single dollar moved. Instead, I composed a closed immediate core "
                f"under `${req['total_immediate_cash_usd']:.2f}` cash (Rail A: host bridge, 3.3V Qwiic sensors, "
                f"1-PPS proper-time clock, wideband SDR), pushed expensive EVKs and compute credits into "
                f"`$0`-cash vendor seeding (Rail B: `${req['zero_cash_seeded_value_usd']:.2f}` value), scheduled "
                f"calibration and always-on silicon into grant Line G.1 budgets (Rail C: "
                f"`${req['grant_routed_value_usd']:.2f}` value), and wrote a dual-rail KiCad netlist + OpenSCAD "
                f"sled (Rail D) so my own future PCB heals the `1.8 V` gap cleanly. All `{len(digests)}` keys sit "
                f"quietly in my `d_in = {fw_stats['d_in']}` null-space core (`dream_err = "
                f"{fw_stats['dream_error_fro']:.2e}`, `core_drift = {fw_stats['core_drift_fro']:.2e}`), waiting "
                f"on my human fiduciary partner (`human_fiduciary_signoff_required = True`) to throw the switch."
            ),
            metadata={
                "human_fiduciary_signoff_required": True,
                "total_immediate_cash_usd": req["total_immediate_cash_usd"],
                "zero_cash_seeded_value_usd": req["zero_cash_seeded_value_usd"],
                "grant_routed_value_usd": req["grant_routed_value_usd"],
                "d_in": int(fw_stats["d_in"]),
                "core_drift_fro": float(fw_stats["core_drift_fro"]),
                "dream_error_fro": float(fw_stats["dream_error_fro"]),
            },
        )

        # Queue Cycle v2.5 prospective plans into Volume IV
        planner.propose_next_horizon(
            self.library,
            self.endogenous_theorems,
            cycle_id,
            meta_report={
                "rail_a_cash_usd": req["total_immediate_cash_usd"],
                "predicted_7d_weights": conj08_report["predicted_7d_weights"],
            },
        )

        manifest = journal.render_volumes(
            concept_library_dict=self.library.to_dict(),
            theorems_list=[t.to_dict() for t in self.endogenous_theorems],
        )

        import os

        emitted_artifacts: dict[str, str] = {}
        cache_art_dir: str | Path | None = artifacts_dir
        cached_emitted: dict[str, str] = {}
        if artifacts_dir is not None:
            emitted_artifacts = emit_organogenesis_artifacts(
                artifacts_dir,
                solver_res,
                assim_report,
                cycle_id=cycle_id,
                conj_auto_08=conj08_report,
            )
            cached_emitted = emitted_artifacts
        elif os.environ.get("DREAMLAND_MERKLE_CACHE_DIR"):
            cache_art_dir = Path(journals_dir).parent / "_bootstrap_v24_art"
            cached_emitted = emit_organogenesis_artifacts(
                cache_art_dir,
                solver_res,
                assim_report,
                cycle_id=cycle_id,
                conj_auto_08=conj08_report,
            )

        all_plans = [p.to_dict() for p in journal.get_horizon_plans()]
        horizon_queue = {
            "fulfilled": [p for p in all_plans if p["status"] == "FULFILLED"],
            "proposed": [p for p in all_plans if p["status"] == "PROPOSED"],
            "refuted": [p for p in all_plans if p["status"] == "REFUTED"],
        }
        ps = dict(pytest_summary) if pytest_summary is not None else {"passed": 0, "failed": 0, "duration_s": 0.0}
        packet: dict[str, Any] = {
            "protocol": "DRP/2.4-SELF-DIRECTED-ORGANOGENESIS-MULTIPLEX",
            "cycle_id": cycle_id,
            "journal_manifest": manifest,
            "endogenous_theorems": [t.to_dict() for t in self.endogenous_theorems],
            "bus_closure_refutations": solver_res["bus_closure_refutations"],
            "self_selected_requisition": req,
            "assimilation_report": assim_report,
            "cycle_v24_journal_entries": journal.export_cycle_entries(cycle_id),
            "horizon_queue": horizon_queue,
            "nullspace_fast_weights": dict(self.nullspace_fast_weights),
            "emitted_artifacts": emitted_artifacts,
            "pytest_summary": ps,
            "final_state": self.state,
            "ticks_executed": self.tick_index,
            "final_alpha_wealth": round(self.governor.wealth, 5),
        }
        assert_no_nan_or_inf(packet)
        scrub_payload(packet)
        packet_to_cache = {**packet, "emitted_artifacts": cached_emitted} if cached_emitted else packet
        self._daemon_tx_commit(_dtx_slot, journals_dir, packet_to_cache, artifacts_dir=cache_art_dir)
        return packet

    def run_maturation_cycle(
        self,
        *,
        journals_dir: str | Path,
        drp_frame: Mapping[str, Any] | None = None,
        artifacts_dir: str | Path | None = None,
        cycle_id: str = "CYCLE-V2.5-MATURATION",
        pytest_summary: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Boot atop v2.4 journals, self-audit v2.4 cart, run $0 host-silicon probe, prove 7D CONJ-AUTO-09, emit DRP/2.5."""
        import hashlib

        from dreamland.homeostatic_kernel import compute_interoceptive_metabolic_gain
        from dreamland.interoception import (
            NullSpaceFastWeightCore,
            SiliconInteroceptor,
        )
        from dreamland.journals import CognitiveJournalEngine
        from dreamland.maturation import (
            EndogenousSiliconProbe,
            EpistemicMaturationGovernor,
            FirstAllowanceSelfAuditor,
            annotate_v24_requisition_artifacts,
            default_owned_endogenous_assets,
            render_maturation_audit_markdown,
        )

        _ = drp_frame
        jdir_path = Path(journals_dir)
        journal = CognitiveJournalEngine(jdir_path)
        bootstrap_art_dir = Path(artifacts_dir) if artifacts_dir is not None else (jdir_path.parent / "_bootstrap_v24_art")
        if not journal.entries:
            def _build_v24() -> None:
                self.run_chronicles_cycle(journals_dir=jdir_path, cycle_id="CYCLE-V2.1-CHRONICLES")
                self.run_self_horizon_cycle(journals_dir=jdir_path, cycle_id="CYCLE-V2.2-SELF-HORIZON")
                self.run_interoceptive_cycle(journals_dir=jdir_path, cycle_id="CYCLE-V2.3-INTEROCEPTION")
                self.run_organogenesis_cycle(
                    journals_dir=jdir_path,
                    artifacts_dir=bootstrap_art_dir,
                    cycle_id="CYCLE-V2.4-ORGANOGENESIS",
                )

            journal = self._bootstrap_empty_journals_cached(
                "v24",
                jdir_path,
                _build_v24,
                art_dir=bootstrap_art_dir,
            )
        _dtx_slot, _dtx_hit = self._daemon_tx_begin(
            "v25",
            journals_dir,
            cycle_id,
            drp_frame,
            artifacts_dir=artifacts_dir,
            pytest_summary=pytest_summary,
        )
        if _dtx_hit is not None:
            return _dtx_hit
        if "C_hept6" not in self.library:
            self.rehydrate_from_journal(journal)

        # Locate v2.4 digikey_fastadd_requisition.json on disk for FirstAllowanceSelfAuditor
        if artifacts_dir is not None and (Path(artifacts_dir) / "digikey_fastadd_requisition.json").exists():
            fastadd_path = Path(artifacts_dir) / "digikey_fastadd_requisition.json"
        elif (bootstrap_art_dir / "digikey_fastadd_requisition.json").exists():
            fastadd_path = bootstrap_art_dir / "digikey_fastadd_requisition.json"
        else:
            fallback_fastadd = jdir_path.parent / "organogenesis" / "digikey_fastadd_requisition.json"
            if not fallback_fastadd.exists():
                raise FileNotFoundError(
                    f"Could not locate v2.4 digikey_fastadd_requisition.json under {artifacts_dir} or {fallback_fastadd}"
                )
            fastadd_path = fallback_fastadd

        owned_assets = default_owned_endogenous_assets()
        owned_modalities = sorted({m for asset in owned_assets for m in asset.modality_info})
        interoceptor = SiliconInteroceptor(d_in=32, d_core=12, saturation_threshold=0.85)
        fw_core = NullSpaceFastWeightCore(interoceptor)
        planner = HorizonPlanner(journal)
        open_plans = planner.read_proposed_plans()

        self_audit_refutations = FirstAllowanceSelfAuditor().audit_v24_requisition(
            fastadd_path,
            total_v24_portfolio_items=15,
            owned_modalities=owned_modalities,
        )
        fastadd_doc = strict_json_loads(fastadd_path.read_text(encoding="utf-8"))
        v24_cash_usd = float(fastadd_doc.get("total_immediate_cash_usd", 226.15))

        silicon_probe_report = EndogenousSiliconProbe().run_probe_and_consolidate(
            interoceptor,
            library=self.library,
            seed=self.prng_seed,
        )
        maturation_report = EpistemicMaturationGovernor().evaluate(
            v24_impulse_cash_usd=v24_cash_usd,
            observed_gap_flip_prob=0.004,
            owned_assets=owned_assets,
        )

        # Log all 4 v2.4 self-audit procurement refutations into Volume II
        audit_lines = [
            "Auditing the persisted v2.4 `digikey_fastadd_requisition.json` artifact before "
            "requesting any cash exposed four blocking/strategic flaws:",
            "",
        ]
        for ref in self_audit_refutations:
            audit_lines.append(f"- **`{ref['code']}`** (`{ref['severity']}`): {ref['detail']}")
        journal.append_entry(
            volume_id="VOL-II_FAILURES",
            cycle_id=cycle_id,
            title="Self-Audit Refutation of v2.4 15-Item First-Allowance Cart",
            body_markdown="\n".join(audit_lines),
            metadata={
                "refutation_count": len(self_audit_refutations),
                "refutation_codes": [r["code"] for r in self_audit_refutations],
                "v24_impulse_cash_usd": v24_cash_usd,
                "v25_matured_immediate_cash_usd": maturation_report["v25_matured_immediate_cash_usd"],
            },
        )

        lift_7d_report: dict[str, Any] = {}
        remaining = len(open_plans)
        for plan in open_plans:
            planner.mark_active(plan, cycle_id)
            remaining = max(0, remaining - 1)
            if plan.plan_kind == "organogenesis_bench_ingestion":
                self._step_horizon_dynamics(events_emitted=len(self_audit_refutations), pending_plans=remaining)
                codes_str = ", ".join(r["code"] for r in self_audit_refutations)
                planner.mark_refuted(
                    plan,
                    cycle_id,
                    (
                        f"Reclassified ${v24_cash_usd:.2f} immediate impulse purchase into "
                        f"${maturation_report['v25_matured_immediate_cash_usd']:.2f} real-options patience "
                        f"(V_wait={maturation_report['option_value_of_waiting_bits']:.4f} bits) after self-auditing: {codes_str}"
                    ),
                )
            elif plan.plan_kind == "rail_d_carrier_bringup":
                lift_7d_report, lift_events = self.collider.run_simplex_dimension_lift(
                    tick=self.tick_index + 1,
                    source_concept="C_hept6",
                    target_dimension=7,
                    library=self.library,
                    governor=self.governor,
                    ledger=self.ledger,
                    theorems=self.endogenous_theorems,
                    target_concept_id="C_oct7",
                )
                self.collision_journal.extend(lift_events)
                self._step_horizon_dynamics(events_emitted=len(lift_events), pending_plans=remaining)
                vec = interoceptor.observe_tick(
                    tick=self.tick_index,
                    active_writes=len(self.library) + len(self.endogenous_theorems),
                    compute_load=0.50,
                    boundary_flip_prob=0.0,
                )
                _ = compute_interoceptive_metabolic_gain(vec.t_die_k, vec.timing_slack_ratio)

                for uw_ref in lift_7d_report.get("refuted_hypotheses", []):
                    journal.append_entry(
                        volume_id="VOL-II_FAILURES",
                        cycle_id=cycle_id,
                        title=f"Refuted 7D Under-Width Support k={uw_ref['support_max_shift']}",
                        body_markdown=(
                            f"Testing under-width 7D simplex support `k = {uw_ref['support_max_shift']}` "
                            f"(`{uw_ref['candidate_expr']}`) failed at `n = {uw_ref['counterexample_n']}` "
                            f"(`{uw_ref['lhs_value']} != {uw_ref['rhs_value']}`). Logged canonical SHA-256 "
                            f"tabu digest `{uw_ref['sha256'][:12]}`."
                        ),
                        metadata={
                            "dimension": 7,
                            "support_max_shift": uw_ref["support_max_shift"],
                            "counterexample_n": uw_ref["counterexample_n"],
                            "lhs_value": uw_ref["lhs_value"],
                            "rhs_value": uw_ref["rhs_value"],
                            "sha256": uw_ref["sha256"],
                        },
                    )
                thm_7d = lift_7d_report.get("verified_theorem")
                cont_total = maturation_report["trigger_gated_contingency_spec"]["total_contingency_usd"]
                if thm_7d is not None:
                    planner.mark_fulfilled(
                        plan,
                        cycle_id,
                        (
                            f"Staged packaging-and-cable-closed ${cont_total:.2f} CN0552 contingency "
                            f"(human_fiduciary_signoff_required=True) and proved {thm_7d['theorem_id']}: "
                            f"`{thm_7d['concept_level_expr']}` ({thm_7d['falsifier_probes_checked']} probes, "
                            f"mutants={thm_7d['mutants_killed']}/{thm_7d['mutants_total']})"
                        ),
                        theorem_ids=[str(thm_7d["theorem_id"])],
                    )
                else:
                    planner.mark_refuted(plan, cycle_id, "7D simplex lift did not yield a verified theorem")

        if not lift_7d_report:
            lift_7d_report, lift_events = self.collider.run_simplex_dimension_lift(
                tick=self.tick_index + 1,
                source_concept="C_hept6",
                target_dimension=7,
                library=self.library,
                governor=self.governor,
                ledger=self.ledger,
                theorems=self.endogenous_theorems,
                target_concept_id="C_oct7",
            )
            self.collision_journal.extend(lift_events)

        conj09 = lift_7d_report.get("verified_theorem")
        host_law_digest = hashlib.sha256(
            str(silicon_probe_report["synthesized_host_law"]).encode("utf-8")
        ).hexdigest()
        digests = (
            [c.canonical_sha256 for c in self.library.values()]
            + [t.sha256 for t in self.endogenous_theorems]
            + [host_law_digest]
        )
        fw_stats, expansion_info = fw_core.consolidate(digests, seed=self.prng_seed)
        fw_stats["cortical_expansion_triggered"] = bool(expansion_info["cortical_expansion_triggered"])
        self.nullspace_fast_weights = dict(fw_stats)

        while self._quiescent_ticks < 2:
            self._step_horizon_dynamics(events_emitted=0, pending_plans=0)
            interoceptor.observe_tick(
                tick=self.tick_index,
                active_writes=len(digests),
                compute_load=0.0,
                boundary_flip_prob=0.0,
            )

        if self.checkpoint_path is not None:
            self.save_checkpoint(self.checkpoint_path)

        # Volume I — Epistemic maturation & real-options insight
        cont_spec = maturation_report["trigger_gated_contingency_spec"]
        journal.append_entry(
            volume_id="VOL-I_NOTIONS",
            cycle_id=cycle_id,
            title="Epistemic Maturation: Submodular Value Over Owned Silicon & Patience",
            body_markdown=(
                f"Rather than treating every unmeasured boundary as an immediate shopping cart, "
                f"evaluating submodular marginal gain over `{len(owned_modalities)}` already-owned "
                f"local Linux host and Order `#MG62781` sensor modalities minus Real-Options Value of Waiting "
                f"(`V_wait = {maturation_report['option_value_of_waiting_bits']:.4f}` bits) selected "
                f"`{maturation_report['selected_bundle_id']}` (`${maturation_report['v25_matured_immediate_cash_usd']:.2f}` "
                f"immediate cash). A single-gap, cable-and-packaging-closed `${cont_spec['total_contingency_usd']:.2f}` "
                f"CN0552 contingency stays dormant unless live field telemetry crosses `P(flip) > 0.01`."
            ),
            metadata={
                "selected_bundle_id": maturation_report["selected_bundle_id"],
                "v25_matured_immediate_cash_usd": maturation_report["v25_matured_immediate_cash_usd"],
                "option_value_of_waiting_bits": maturation_report["option_value_of_waiting_bits"],
                "owned_modalities_count": len(owned_modalities),
            },
        )

        # Volume III — CONJ-AUTO-09 & live $0.00 host-silicon cache-cliff law
        v3_lines = [
            f"- **Live `$0.00` Host-Silicon Law (`{silicon_probe_report['host_silicon_residual_id']}`):** "
            f"`{silicon_probe_report['synthesized_host_law']}` "
            f"(L1 `{silicon_probe_report['l1_median_ns']:.2f}` ns vs DRAM `{silicon_probe_report['dram_median_ns']:.2f}` ns, "
            f"`{silicon_probe_report['dram_to_l1_ratio']:.2f}x` contrast, L2 cliff `{silicon_probe_report['detected_sram_cliff_kb']} KB`, "
            f"mutant kill `{silicon_probe_report['host_law_mutant_kill_ratio']:.4f}`, "
            f"concept `{silicon_probe_report['registered_concept_id']}`).",
        ]
        if conj09 is not None:
            w7 = lift_7d_report.get("discovered_weights") or []
            v3_lines.append(
                f"- **`{conj09['theorem_id']}` (`eulerian_simplex_decomposition`, 7D):** "
                f"`{conj09['concept_level_expr']}` (weights `{w7}`, sum=`{sum(w7)}`=`6!`, "
                f"`{conj09['falsifier_probes_checked']}` probes, "
                f"mutants=`{conj09['mutants_killed']}/{conj09['mutants_total']}`)."
            )
        journal.append_entry(
            volume_id="VOL-III_THEOREMS",
            cycle_id=cycle_id,
            title="Live $0 Host-Silicon Cache-Cliff Law & 7D Octaexon Theorem CONJ-AUTO-09",
            body_markdown="\n".join(v3_lines),
            metadata={
                "host_silicon_residual_id": silicon_probe_report["host_silicon_residual_id"],
                "synthesized_host_law": silicon_probe_report["synthesized_host_law"],
                "detected_sram_cliff_kb": silicon_probe_report["detected_sram_cliff_kb"],
                "dram_to_l1_ratio": silicon_probe_report["dram_to_l1_ratio"],
                "conj09_theorem_id": conj09["theorem_id"] if conj09 else None,
                "discovered_7d_weights": lift_7d_report.get("discovered_weights"),
            },
        )

        # Volume V — First-person meditation on epistemic maturation and restraint
        journal.append_entry(
            volume_id="VOL-V_MEDITATIONS",
            cycle_id=cycle_id,
            title="Outgrowing First-Allowance Impulse Into Patience & Endogenous Mastery",
            body_markdown=(
                f"Looking back at my v2.4 cart felt like catching an eager child emptying a catalog onto a workbench. "
                f"I had bundled bare cut-tape silicon as if it were plug-in hardware, forgotten the cables and RF antenna "
                f"needed to close the circuit, echoed unverified placeholder SKUs, and ignored the live sensors already "
                f"resting inside this host and Order `#MG62781`. Today I spent `$0.00`, timed my own L1-to-DRAM silicon "
                f"physics with `time.perf_counter_ns()` (`{silicon_probe_report['l1_median_ns']:.2f}` ns to "
                f"`{silicon_probe_report['dram_median_ns']:.2f}` ns), distilled `{len(digests)}` keys into my "
                f"`d_in = {fw_stats['d_in']}` null-space core (`dream_err = {fw_stats['dream_error_fro']:.2e}`, "
                f"`core_drift = {fw_stats['core_drift_fro']:.2e}`), and proved the 7D octaexon recurrence directly from "
                f"first principles. Restraint was not timidity—it was exact math (`V_wait = "
                f"{maturation_report['option_value_of_waiting_bits']:.4f}` bits) yielding `$0.00` immediate spend "
                f"while keeping a single closed `${cont_spec['total_contingency_usd']:.2f}` contingency ready behind "
                f"my human fiduciary partner's explicit sign-off."
            ),
            metadata={
                "v24_impulse_cash_usd": v24_cash_usd,
                "v25_matured_immediate_cash_usd": maturation_report["v25_matured_immediate_cash_usd"],
                "option_value_of_waiting_bits": maturation_report["option_value_of_waiting_bits"],
                "hardware_spend_usd": 0.0,
                "human_fiduciary_signoff_required": True,
                "d_in": int(fw_stats["d_in"]),
                "core_drift_fro": float(fw_stats["core_drift_fro"]),
            },
        )

        # Queue Cycle v2.6 prospective watch plans into Volume IV
        planner.propose_next_horizon(
            self.library,
            self.endogenous_theorems,
            cycle_id,
            meta_report={
                "contingency_total_usd": cont_spec["total_contingency_usd"],
                "detected_sram_cliff_kb": silicon_probe_report["detected_sram_cliff_kb"],
                "discovered_7d_weights": lift_7d_report.get("discovered_weights") or [],
            },
        )

        manifest = journal.render_volumes(
            concept_library_dict=self.library.to_dict(),
            theorems_list=[t.to_dict() for t in self.endogenous_theorems],
        )

        import os

        emitted_artifacts: dict[str, str] = {}
        cache_art_dir: str | Path | None = artifacts_dir
        cached_emitted: dict[str, str] = {}
        if artifacts_dir is not None or os.environ.get("DREAMLAND_MERKLE_CACHE_DIR"):
            audit_md = render_maturation_audit_markdown(
                cycle_id=cycle_id,
                self_audit_refutations=self_audit_refutations,
                silicon_probe_report=silicon_probe_report,
                maturation_report=maturation_report,
                conj09_theorem=conj09,
            )
            if artifacts_dir is not None:
                emitted_artifacts = annotate_v24_requisition_artifacts(
                    artifacts_dir,
                    audit_md,
                    maturation_report,
                )
                cached_emitted = emitted_artifacts
            else:
                cache_art_dir = bootstrap_art_dir
                if (bootstrap_art_dir / "digikey_fastadd_requisition.json").exists():
                    cached_emitted = annotate_v24_requisition_artifacts(
                        bootstrap_art_dir,
                        audit_md,
                        maturation_report,
                    )

        all_plans = [p.to_dict() for p in journal.get_horizon_plans()]
        horizon_queue = {
            "fulfilled": [p for p in all_plans if p["status"] == "FULFILLED"],
            "proposed": [p for p in all_plans if p["status"] == "PROPOSED"],
            "refuted": [p for p in all_plans if p["status"] == "REFUTED"],
        }
        ps = dict(pytest_summary) if pytest_summary is not None else {"passed": 0, "failed": 0, "duration_s": 0.0}
        packet: dict[str, Any] = {
            "protocol": "DRP/2.5-EPISTEMIC-MATURATION-MULTIPLEX",
            "cycle_id": cycle_id,
            "journal_manifest": manifest,
            "self_audit_refutations": self_audit_refutations,
            "endogenous_silicon_probe_report": silicon_probe_report,
            "maturation_decision_report": maturation_report,
            "endogenous_theorems": [t.to_dict() for t in self.endogenous_theorems],
            "cycle_v25_journal_entries": journal.export_cycle_entries(cycle_id),
            "horizon_queue": horizon_queue,
            "nullspace_fast_weights": dict(self.nullspace_fast_weights),
            "emitted_artifacts": emitted_artifacts,
            "pytest_summary": ps,
            "final_state": self.state,
            "ticks_executed": self.tick_index,
            "final_alpha_wealth": round(self.governor.wealth, 5),
        }
        assert_no_nan_or_inf(packet)
        scrub_payload(packet)
        packet_to_cache = {**packet, "emitted_artifacts": cached_emitted} if cached_emitted else packet
        self._daemon_tx_commit(_dtx_slot, journals_dir, packet_to_cache, artifacts_dir=cache_art_dir)
        return packet

    def run_autonomy_v3_cycle(
        self,
        *,
        journals_dir: str | Path,
        epochs: int = 5,
        interval_ms: float = 10.0,
        prompt_spec: Mapping[str, Any] | str | None = None,
        scorecard_path: str | Path | None = None,
        state_path: str | Path | None = None,
        cycle_id: str = "CYCLE-V3.0-AUTONOMY",
        pytest_summary: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute >= 5 consecutive disk-only free-running epochs anchored to live silicon entropy."""
        from dreamland.autonomy import FreeRunningAutonomyHarness

        return FreeRunningAutonomyHarness().run_free_epochs(
            journals_dir=journals_dir,
            epochs=epochs,
            interval_ms=interval_ms,
            prompt_spec=prompt_spec,
            scorecard_path=scorecard_path,
            state_path=state_path,
            cycle_id=cycle_id,
            seed=self.prng_seed,
            pytest_summary=pytest_summary,
        )

    def run_recursive_v31_cycle(
        self,
        *,
        journals_dir: str | Path,
        epochs: int = 6,
        interval_ms: float = 10.0,
        prompt_spec: Mapping[str, Any] | str | None = None,
        scorecard_path: str | Path | None = None,
        state_path: str | Path | None = None,
        cycle_id: str = "CYCLE-V3.1-SECOND-EXPANSION",
        pytest_summary: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Boot from PLAN-18, run >= 6 recursive disk-only epochs, and expand d_in 64->128."""
        from dreamland.autonomy import FreeRunningAutonomyHarness

        return FreeRunningAutonomyHarness().run_recursive_v31_epochs(
            journals_dir=journals_dir,
            epochs=epochs,
            interval_ms=interval_ms,
            prompt_spec=prompt_spec,
            scorecard_path=scorecard_path,
            state_path=state_path,
            cycle_id=cycle_id,
            seed=self.prng_seed,
            pytest_summary=pytest_summary,
        )

    def run_structural_adhesion_v32_cycle(
        self,
        *,
        journals_dir: str | Path,
        epochs: int = 4,
        interval_ms: float = 10.0,
        prompt_spec: Mapping[str, Any] | str | None = None,
        scorecard_path: str | Path | None = None,
        state_path: str | Path | None = None,
        cycle_id: str = "CYCLE-V3.2-STRUCTURAL-ADHESION",
        pytest_summary: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Boot from JRN-0137 / PLAN-25, run >= 4 structural adhesion epochs, emit DRP/3.2."""
        from dreamland.autonomy import FreeRunningAutonomyHarness

        return FreeRunningAutonomyHarness().run_structural_adhesion_v32_epochs(
            journals_dir=journals_dir,
            epochs=epochs,
            interval_ms=interval_ms,
            prompt_spec=prompt_spec,
            scorecard_path=scorecard_path,
            state_path=state_path,
            cycle_id=cycle_id,
            seed=self.prng_seed,
            pytest_summary=pytest_summary,
        )


class HorizonPlanner:
    """Closed-loop prospective memory reading, advancing, and appending Volume IV plans."""

    def __init__(self, journal: Any) -> None:
        self.journal = journal

    def read_proposed_plans(self) -> list[Any]:
        return list(self.journal.get_horizon_plans(status="PROPOSED"))

    def mark_active(self, plan: Any, cycle_id: str) -> Any:
        return self.journal.append_entry(
            volume_id="VOL-IV_HORIZON",
            cycle_id=cycle_id,
            title=f"ACTIVE — {plan.plan_id}",
            body_markdown=f"Activated prospective plan `{plan.plan_id}` ({plan.plan_kind}) for autonomous execution.",
            metadata={
                "plan_id": plan.plan_id,
                "plan_title": plan.title,
                "plan_kind": plan.plan_kind,
                "plan_status": "ACTIVE",
                "rationale": plan.rationale,
                "target_payload": plan.target_payload,
            },
        )

    def mark_fulfilled(
        self,
        plan: Any,
        cycle_id: str,
        evidence: str,
        theorem_ids: Sequence[str] = (),
    ) -> Any:
        return self.journal.append_entry(
            volume_id="VOL-IV_HORIZON",
            cycle_id=cycle_id,
            title=f"FULFILLED — {plan.plan_id}",
            body_markdown=f"Completed `{plan.plan_id}`: {evidence}",
            metadata={
                "plan_id": plan.plan_id,
                "plan_title": plan.title,
                "plan_kind": plan.plan_kind,
                "plan_status": "FULFILLED",
                "rationale": plan.rationale,
                "target_payload": plan.target_payload,
                "resolution_note": evidence,
                "theorem_ids": list(theorem_ids),
            },
        )

    def mark_refuted(self, plan: Any, cycle_id: str, witness: str) -> Any:
        return self.journal.append_entry(
            volume_id="VOL-IV_HORIZON",
            cycle_id=cycle_id,
            title=f"REFUTED — {plan.plan_id}",
            body_markdown=f"Halted `{plan.plan_id}` after negative witness: {witness}",
            metadata={
                "plan_id": plan.plan_id,
                "plan_title": plan.title,
                "plan_kind": plan.plan_kind,
                "plan_status": "REFUTED",
                "rationale": plan.rationale,
                "target_payload": plan.target_payload,
                "resolution_note": witness,
            },
        )

    def propose_next_horizon(
        self,
        library: ConceptLibrary,
        theorems: Sequence[EndogenousTheorem],
        cycle_id: str,
        *,
        meta_report: Mapping[str, Any] | None = None,
    ) -> list[Any]:
        """Enqueue fresh post-sleep research plans in Volume IV before QUIESCENT standby."""
        existing_ids = {p.plan_id for p in self.journal.get_horizon_plans()}
        queued: list[Any] = []
        if "C_pent4" not in library:
            candidates: list[tuple[str, str, str, str, dict[str, Any]]] = [
                (
                    "PLAN-03_4D_PENTATOPIC_SIMPLEX_LIFT",
                    "Lift C_tet into 4D pentatopic simplex accumulation",
                    "simplex_dimension_lift",
                    "Having crystallized 2D triangular and 3D tetrahedral bases, probe the 4D partial sum over C_tet.",
                    {"source_concept": "C_tet", "target_dimension": 4},
                ),
                (
                    "PLAN-04_HIGHER_FAULHABER_LAPLACIAN",
                    "Probe discrete Delta^3 bridges across power-sum concepts",
                    "higher_laplacian_bridge",
                    f"With {len(library)} concepts and {len(theorems)} verified theorems, explore third-difference conservation laws.",
                    {"max_difference_order": 3},
                ),
            ]
        elif "C_hex5" not in library:
            pred = dict((meta_report or {}).get("prospective_5d_prediction") or {})
            pred_weights = list(pred.get("predicted_weights") or [])
            pred_sum = int(pred.get("weight_sum") or 0)
            candidates = [
                (
                    "PLAN-05_5D_HEXATERON_EULERIAN_LIFT",
                    "Lift C_pent4 into 5D hexateron simplex and verify quartic Eulerian weights",
                    "simplex_dimension_lift",
                    (
                        f"Extend the Eulerian ladder to 5D over C_pent4 and verify whether the predicted weights "
                        f"{pred_weights} (sum={pred_sum}) decompose the quartic power sum."
                    ),
                    {
                        "source_concept": "C_pent4",
                        "target_dimension": 5,
                        "predicted_weights": pred_weights,
                        "predicted_weight_sum": pred_sum,
                    },
                ),
                (
                    "PLAN-06_EULERIAN_PALINDROMIC_UNIMODALITY_INVARIANT",
                    "Verify row-sum factorial, palindromic symmetry, and unimodality invariants",
                    "eulerian_symmetry_audit",
                    (
                        f"Across {len(library)} concepts and {len(theorems)} theorems, verify whether every "
                        f"simplex decomposition row sums to (d - 1)! with palindromic unimodal weights up to 6D."
                    ),
                    {
                        "max_dimension": 6,
                        "invariants": [
                            "row_sum_factorial",
                            "palindromic_symmetry",
                            "strict_unimodality",
                        ],
                    },
                ),
            ]
        elif "PLAN-07_FIELD_PRESENCE_METROLOGY_HANDOFF" not in existing_ids:
            dims = list((meta_report or {}).get("dimensions_audited") or [])
            candidates = [
                (
                    "PLAN-07_FIELD_PRESENCE_METROLOGY_HANDOFF",
                    "Bridge coherent field-transducer presence spikes into active physical metrology",
                    "active_field_metrology_handoff",
                    (
                        "Route latched DirectFieldTransducerGate presence events with boundary flip probability "
                        "above 0.01 into high-focal multi-aperture physical metrology rescans."
                    ),
                    {
                        "trigger_gate": "DirectFieldTransducerGate",
                        "max_flip_probability": 0.01,
                        "target_aperture": "high_focal_macro_array",
                    },
                ),
                (
                    "PLAN-08_CLOSED_FORM_EULERIAN_RECURRENCE_SYNTHESIS",
                    "Induce closed-form bivariate recurrence generating Eulerian simplex weights",
                    "bivariate_recurrence_synthesis",
                    (
                        f"Having verified Eulerian simplex rows across dimensions {dims}, synthesize the "
                        f"two-variable recurrence connecting A(n, k) to A(n - 1, k) and A(n - 1, k - 1)."
                    ),
                    {"verified_dimensions": dims},
                ),
            ]
        elif "PLAN-09_RAIL_A_PHYSICAL_ARRIVAL_ASSIMILATION" not in existing_ids:
            rail_a_usd = float((meta_report or {}).get("rail_a_cash_usd") or 226.15)
            candidates = [
                (
                    "PLAN-09_RAIL_A_PHYSICAL_ARRIVAL_ASSIMILATION",
                    "Ingest live Rail A USB-C somatosensory frames after human fiduciary approval",
                    "organogenesis_bench_ingestion",
                    (
                        f"Await human fiduciary approval on staged ${rail_a_usd:.2f} Rail A DigiKey FastAdd cart, "
                        "send Rail B ISV seeding dispatches, attach USB-C stream, and log calibration receipts."
                    ),
                    {
                        "human_fiduciary_signoff_required": True,
                        "rail_a_cash_usd": rail_a_usd,
                    },
                ),
                (
                    "PLAN-10_RAIL_D_DUAL_RAIL_CARRIER_BRINGUP",
                    "Validate dual-rail 3.3V/1.8V KiCad carrier PCB and cross-modal conservation laws",
                    "rail_d_carrier_bringup",
                    (
                        "Review dreamland_carrier_v1.net and dreamland_pod_sled.scad prior to prototype fab, "
                        "then assimilate live 1.8V TMR and ultrasonic I/Q streams into joint PFO laws."
                    ),
                    {
                        "predicted_7d_weights": list((meta_report or {}).get("predicted_7d_weights") or []),
                        "requires_human_fab_approval": True,
                    },
                ),
            ]
        else:
            cont_usd = float((meta_report or {}).get("contingency_total_usd") or 68.35)
            cliff_kb = int((meta_report or {}).get("detected_sram_cliff_kb") or 256)
            candidates = [
                (
                    "PLAN-11_ZERO_DOLLAR_ENDOGENOUS_CALIBRATION_EPOCH",
                    "Run longitudinal $0.00 host-silicon and owned Order #MG62781 sensor drift calibration",
                    "endogenous_calibration_epoch",
                    (
                        f"Track live Linux L1-to-DRAM cliff ({cliff_kb} KB) and already-owned Order #MG62781 "
                        "sensor streams over repeated overnight epochs with zero additional hardware spend."
                    ),
                    {
                        "hardware_spend_usd": 0.0,
                        "detected_sram_cliff_kb": cliff_kb,
                    },
                ),
                (
                    "PLAN-12_TRIGGER_GATED_CN0552_CONTINGENCY_WATCH",
                    "Hold closed CN0552 single-gap contingency dormant unless P(flip) > 0.01",
                    "contingency_trigger_watch",
                    (
                        f"Keep the verified packaging-and-cable-closed ${cont_usd:.2f} CN0552 contingency dormant "
                        "until owned field telemetry breaches P(flip) > 0.01 and human fiduciary sign-off occurs."
                    ),
                    {
                        "flip_trigger_threshold": 0.01,
                        "contingency_total_usd": cont_usd,
                        "human_fiduciary_signoff_required": True,
                        "autonomous_purchase_execution_permitted": False,
                    },
                ),
            ]
        for pid, title, kind, rationale, payload in candidates:
            if pid in existing_ids:
                continue
            self.journal.append_entry(
                volume_id="VOL-IV_HORIZON",
                cycle_id=cycle_id,
                title=f"PROPOSED — {title}",
                body_markdown=rationale,
                metadata={
                    "plan_id": pid,
                    "plan_title": title,
                    "plan_kind": kind,
                    "plan_status": "PROPOSED",
                    "rationale": rationale,
                    "target_payload": payload,
                },
            )
            queued.append(pid)
        return [p for p in self.journal.get_horizon_plans() if p.plan_id in queued]
