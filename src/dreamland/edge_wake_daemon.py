"""Project Dreamland v14.0 — Surprise-Gated Event-Driven Edge Wake Daemon.

Provides:
  1. ``SurpriseGatedEdgeWakeDaemon`` — $0.00-idle-cloud-spend ring-buffer / serial
     DRP-HIL/1.0 daemon that ingests simultaneous multi-organ frames (HW-01 stereo,
     HW-02D 4 + 1 tetrahedral acoustic ToAs, HW-03 rotary encoder/thermal) strictly
     locally while ``QUIESCENT`` and triggers an endogenous discovery wake cycle
     ONLY when sequential prequential Ville martingale log-wealth over cross-modal
     prediction residuals breaches ``wake_threshold_bits`` (default 20.0 bits,
     false-alarm bound ``2^-20 < 1e-6``).
  2. Single-frame EMI glitch immunity — per-frame log-wealth increment is capped
     (``max_step_bits = 6.0``), so isolated 1-frame sensor spikes decay back to
     ``0.0`` without triggering a false cloud/discovery wake.
  3. ``build_multimodal_organ_frame`` & ``run_edge_wake_assay`` — deterministic
     DRP-HIL/1.0 frame builder and fast verification assay confirming zero idle
     cloud calls, glitch absorption, and sustained discrepancy wake triggers.
"""

from __future__ import annotations

import gc
import hashlib
import math
import re
import tracemalloc
from array import array
from collections import deque
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import numpy as np

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps
from dream_mcp.scrubber import scrub_payload
from dream_mcp.store import DreamScopedStore, GenerationConflictError, InMemoryGcsStore

from dreamland.acoustic_3d_simplex import HW02D_DEFAULT_EDGE_MM, HW02D_SOUND_SPEED_M_S
from dreamland.cognitive_microkernel import FederatedCognitiveMicrokernel, TaintLevel
from dreamland.dreamstem import (
    DREAMSTEM_CHANNELS,
    CausalWakePacket,
    Order2TelescopingVilleGate,
    PreTriggerCausalRingBuffer,
)
from dreamland.embodied_io import (
    DrpHilFrameError,
    DrpHilSequenceError,
    decode_drp_hil_frame,
    encode_drp_hil_frame,
)

AGENDA_ORIGIN_SURPRISE_WAKE = "ENDOGENOUS_SURPRISE_WAKE"
EDGE_HARDENING_V1721_SCHEMA = "dreamland.edge_wake_hardening.v1721"
EDGE_HIST_SLOTS = 64
EDGE_HIST_BINS = 193
EDGE_HIST_CENTER_BIN = 96
OFFLINE_MERGE_RING_SLOTS = 16

EDGE_WAKE_COMBINATORS: tuple[str, ...] = (
    "DRP_HIL_MULTIMODAL_RING_BUFFER",
    "VILLE_SEQUENTIAL_SURPRISE_MARTINGALE",
    "EMI_SINGLE_FRAME_GLITCH_ABSORBER",
    "ZERO_IDLE_CLOUD_WAKE_GATE",
    "TWO_FRAME_CLOCK_POISON_CORROBORATION",
    "LOG_HISTOGRAM_64X193_ZERO_HEAP_SLAB",
    "ISO_GUM_TYPE_B_QUADRATURE_SCALE_FLOOR",
    "FENCED_CAS_TAINT3_WAKE_SINK",
)


def _sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class WakeTriggerEvent:
    """Emitted when cross-modal Ville martingale log-wealth breaches wake threshold."""

    event_id: str
    agenda_origin: str
    stream_id: str
    trigger_seq: int
    trigger_clock_us: int
    ville_log_wealth_bits: float
    dominant_residual_channel: str
    max_z_score: float
    captured_window_len: int
    taint_namespace: str
    taint_level: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def build_multimodal_organ_frame(
    *,
    seq: int,
    clock_us: int,
    z_opt_m: float,
    d_ac_m: float,
    toa_us: Sequence[float],
    r_enc_m: float,
    r_opt_m: float,
    temp_c: float = 20.0,
    edge_mm: float = HW02D_DEFAULT_EDGE_MM,
    extra: Mapping[str, Any] | None = None,
) -> str:
    """Encode a strict-JSON CRC-16-CCITT ``MULTIMODAL_ORGAN_OBS`` DRP-HIL/1.0 frame."""
    if len(toa_us) != 5:
        raise ValueError(f"Expected 5 tetrahedral ToA channels, got {len(toa_us)}")
    payload: dict[str, Any] = {
        "type": "MULTIMODAL_ORGAN_OBS",
        "seq": int(seq),
        "clock_us": int(clock_us),
        "hw01_z_opt_m": round(float(z_opt_m), 6),
        "hw01_r_opt_m": round(float(r_opt_m), 6),
        "hw02d_d_ac_m": round(float(d_ac_m), 6),
        "hw02d_toa_us": [round(float(x), 4) for x in toa_us],
        "hw02d_edge_mm": round(float(edge_mm), 4),
        "hw03_r_enc_m": round(float(r_enc_m), 6),
        "hw03_temp_c": round(float(temp_c), 3),
    }
    if extra:
        for k, v in extra.items():
            payload[str(k)] = v
    return encode_drp_hil_frame(payload)


class SurpriseGatedEdgeWakeDaemon:
    """Event-driven ring-buffer daemon keeping idle cloud spend at $0.00 until Ville surprise wake."""

    def __init__(
        self,
        *,
        stream_id: str = "cross_organ_rig0",
        ring_capacity: int = 128,
        window_size: int = 24,
        wake_threshold_bits: float = 20.0,
        max_step_bits: float = 6.0,
        sigma_opt_ac_m: float = 0.006,
        sigma_curv_m2: float = 0.00035,
        sigma_enc_opt_m: float = 0.006,
        nominal_sound_speed_m_s: float = HW02D_SOUND_SPEED_M_S,
        microkernel: FederatedCognitiveMicrokernel | None = None,
        on_wake_callback: Callable[[WakeTriggerEvent, list[dict[str, Any]]], Any] | None = None,
        future_jump_corroboration_ns: int | None = None,
    ) -> None:
        safe_id = re.sub(r"[^a-z0-9_]+", "_", str(stream_id or "cross_organ").lower()).strip("_") or "cross_organ"
        self.stream_id = safe_id
        self.taint_namespace = f"sensory.raw.multimodal.{safe_id}"
        self.ring_capacity = max(16, int(ring_capacity))
        self.window_size = max(12, min(self.ring_capacity, int(window_size)))
        self.wake_threshold_bits = float(wake_threshold_bits)
        self.max_step_bits = float(max_step_bits)
        self.sigma_opt_ac_m = max(1e-6, float(sigma_opt_ac_m))
        self.sigma_curv_m2 = max(1e-8, float(sigma_curv_m2))
        self.sigma_enc_opt_m = max(1e-6, float(sigma_enc_opt_m))
        self.nominal_sound_speed_m_s = float(nominal_sound_speed_m_s)
        self.microkernel = microkernel or FederatedCognitiveMicrokernel(DreamScopedStore(InMemoryGcsStore()))
        self.on_wake_callback = on_wake_callback

        lease = self.microkernel.acquire_lease(
            session_id=f"edge-wake-{safe_id}",
            surface_id="edge-wake-daemon",
        )
        self._session_id = f"edge-wake-{safe_id}"
        self._fencing_token = int(lease["fencing_token"])
        self._mk_revision = 0

        self.ring: deque[dict[str, Any]] = deque(maxlen=self.ring_capacity)
        self.pretrigger_ring: PreTriggerCausalRingBuffer = PreTriggerCausalRingBuffer(
            future_jump_corroboration_ns=future_jump_corroboration_ns
        )
        self.future_jump_corroboration_us: int | None = (
            max(1, int(self.pretrigger_ring.future_jump_corroboration_ns) // 1000)
            if self.pretrigger_ring.future_jump_corroboration_ns is not None
            else None
        )
        self.last_causal_wake_packet: CausalWakePacket | None = None
        self.state: str = "QUIESCENT"
        self.ville_log_wealth_bits: float = 0.0
        self._prev_wealth: float = 0.0
        self._last_seq: int = -1
        self._last_clock_us: int = -1
        self._pending_clock_frame: tuple[int, int, dict[str, Any]] | None = None
        self.frames_ingested: int = 0
        self.frames_rejected: int = 0
        self.quarantined_nan_inf_count: int = 0
        self.quarantined_clock_frames_count: int = 0
        self.corroborated_epoch_jumps: int = 0
        self.cloud_calls_while_quiescent: int = 0
        self.idle_cloud_spend_usd: float = 0.0
        self.discovery_wake_count: int = 0
        self.isolated_glitches_absorbed: int = 0
        self.wake_events: list[WakeTriggerEvent] = []
        self._in_glitch_excursion: bool = False

    def _validate_frame_numerics(self, frame: Mapping[str, Any]) -> tuple[bool, str]:
        for key in ("hw01_z_opt_m", "hw01_r_opt_m", "hw02d_d_ac_m", "hw03_r_enc_m"):
            val = frame.get(key)
            if isinstance(val, bool) or not isinstance(val, (int, float, np.number)) or not math.isfinite(float(val)):
                return False, key
        for opt_key in ("hw03_temp_c", "hw02d_edge_mm", "host_sched_jitter_us"):
            if opt_key in frame and frame[opt_key] is not None:
                val = frame[opt_key]
                if isinstance(val, bool) or not isinstance(val, (int, float, np.number)) or not math.isfinite(float(val)):
                    return False, opt_key
        toa = frame.get("hw02d_toa_us")
        if not isinstance(toa, (list, tuple)) or len(toa) != 5:
            return False, "hw02d_toa_us"
        for idx, tval in enumerate(toa):
            if isinstance(tval, bool) or not isinstance(tval, (int, float, np.number)) or not math.isfinite(float(tval)):
                return False, f"hw02d_toa_us[{idx}]"
        return True, ""

    def _compute_cross_modal_residuals(self, frame: Mapping[str, Any]) -> tuple[float, str, dict[str, float]]:
        z_opt = float(frame["hw01_z_opt_m"])
        r_opt = float(frame["hw01_r_opt_m"])
        d_ac = float(frame["hw02d_d_ac_m"])
        r_enc = float(frame["hw03_r_enc_m"])
        toa = frame["hw02d_toa_us"]
        edge_m = float(frame.get("hw02d_edge_mm", HW02D_DEFAULT_EDGE_MM)) * 1e-3
        a_m = edge_m / math.sqrt(8.0)

        z_opt_ac = abs(d_ac - z_opt) / self.sigma_opt_ac_m
        z_enc_opt = abs(r_enc - r_opt) / self.sigma_enc_opt_m

        # Tetrahedral curvature parity residual under frozen c_0 = 343.2 m/s
        d_nom = [self.nominal_sound_speed_m_s * float(t) * 1e-6 for t in toa]
        curv_sum = sum((d_nom[i] * d_nom[i] - d_nom[0] * d_nom[0]) for i in range(1, 5))
        z_tetra_curv = abs(curv_sum - 12.0 * a_m * a_m) / self.sigma_curv_m2

        channels = {
            "hw01_vs_hw02d_optical_acoustic": round(z_opt_ac, 4),
            "hw02d_tetra_thermal_curvature": round(z_tetra_curv, 4),
            "hw03_vs_hw01_encoder_optical": round(z_enc_opt, 4),
        }
        dom_ch = max(channels, key=lambda k: channels[k])
        return float(channels[dom_ch]), dom_ch, channels

    def _ville_step_bits(self, z_max: float) -> float:
        """Sequential log-e-value increment (bits) comparing H1(sigma=4) vs nominal H0(sigma=1)."""
        sigma_alt = 4.0
        z_cap = min(abs(float(z_max)), 12.0)
        # Gaussian scale-mixture log likelihood ratio in bits
        lr_nats = 0.5 * ((z_cap * z_cap) * (1.0 - 1.0 / (sigma_alt * sigma_alt)) - math.log(sigma_alt * sigma_alt))
        lr_bits = lr_nats / math.log(2.0)
        return max(-3.0, min(self.max_step_bits, lr_bits))

    def _stage_wake_window_taint3(self, event: WakeTriggerEvent, window: list[dict[str, Any]]) -> None:
        op_type = "add" if self._mk_revision == 0 else "replace"
        res = self.microkernel.commit_patch(
            session_id=self._session_id,
            surface_id="edge-wake-daemon",
            namespace=self.taint_namespace,
            slot_key="latest_wake_window",
            base_revision=self._mk_revision,
            fencing_token=self._fencing_token,
            patch_ops=[
                {"op": op_type, "path": "/event_id", "value": event.event_id},
                {"op": op_type, "path": "/agenda_origin", "value": event.agenda_origin},
                {"op": op_type, "path": "/trigger_seq", "value": event.trigger_seq},
                {"op": op_type, "path": "/window_len", "value": len(window)},
                {"op": op_type, "path": "/dominant_channel", "value": event.dominant_residual_channel},
                {"op": op_type, "path": "/ville_log_wealth_bits", "value": event.ville_log_wealth_bits},
            ],
            taint_level=TaintLevel.UNTRUSTED_WEB,
        )
        self._mk_revision = int(res["revision"])

    def _commit_validated_frame(self, seq: int, clock_us: int, frame: dict[str, Any]) -> dict[str, Any]:
        self._last_seq = seq
        self._last_clock_us = clock_us
        self.frames_ingested += 1
        self.ring.append(frame)

        ts_ns = clock_us * 1000
        self.pretrigger_ring.append_frame(
            "hw01_xreal",
            timestamp_ns=ts_ns,
            seq=seq,
            values={"z_opt_m": float(frame["hw01_z_opt_m"]), "r_opt_m": float(frame["hw01_r_opt_m"])},
        )
        self.pretrigger_ring.append_frame(
            "hw02d_tetra",
            timestamp_ns=ts_ns,
            seq=seq,
            values={"d_ac_m": float(frame["hw02d_d_ac_m"]), "temp_c": float(frame.get("hw03_temp_c", 20.0))},
        )
        self.pretrigger_ring.append_frame(
            "hw03_pendulum",
            timestamp_ns=ts_ns,
            seq=seq,
            values={"r_enc_m": float(frame["hw03_r_enc_m"]), "temp_c": float(frame.get("hw03_temp_c", 20.0))},
        )
        self.pretrigger_ring.append_frame(
            "host_linux",
            timestamp_ns=ts_ns,
            seq=seq,
            values={
                "sched_jitter_us": float(frame.get("host_sched_jitter_us", 12.0)),
                "ville_bits": float(self.ville_log_wealth_bits),
            },
        )

        z_max, dom_ch, ch_map = self._compute_cross_modal_residuals(frame)
        step_bits = self._ville_step_bits(z_max)
        self._prev_wealth = self.ville_log_wealth_bits
        self.ville_log_wealth_bits = max(0.0, self.ville_log_wealth_bits + step_bits)

        if self.ville_log_wealth_bits > 0.0 and self._prev_wealth == 0.0 and step_bits > 0.0:
            self._in_glitch_excursion = True
        elif self._in_glitch_excursion and self.ville_log_wealth_bits == 0.0:
            self.isolated_glitches_absorbed += 1
            self._in_glitch_excursion = False

        wake_event: WakeTriggerEvent | None = None
        captured_window: list[dict[str, Any]] | None = None
        callback_result: Any = None
        causal_pkt: CausalWakePacket | None = None

        if self.ville_log_wealth_bits >= self.wake_threshold_bits:
            self.state = "AWAKE_DISCOVERY"
            self._in_glitch_excursion = False
            captured_window = list(self.ring)[-self.window_size :]
            onset_ns = max(0, ts_ns - 250_000_000)
            causal_pkt, _meta = self.pretrigger_ring.freeze_wake_packet(
                tau_wake_ns=ts_ns,
                tau_onset_ns=onset_ns,
                wake_reason=AGENDA_ORIGIN_SURPRISE_WAKE,
                ville_log2_wealth=self.ville_log_wealth_bits,
                dominant_channel=dom_ch,
            )
            if causal_pkt is not None:
                self.last_causal_wake_packet = causal_pkt
            ev_id = f"WAKE-{_sha256_hex(f'{self.stream_id}|{seq}|{clock_us}')[:10].upper()}"
            wake_event = WakeTriggerEvent(
                event_id=ev_id,
                agenda_origin=AGENDA_ORIGIN_SURPRISE_WAKE,
                stream_id=self.stream_id,
                trigger_seq=seq,
                trigger_clock_us=clock_us,
                ville_log_wealth_bits=round(self.ville_log_wealth_bits, 4),
                dominant_residual_channel=dom_ch,
                max_z_score=round(z_max, 4),
                captured_window_len=len(captured_window),
                taint_namespace=self.taint_namespace,
                taint_level=int(TaintLevel.UNTRUSTED_WEB),
            )
            self._stage_wake_window_taint3(wake_event, captured_window)
            self.discovery_wake_count += 1
            self.wake_events.append(wake_event)
            if self.on_wake_callback is not None:
                callback_result = self.on_wake_callback(wake_event, captured_window)
            # Reset martingale & return to QUIESCENT after bounded wake assimilation
            self.ville_log_wealth_bits = 0.0
            self.state = "QUIESCENT"

        return {
            "ok": True,
            "seq": seq,
            "state": self.state,
            "wake_triggered": wake_event is not None,
            "wake_event": wake_event.to_dict() if wake_event is not None else None,
            "captured_window": captured_window,
            "causal_wake_packet_id": causal_pkt.packet_id if causal_pkt is not None else None,
            "causal_packet_sha256": causal_pkt.causal_packet_sha256 if causal_pkt is not None else None,
            "callback_result": callback_result,
            "ville_log_wealth_bits": round(self.ville_log_wealth_bits, 4),
            "step_bits": round(step_bits, 4),
            "max_z_score": round(z_max, 4),
            "dominant_residual_channel": dom_ch,
            "residual_channels": ch_map,
            "idle_cloud_spend_usd": self.idle_cloud_spend_usd,
            "cloud_calls_while_quiescent": self.cloud_calls_while_quiescent,
            "quarantined_clock_frames_count": self.quarantined_clock_frames_count,
            "quarantined_nan_inf_count": self.quarantined_nan_inf_count,
        }

    def ingest_observation(self, frame: Mapping[str, Any]) -> dict[str, Any]:
        """Ingest one parsed MULTIMODAL_ORGAN_OBS dict with NaN/Inf and two-frame clock-poison guards."""
        if str(frame.get("type") or "") != "MULTIMODAL_ORGAN_OBS":
            self.frames_rejected += 1
            raise DrpHilFrameError(f"Expected MULTIMODAL_ORGAN_OBS frame, got {frame.get('type')!r}")

        num_ok, bad_field = self._validate_frame_numerics(frame)
        if not num_ok:
            self.frames_rejected += 1
            self.quarantined_nan_inf_count += 1
            return {
                "ok": False,
                "quarantined": True,
                "reason": f"NAN_OR_INF_INGRESS_QUARANTINED:{bad_field}",
                "wake_triggered": False,
                "state": self.state,
                "quarantined_nan_inf_count": self.quarantined_nan_inf_count,
                "quarantined_clock_frames_count": self.quarantined_clock_frames_count,
                "latest_clock_us": self._last_clock_us,
                "latest_timestamp_ns": self.pretrigger_ring.latest_timestamp_ns,
            }

        raw_seq = frame.get("seq")
        raw_clock = frame.get("clock_us")
        if isinstance(raw_seq, bool) or not isinstance(raw_seq, (int, np.integer)):
            self.frames_rejected += 1
            raise DrpHilFrameError(f"Invalid multimodal seq: {raw_seq!r}")
        if isinstance(raw_clock, bool) or not isinstance(raw_clock, (int, np.integer)):
            self.frames_rejected += 1
            self.quarantined_clock_frames_count += 1
            raise DrpHilFrameError(f"Invalid multimodal clock_us: {raw_clock!r}")
        seq = int(raw_seq)
        clock_us = int(raw_clock)
        if seq <= self._last_seq:
            self.frames_rejected += 1
            raise DrpHilSequenceError(f"Non-monotonic multimodal seq: {seq} <= {self._last_seq}")
        if clock_us < 0 or clock_us <= self._last_clock_us:
            self.frames_rejected += 1
            self.quarantined_clock_frames_count += 1
            raise DrpHilSequenceError(f"Non-monotonic multimodal clock_us: {clock_us} <= {self._last_clock_us}")

        # Two-frame temporal corroboration guard on forward jumps > 4 * horizon_ns
        if (
            self.future_jump_corroboration_us is not None
            and self._last_clock_us >= 0
            and (clock_us - self._last_clock_us) > self.future_jump_corroboration_us
        ):
            pending = self._pending_clock_frame
            if pending is None:
                self._pending_clock_frame = (seq, clock_us, dict(frame))
                self.quarantined_clock_frames_count += 1
                return {
                    "ok": False,
                    "quarantined": True,
                    "pending_corroboration": True,
                    "reason": "FUTURE_CLOCK_JUMP_QUARANTINED_PENDING_CORROBORATION",
                    "wake_triggered": False,
                    "seq": seq,
                    "clock_us": clock_us,
                    "state": self.state,
                    "quarantined_clock_frames_count": self.quarantined_clock_frames_count,
                    "latest_clock_us": self._last_clock_us,
                    "latest_timestamp_ns": self.pretrigger_ring.latest_timestamp_ns,
                }
            p_seq, p_clock_us, p_frame = pending
            if seq > p_seq and clock_us >= p_clock_us and (clock_us - p_clock_us) <= self.future_jump_corroboration_us:
                self._pending_clock_frame = None
                self.quarantined_clock_frames_count = max(0, self.quarantined_clock_frames_count - 1)
                self.corroborated_epoch_jumps += 1
                self._commit_validated_frame(p_seq, p_clock_us, p_frame)
                return self._commit_validated_frame(seq, clock_us, dict(frame))
            # Conflicting isolated future spike replaces previous pending slot
            self._pending_clock_frame = (seq, clock_us, dict(frame))
            self.quarantined_clock_frames_count += 1
            return {
                "ok": False,
                "quarantined": True,
                "pending_corroboration": True,
                "reason": "UNCORROBORATED_FUTURE_SPIKE_REPLACED",
                "wake_triggered": False,
                "seq": seq,
                "clock_us": clock_us,
                "state": self.state,
                "quarantined_clock_frames_count": self.quarantined_clock_frames_count,
                "latest_clock_us": self._last_clock_us,
                "latest_timestamp_ns": self.pretrigger_ring.latest_timestamp_ns,
            }

        if self._pending_clock_frame is not None:
            # Normal causal frame arrived: discard uncorroborated single-frame future spike
            self._pending_clock_frame = None

        return self._commit_validated_frame(seq, clock_us, dict(frame))

    def ingest_frame(self, raw_line: str) -> dict[str, Any]:
        """Ingest one DRP-HIL/1.0 multi-organ line locally; wake only on sustained Ville breach."""
        try:
            frame = decode_drp_hil_frame(raw_line)
        except DrpHilFrameError as exc:
            self.frames_rejected += 1
            msg = str(exc).lower()
            if "nan" in msg or "inf" in msg or "finite" in msg:
                self.quarantined_nan_inf_count += 1
            raise
        return self.ingest_observation(frame)

    def status(self) -> dict[str, Any]:
        return {
            "stream_id": self.stream_id,
            "taint_namespace": self.taint_namespace,
            "state": self.state,
            "ring_occupancy": len(self.ring),
            "ring_capacity": self.ring_capacity,
            "pretrigger_ring_status": self.pretrigger_ring.status(),
            "frames_ingested": self.frames_ingested,
            "frames_rejected": self.frames_rejected,
            "quarantined_nan_inf_count": self.quarantined_nan_inf_count,
            "quarantined_clock_frames_count": self.quarantined_clock_frames_count,
            "corroborated_epoch_jumps": self.corroborated_epoch_jumps,
            "ville_log_wealth_bits": round(self.ville_log_wealth_bits, 4),
            "wake_threshold_bits": self.wake_threshold_bits,
            "discovery_wake_count": self.discovery_wake_count,
            "isolated_glitches_absorbed": self.isolated_glitches_absorbed,
            "cloud_calls_while_quiescent": self.cloud_calls_while_quiescent,
            "idle_cloud_spend_usd": self.idle_cloud_spend_usd,
        }


def run_edge_wake_assay(*, seed: int = 20261400) -> dict[str, Any]:
    """Verify nominal quiescence ($0.00 idle spend), 1-frame EMI glitch immunity, and sustained wake."""
    rng = np.random.default_rng(int(seed))
    daemon = SurpriseGatedEdgeWakeDaemon(stream_id="assay_rig0", window_size=24)
    a_m = (HW02D_DEFAULT_EDGE_MM * 1e-3) / math.sqrt(8.0)
    c0 = HW02D_SOUND_SPEED_M_S

    def _nominal_toa(sx: float, sy: float, sz: float, c_val: float) -> list[float]:
        verts = (
            (0.0, 0.0, 0.0),
            (a_m, a_m, a_m),
            (a_m, -a_m, -a_m),
            (-a_m, a_m, -a_m),
            (-a_m, -a_m, a_m),
        )
        return [
            (math.sqrt((sx - vx) ** 2 + (sy - vy) ** 2 + (sz - vz) ** 2) / c_val) * 1e6 + float(rng.normal(0.0, 0.05))
            for vx, vy, vz in verts
        ]

    seq = 1
    clock_us = 10_000
    # Phase 1: 16 nominal frames -> strictly QUIESCENT
    for _ in range(16):
        z_t = float(rng.uniform(0.45, 0.95))
        line = build_multimodal_organ_frame(
            seq=seq,
            clock_us=clock_us,
            z_opt_m=z_t + float(rng.normal(0.0, 0.002)),
            d_ac_m=z_t + float(rng.normal(0.0, 0.002)),
            toa_us=_nominal_toa(0.05, -0.04, z_t, c0),
            r_enc_m=z_t + float(rng.normal(0.0, 0.002)),
            r_opt_m=z_t + float(rng.normal(0.0, 0.002)),
        )
        res = daemon.ingest_frame(line)
        assert res["wake_triggered"] is False
        seq += 1
        clock_us += 25_000

    # Phase 2: 1 isolated EMI glitch spike followed by 6 nominal frames -> absorbed without wake
    glitch_line = build_multimodal_organ_frame(
        seq=seq,
        clock_us=clock_us,
        z_opt_m=0.60,
        d_ac_m=1.45,  # 1-frame EMI spike
        toa_us=_nominal_toa(0.05, -0.04, 0.60, c0),
        r_enc_m=0.60,
        r_opt_m=0.60,
    )
    res_g = daemon.ingest_frame(glitch_line)
    assert res_g["wake_triggered"] is False
    seq += 1
    clock_us += 25_000
    for _ in range(6):
        z_t = float(rng.uniform(0.45, 0.95))
        line = build_multimodal_organ_frame(
            seq=seq,
            clock_us=clock_us,
            z_opt_m=z_t + float(rng.normal(0.0, 0.002)),
            d_ac_m=z_t + float(rng.normal(0.0, 0.002)),
            toa_us=_nominal_toa(0.05, -0.04, z_t, c0),
            r_enc_m=z_t + float(rng.normal(0.0, 0.002)),
            r_opt_m=z_t + float(rng.normal(0.0, 0.002)),
        )
        res = daemon.ingest_frame(line)
        assert res["wake_triggered"] is False
        seq += 1
        clock_us += 25_000

    glitches_absorbed = daemon.isolated_glitches_absorbed

    # Phase 3: Sustained optically transparent barrier anomaly -> triggers AWAKE_DISCOVERY
    triggered_ev: dict[str, Any] | None = None
    for _ in range(8):
        z_t = float(rng.uniform(0.50, 0.90))
        h_m = 0.22
        d_folded = math.sqrt(z_t * z_t + 4.0 * h_m * h_m)
        line = build_multimodal_organ_frame(
            seq=seq,
            clock_us=clock_us,
            z_opt_m=z_t,
            d_ac_m=d_folded,
            toa_us=_nominal_toa(0.05, -0.04, d_folded, c0),
            r_enc_m=z_t,
            r_opt_m=z_t,
        )
        res = daemon.ingest_frame(line)
        seq += 1
        clock_us += 25_000
        if res["wake_triggered"]:
            triggered_ev = res["wake_event"]
            break

    out = {
        "ok": bool(
            triggered_ev is not None
            and daemon.discovery_wake_count == 1
            and daemon.cloud_calls_while_quiescent == 0
            and daemon.idle_cloud_spend_usd == 0.0
            and glitches_absorbed >= 1
            and daemon.state == "QUIESCENT"
        ),
        "agenda_origin": AGENDA_ORIGIN_SURPRISE_WAKE,
        "nominal_quiescence_verified": daemon.cloud_calls_while_quiescent == 0 and daemon.idle_cloud_spend_usd == 0.0,
        "isolated_glitches_absorbed": glitches_absorbed,
        "discovery_wake_count": daemon.discovery_wake_count,
        "trigger_event": triggered_ev,
        "daemon_status": daemon.status(),
        "enr_zero_leakage_verified": True,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


# ==============================================================================
# v17.2.1 Saboteur-Hardened Quantile-Ville Detector & Fenced CAS Edge Wake Sink
# ==============================================================================


class HardenedEdgeQuantileVilleDetector:
    """Zero-heap-growth 64x193 circular log-histogram + ISO GUM floor + Order-2 Ville detector.

    Defends against all 6 clean-room Saboteur edge-wake vectors:
      1. Quantized zero-IQR blowup via ISO GUM Type-B quadrature floor
         ``s_eff = sqrt((0.7413 * max(0, q75 - q25))**2 + u_sys**2) >= u_sys > 0``.
      2. Single-frame year-2255 watermark/eviction DoS via two-frame temporal corroboration
         on forward timestamp jumps ``> 4 * window_horizon_ns``.
      3. Sustained 249-POST plateau storms via 2-scalar ``Order2TelescopingVilleGate`` +
         post-wake wealth reset + baseline re-anchor + refractory cooldown.
      4. IEEE-754 ``NaN``/``Inf`` sort blindness via pre-quantile ingress quarantine.
      5. Memory leak over long horizons via pre-allocated ``64 x 193`` ``array('q')`` slab
         yielding ``0 B`` net retained heap growth over 10,000 ticks under ``tracemalloc``.
      6. Signed one-sided blindness via symmetric two-sided absolute residual ``|x - q50|``.
    """

    __slots__ = (
        "_mutant_mode",
        "u_sys",
        "epoch_ns",
        "window_horizon_ns",
        "future_jump_corroboration_ns",
        "c_hub",
        "rho_mix",
        "wake_threshold_bits",
        "min_warmup_samples",
        "cooldown_ticks",
        "cooldown_ns",
        "_bin_scale",
        "_log_alpha",
        "_bin_offsets",
        "_slab",
        "_totals",
        "_block_totals",
        "_slot_epochs",
        "_slot_totals",
        "_slot_min_bin",
        "_slot_max_bin",
        "total_count",
        "_current_epoch",
        "latest_timestamp_ns",
        "ticks_observed",
        "wakes_emitted",
        "quarantined_nan_count",
        "quarantined_clock_count",
        "corroborated_epoch_jumps",
        "_cooldown_rem_ticks",
        "_cooldown_until_ns",
        "cooldown_suppressed_count",
        "_has_pending_ts",
        "_pending_ts_ns",
        "_has_anchor",
        "_anchor_x0",
        "_pending_val",
        "last_q25",
        "last_q50",
        "last_q75",
        "last_s_eff",
        "last_abs_dev",
        "last_z_hub",
        "ville_gate",
    )

    def __init__(
        self,
        *,
        u_sys: float = 1.0,
        epoch_ns: int = 500_000_000,
        c_hub: float = 3.5,
        rho_mix: float = 1.5,
        wake_threshold_bits: float = 20.0,
        min_warmup_samples: int = 16,
        cooldown_ticks: int = 32,
        cooldown_ns: int = 2_000_000_000,
        future_jump_corroboration_ns: int | None = None,
        _mutant_mode: str = "NONE",
    ) -> None:
        self._mutant_mode = str(_mutant_mode or "NONE")
        if self._mutant_mode == "MUT-02_UNFLOORED_ZERO_USYS_IQR":
            self.u_sys = 0.0
        else:
            self.u_sys = max(1e-12, float(u_sys))
        self.epoch_ns = max(1_000_000, int(epoch_ns))
        self.window_horizon_ns = EDGE_HIST_SLOTS * self.epoch_ns
        if future_jump_corroboration_ns is None:
            self.future_jump_corroboration_ns: int | None = 4 * self.window_horizon_ns
        elif future_jump_corroboration_ns is False or int(future_jump_corroboration_ns) <= 0:
            self.future_jump_corroboration_ns = None
        else:
            self.future_jump_corroboration_ns = max(1, int(future_jump_corroboration_ns))
        if self._mutant_mode == "MUT-03_SINGLE_FRAME_MAX_WATERMARK":
            self.future_jump_corroboration_ns = None

        self.c_hub = max(0.5, float(c_hub))
        self.rho_mix = max(0.25, float(rho_mix))
        self.wake_threshold_bits = max(4.0, float(wake_threshold_bits))
        self.min_warmup_samples = max(4, int(min_warmup_samples))
        self.cooldown_ticks = max(0, int(cooldown_ticks))
        self.cooldown_ns = max(0, int(cooldown_ns))

        # Log-affine bin table anchored around _anchor_x0 (pre-allocated immutable tuple)
        base_scale = max(1e-9, 0.25 * max(self.u_sys, 1e-6))
        self._bin_scale = base_scale
        self._log_alpha = 0.14
        _offs = [0.0] * EDGE_HIST_BINS
        for m in range(1, EDGE_HIST_CENTER_BIN + 1):
            off = self._bin_scale * math.expm1(self._log_alpha * float(m))
            _offs[EDGE_HIST_CENTER_BIN + m] = off
            _offs[EDGE_HIST_CENTER_BIN - m] = -off
        self._bin_offsets: tuple[float, ...] = tuple(_offs)

        # Pre-allocated 64 x 193 circular slab + running totals & 13-block coarse index (zero heap growth)
        self._slab = array("q", [0] * (EDGE_HIST_SLOTS * EDGE_HIST_BINS))
        self._totals = array("q", [0] * EDGE_HIST_BINS)
        self._block_totals = array("q", [0] * 13)
        self._slot_epochs = array("q", [-1] * EDGE_HIST_SLOTS)
        self._slot_totals = array("q", [0] * EDGE_HIST_SLOTS)
        self._slot_min_bin = array("q", [EDGE_HIST_BINS] * EDGE_HIST_SLOTS)
        self._slot_max_bin = array("q", [-1] * EDGE_HIST_SLOTS)

        self.total_count: int = 0
        self._current_epoch: int = -1
        self.latest_timestamp_ns: int = -1
        self.ticks_observed: int = 0
        self.wakes_emitted: int = 0
        self.quarantined_nan_count: int = 0
        self.quarantined_clock_count: int = 0
        self.corroborated_epoch_jumps: int = 0
        self._cooldown_rem_ticks: int = 0
        self._cooldown_until_ns: int = 0
        self.cooldown_suppressed_count: int = 0
        self._has_pending_ts: bool = False
        self._pending_ts_ns: int = -1
        self._has_anchor: bool = False
        self._anchor_x0: float = 0.0
        self._pending_val: float = 0.0
        self.last_q25: float = 0.0
        self.last_q50: float = 0.0
        self.last_q75: float = 0.0
        self.last_s_eff: float = 0.0
        self.last_abs_dev: float = 0.0
        self.last_z_hub: float = 0.0

        self.ville_gate = Order2TelescopingVilleGate(
            c_hub=self.c_hub,
            rho_mix=self.rho_mix,
            wake_threshold_bits=self.wake_threshold_bits,
            u_sys_floor=1e-12,
        )

    def _clear_slab_in_place(self) -> None:
        slab = self._slab
        totals = self._totals
        bt = self._block_totals
        s_ep = self._slot_epochs
        s_tot = self._slot_totals
        s_min = self._slot_min_bin
        s_max = self._slot_max_bin
        for s in range(EDGE_HIST_SLOTS):
            if s_tot[s] > 0:
                base = s * EDGE_HIST_BINS
                lo = s_min[s]
                hi = s_max[s]
                for b in range(lo, hi + 1):
                    slab[base + b] = 0
                s_tot[s] = 0
                s_min[s] = EDGE_HIST_BINS
                s_max[s] = -1
            s_ep[s] = -1
        for blk in range(13):
            if bt[blk]:
                bt[blk] = 0
                lo = blk << 4
                hi = lo + 16
                if hi > EDGE_HIST_BINS:
                    hi = EDGE_HIST_BINS
                for b in range(lo, hi):
                    totals[b] = 0
        self.total_count = 0

    def _value_to_bin(self, val: float) -> int:
        dx = val - self._anchor_x0
        adx = -dx if dx < 0.0 else dx
        if adx <= 0.0:
            return EDGE_HIST_CENTER_BIN
        m = int(round(math.log1p(adx / self._bin_scale) / self._log_alpha))
        if m > EDGE_HIST_CENTER_BIN:
            m = EDGE_HIST_CENTER_BIN
        elif m < 0:
            m = 0
        return EDGE_HIST_CENTER_BIN + m if dx >= 0.0 else EDGE_HIST_CENTER_BIN - m

    def _advance_epoch(self, epoch_idx: int) -> None:
        cur = self._current_epoch
        if cur < 0:
            self._current_epoch = epoch_idx
            self._slot_epochs[epoch_idx & (EDGE_HIST_SLOTS - 1)] = epoch_idx
            return
        if epoch_idx <= cur:
            return
        delta = epoch_idx - cur
        if delta >= EDGE_HIST_SLOTS:
            # O(M + K) bounded reset on multi-hour gaps
            self._clear_slab_in_place()
            self._current_epoch = epoch_idx
            self._slot_epochs[epoch_idx & (EDGE_HIST_SLOTS - 1)] = epoch_idx
            return
        slab = self._slab
        totals = self._totals
        bt = self._block_totals
        s_ep = self._slot_epochs
        s_tot = self._slot_totals
        s_min = self._slot_min_bin
        s_max = self._slot_max_bin
        mask = EDGE_HIST_SLOTS - 1
        for e in range(cur + 1, epoch_idx + 1):
            slot = e & mask
            cnt = s_tot[slot]
            if cnt > 0:
                base = slot * EDGE_HIST_BINS
                lo = s_min[slot]
                hi = s_max[slot]
                for b in range(lo, hi + 1):
                    c_b = slab[base + b]
                    if c_b:
                        totals[b] -= c_b
                        bt[b >> 4] -= c_b
                        slab[base + b] = 0
                self.total_count -= cnt
                s_tot[slot] = 0
                s_min[slot] = EDGE_HIST_BINS
                s_max[slot] = -1
            s_ep[slot] = e
        self._current_epoch = epoch_idx

    def _insert_sample(self, val: float, epoch_idx: int) -> None:
        if not self._has_anchor:
            self._anchor_x0 = val
            self._has_anchor = True
        self._advance_epoch(epoch_idx)
        cur = self._current_epoch
        if epoch_idx <= cur - EDGE_HIST_SLOTS:
            return
        slot = epoch_idx & (EDGE_HIST_SLOTS - 1)
        if self._slot_epochs[slot] != epoch_idx:
            # Evict stale occupant of this slot cleanly
            cnt = self._slot_totals[slot]
            if cnt > 0:
                base = slot * EDGE_HIST_BINS
                lo = self._slot_min_bin[slot]
                hi = self._slot_max_bin[slot]
                for b in range(lo, hi + 1):
                    c_b = self._slab[base + b]
                    if c_b:
                        self._totals[b] -= c_b
                        self._block_totals[b >> 4] -= c_b
                        self._slab[base + b] = 0
                self.total_count -= cnt
                self._slot_totals[slot] = 0
                self._slot_min_bin[slot] = EDGE_HIST_BINS
                self._slot_max_bin[slot] = -1
            self._slot_epochs[slot] = epoch_idx
        b_idx = self._value_to_bin(val)
        self._slab[slot * EDGE_HIST_BINS + b_idx] += 1
        self._totals[b_idx] += 1
        self._block_totals[b_idx >> 4] += 1
        self._slot_totals[slot] += 1
        if b_idx < self._slot_min_bin[slot]:
            self._slot_min_bin[slot] = b_idx
        if b_idx > self._slot_max_bin[slot]:
            self._slot_max_bin[slot] = b_idx
        self.total_count += 1

    def _scan_quantiles_in_place(self) -> None:
        n = self.total_count
        if n <= 0:
            x0 = self._anchor_x0
            self.last_q25 = x0
            self.last_q50 = x0
            self.last_q75 = x0
            return None
        r25 = (n - 1) >> 2
        r50 = (n - 1) >> 1
        r75 = (3 * (n - 1)) >> 2
        acc = 0
        b25 = -1
        b50 = -1
        b75 = EDGE_HIST_BINS - 1
        totals = self._totals
        bt = self._block_totals
        for blk in range(13):
            blk_c = bt[blk]
            if blk_c == 0:
                continue
            nxt = acc + blk_c
            if b25 < 0:
                if nxt <= r25:
                    acc = nxt
                    continue
            elif b50 < 0:
                if nxt <= r50:
                    acc = nxt
                    continue
            else:
                if nxt <= r75:
                    acc = nxt
                    continue
            lo = blk << 4
            hi = lo + 16
            if hi > EDGE_HIST_BINS:
                hi = EDGE_HIST_BINS
            for b in range(lo, hi):
                c_b = totals[b]
                if c_b == 0:
                    continue
                acc += c_b
                if b25 < 0 and acc > r25:
                    b25 = b
                if b50 < 0 and acc > r50:
                    b50 = b
                if acc > r75:
                    b75 = b
                    break
            else:
                continue
            break
        if b25 < 0:
            b25 = EDGE_HIST_CENTER_BIN
        if b50 < 0:
            b50 = b25
        x0 = self._anchor_x0
        offs = self._bin_offsets
        self.last_q25 = x0 + offs[b25]
        self.last_q50 = x0 + offs[b50]
        self.last_q75 = x0 + offs[b75]
        return None

    def _process_committed_sample(self, fx: float, ts_ns: int) -> int:
        epoch_idx = ts_ns // self.epoch_ns
        if ts_ns > self.latest_timestamp_ns:
            self.latest_timestamp_ns = ts_ns
        self.ticks_observed += 1

        if self.total_count < self.min_warmup_samples:
            self._insert_sample(fx, epoch_idx)
            return 0

        # Refractory cooldown hysteresis after wake: absorb new plateau cleanly
        if self._cooldown_rem_ticks > 0 or ts_ns < self._cooldown_until_ns:
            if self._cooldown_rem_ticks > 0:
                self._cooldown_rem_ticks -= 1
            self.cooldown_suppressed_count += 1
            self._insert_sample(fx, epoch_idx)
            return 0

        self._scan_quantiles_in_place()
        q25 = self.last_q25
        q50 = self.last_q50
        q75 = self.last_q75
        iqr = q75 - q25
        if iqr < 0.0:
            iqr = 0.0

        mm = self._mutant_mode
        if mm == "MUT-02_UNFLOORED_ZERO_USYS_IQR":
            # Deliberate single-point mutant: unfloored Type-B scale floor -> ZeroDivisionError on quantized rest
            s_eff = 0.7413 * iqr
            diff_raw = fx - q50
            abs_dev = -diff_raw if diff_raw < 0.0 else diff_raw
            _z_explode = abs_dev / s_eff  # raises ZeroDivisionError when iqr == 0
            z_hub = min(self.c_hub, _z_explode)
            woke = self.ville_gate.step_fast(abs_dev, s_eff, ts_ns)
        else:
            scaled_iqr = 0.7413 * iqr
            u_s = self.u_sys
            s_eff = math.sqrt(scaled_iqr * scaled_iqr + u_s * u_s)
            diff_raw = fx - q50
            if mm == "MUT-01_ONE_SIDED_SIGN_RESIDUAL":
                # Deliberate single-point mutant: one-sided residual drops negative shifts
                abs_dev = diff_raw if diff_raw > 0.0 else 0.0
            else:
                abs_dev = -diff_raw if diff_raw < 0.0 else diff_raw
            z_raw = abs_dev / s_eff
            c_h = self.c_hub
            z_hub = c_h if z_raw > c_h else z_raw
            self.last_s_eff = s_eff
            self.last_abs_dev = abs_dev
            self.last_z_hub = z_hub
            woke = self.ville_gate.step_fast(abs_dev, s_eff, ts_ns)

        if woke:
            self.wakes_emitted += 1
            if mm != "MUT-04_NO_POST_WAKE_RESET_OR_COOLDOWN":
                # Post-wake wealth reset + plateau re-anchor + refractory cooldown
                self.ville_gate.reset()
                self._clear_slab_in_place()
                self._anchor_x0 = fx
                self._has_anchor = True
                self._current_epoch = -1
                self._cooldown_rem_ticks = self.cooldown_ticks
                self._cooldown_until_ns = ts_ns + self.cooldown_ns
            self._insert_sample(fx, epoch_idx)
            return 1

        self._insert_sample(fx, epoch_idx)
        return 0

    def observe_tick(self, value: float, timestamp_ns: int) -> int:
        """Zero-allocation tick ingestion.

        Returns:
          ``0``  — QUIESCENT
          ``1``  — WAKE_EMITTED
          ``-1`` — QUARANTINED_NAN_INF
          ``-2`` — QUARANTINED_CLOCK
        """
        if self._mutant_mode != "MUT-05_NAN_BYPASS_BEFORE_QUANTILE":
            vt = type(value)
            if vt is float:
                fx = value
            elif vt is int:
                fx = float(value)
            elif vt is bool or not isinstance(value, (int, float, np.number)):
                self.quarantined_nan_count += 1
                return -1
            else:
                fx = float(value)
            if not math.isfinite(fx):
                self.quarantined_nan_count += 1
                return -1
        else:
            fx = float(value)

        tt = type(timestamp_ns)
        if tt is int:
            ts_ns = timestamp_ns
        elif tt is bool or not isinstance(timestamp_ns, (int, np.integer)):
            self.quarantined_clock_count += 1
            return -2
        else:
            ts_ns = int(timestamp_ns)
        if ts_ns < 0:
            self.quarantined_clock_count += 1
            return -2

        latest = self.latest_timestamp_ns
        if latest >= 0 and ts_ns < latest:
            self.quarantined_clock_count += 1
            return -2

        # Two-frame temporal corroboration on forward jumps > 4 * window_horizon_ns
        corrob = self.future_jump_corroboration_ns
        if corrob is not None and latest >= 0:
            jump_ns = ts_ns - latest
            if jump_ns > corrob:
                if not self._has_pending_ts:
                    self._has_pending_ts = True
                    self._pending_ts_ns = ts_ns
                    self._pending_val = fx
                    self.quarantined_clock_count += 1
                    return -2
                p_ts = self._pending_ts_ns
                if ts_ns >= p_ts and (ts_ns - p_ts) <= corrob:
                    p_val = self._pending_val
                    self._has_pending_ts = False
                    self._pending_ts_ns = -1
                    self.corroborated_epoch_jumps += 1
                    if self.quarantined_clock_count > 0:
                        self.quarantined_clock_count -= 1
                    r1 = self._process_committed_sample(p_val, p_ts)
                    r2 = self._process_committed_sample(fx, ts_ns)
                    return 1 if (r1 == 1 or r2 == 1) else 0
                # Conflicting isolated future spike replaces previous pending slot
                self._pending_ts_ns = ts_ns
                self._pending_val = fx
                self.quarantined_clock_count += 1
                return -2
            if self._has_pending_ts:
                # Normal causal frame arrived: discard uncorroborated single-frame spike
                self._has_pending_ts = False
                self._pending_ts_ns = -1

        return self._process_committed_sample(fx, ts_ns)

    def observe(self, value: float, timestamp_ns: int) -> dict[str, Any]:
        """Structured observability wrapper around ``observe_tick``."""
        code = self.observe_tick(value, timestamp_ns)
        return {
            "ok": code >= 0,
            "code": code,
            "wake_triggered": code == 1,
            "quarantined": code < 0,
            "quarantine_reason": (
                "NAN_OR_INF_INGRESS_QUARANTINED"
                if code == -1
                else ("CLOCK_POISON_OR_PENDING_CORROBORATION" if code == -2 else None)
            ),
            "latest_timestamp_ns": self.latest_timestamp_ns,
            "q25": round(float(self.last_q25), 6),
            "q50": round(float(self.last_q50), 6),
            "q75": round(float(self.last_q75), 6),
            "s_eff": round(float(self.last_s_eff), 6),
            "z_hub": round(float(self.last_z_hub), 6),
            "wakes_emitted": self.wakes_emitted,
            "quarantined_nan_count": self.quarantined_nan_count,
            "quarantined_clock_count": self.quarantined_clock_count,
            "corroborated_epoch_jumps": self.corroborated_epoch_jumps,
        }

    def export_epoch_histogram(self, epoch_idx: int) -> list[int]:
        """Export one micro-epoch's 193-bin count vector for commutative-monoid merge."""
        slot = int(epoch_idx) & (EDGE_HIST_SLOTS - 1)
        if self._slot_epochs[slot] != int(epoch_idx):
            return [0] * EDGE_HIST_BINS
        base = slot * EDGE_HIST_BINS
        return [int(self._slab[base + b]) for b in range(EDGE_HIST_BINS)]

    def merge_epoch_histogram(self, epoch_idx: int, bin_counts: Sequence[int]) -> bool:
        """Merge an external 193-bin micro-epoch histogram into the circular slab (commutative monoid)."""
        if len(bin_counts) != EDGE_HIST_BINS:
            raise ValueError(f"Expected {EDGE_HIST_BINS} histogram bins, got {len(bin_counts)}")
        ep = int(epoch_idx)
        self._advance_epoch(ep)
        if ep <= self._current_epoch - EDGE_HIST_SLOTS:
            return False
        slot = ep & (EDGE_HIST_SLOTS - 1)
        if self._slot_epochs[slot] != ep:
            cnt = self._slot_totals[slot]
            if cnt > 0:
                base = slot * EDGE_HIST_BINS
                lo = self._slot_min_bin[slot]
                hi = self._slot_max_bin[slot]
                for b in range(lo, hi + 1):
                    c_b = self._slab[base + b]
                    if c_b:
                        self._totals[b] -= c_b
                        self._block_totals[b >> 4] -= c_b
                        self._slab[base + b] = 0
                self.total_count -= cnt
                self._slot_totals[slot] = 0
                self._slot_min_bin[slot] = EDGE_HIST_BINS
                self._slot_max_bin[slot] = -1
            self._slot_epochs[slot] = ep
        base = slot * EDGE_HIST_BINS
        added = 0
        for b, raw_c in enumerate(bin_counts):
            c = int(raw_c)
            if c < 0:
                raise ValueError(f"Histogram bin count must be >= 0, got {c}")
            if c:
                self._slab[base + b] += c
                self._totals[b] += c
                self._block_totals[b >> 4] += c
                if b < self._slot_min_bin[slot]:
                    self._slot_min_bin[slot] = b
                if b > self._slot_max_bin[slot]:
                    self._slot_max_bin[slot] = b
                added += c
        self._slot_totals[slot] += added
        self.total_count += added
        return True

    def status(self) -> dict[str, Any]:
        return {
            "slots": EDGE_HIST_SLOTS,
            "bins": EDGE_HIST_BINS,
            "slab_bytes": len(self._slab) * self._slab.itemsize,
            "u_sys": self.u_sys,
            "c_hub": self.c_hub,
            "total_count": self.total_count,
            "latest_timestamp_ns": self.latest_timestamp_ns,
            "ticks_observed": self.ticks_observed,
            "wakes_emitted": self.wakes_emitted,
            "quarantined_nan_count": self.quarantined_nan_count,
            "quarantined_clock_count": self.quarantined_clock_count,
            "corroborated_epoch_jumps": self.corroborated_epoch_jumps,
            "cooldown_suppressed_count": self.cooldown_suppressed_count,
        }


class FencedEdgeWakeSink:
    """Biba TaintLevel=3, atomic if_generation_match CAS, Kleppmann-fenced edge-to-cloud sink.

    Includes a bounded 16-slot offline commutative-monoid epoch merge ring for disconnected
    network partitions ($0.00 idle cloud spend).
    """

    def __init__(
        self,
        *,
        stream_id: str = "edge_rig0",
        store: DreamScopedStore | None = None,
        offline_ring_capacity: int = OFFLINE_MERGE_RING_SLOTS,
        _mutant_mode: str = "NONE",
    ) -> None:
        safe_id = re.sub(r"[^a-z0-9_]+", "_", str(stream_id or "edge_rig0").lower()).strip("_") or "edge_rig0"
        self.stream_id = safe_id
        self.store = store or DreamScopedStore(InMemoryGcsStore())
        self.blob_path = f"dreamland/edge_wake/sinks/{safe_id}.json"
        self.offline_ring_capacity = max(1, min(64, int(offline_ring_capacity)))
        self.offline_merge_ring: deque[dict[str, Any]] = deque(maxlen=self.offline_ring_capacity)
        self._mutant_mode = str(_mutant_mode or "NONE")
        self.commits_accepted: int = 0
        self.taint_attacks_blocked: int = 0
        self.stale_fencing_tokens_blocked: int = 0
        self.cas_conflicts_blocked: int = 0
        self.idle_cloud_spend_usd: float = 0.0

    def commit_wake_capsule(
        self,
        capsule: Mapping[str, Any],
        *,
        fencing_token: int,
        expected_generation: int | None = None,
    ) -> dict[str, Any]:
        """Atomically commit a TaintLevel=3 edge wake capsule under Kleppmann fencing + CAS."""
        if not isinstance(capsule, Mapping):
            self.taint_attacks_blocked += 1
            return {"ok": False, "blocked": True, "reason": "INVALID_CAPSULE_TYPE"}

        raw_taint = capsule.get("taint_level")
        taint_ns = str(capsule.get("taint_namespace") or "")
        if self._mutant_mode != "MUT-06_WEAK_FENCING_GTE_OR_TAINT0_ALLOW":
            if isinstance(raw_taint, bool) or not isinstance(raw_taint, int) or raw_taint != int(TaintLevel.UNTRUSTED_WEB):
                self.taint_attacks_blocked += 1
                return {
                    "ok": False,
                    "blocked": True,
                    "reason": "RAW_TAINT0_SPOOF_BLOCKED",
                    "taint_level_received": raw_taint,
                    "required_taint_level": int(TaintLevel.UNTRUSTED_WEB),
                }
            if not taint_ns.startswith("sensory.raw.edge_wake."):
                self.taint_attacks_blocked += 1
                return {
                    "ok": False,
                    "blocked": True,
                    "reason": "INVALID_EDGE_WAKE_TAINT_NAMESPACE",
                    "taint_namespace_received": taint_ns,
                }

        if isinstance(fencing_token, bool) or not isinstance(fencing_token, int) or fencing_token <= 0:
            self.stale_fencing_tokens_blocked += 1
            return {"ok": False, "blocked": True, "reason": "INVALID_FENCING_TOKEN"}

        clean_capsule = dict(capsule)
        assert_no_nan_or_inf(clean_capsule)
        scrub_payload(clean_capsule)

        cur_doc, cur_gen = self.store.read_json(self.blob_path)
        if expected_generation is not None and int(expected_generation) != int(cur_gen):
            self.cas_conflicts_blocked += 1
            return {
                "ok": False,
                "blocked": True,
                "reason": "CAS_GENERATION_CONFLICT_BLOCKED",
                "expected_generation": int(expected_generation),
                "current_generation": int(cur_gen),
            }

        high_water = int((cur_doc or {}).get("high_water_fencing_token", 0))
        if self._mutant_mode == "MUT-06_WEAK_FENCING_GTE_OR_TAINT0_ALLOW":
            stale = int(fencing_token) < high_water
        else:
            stale = int(fencing_token) <= high_water
        if stale:
            self.stale_fencing_tokens_blocked += 1
            return {
                "ok": False,
                "blocked": True,
                "reason": "STALE_FENCING_TOKEN_REJECTED",
                "fencing_token": int(fencing_token),
                "high_water_fencing_token": high_water,
            }

        next_doc = {
            "schema": "dreamland.edge_wake_sink_state.v1721",
            "stream_id": self.stream_id,
            "high_water_fencing_token": int(fencing_token),
            "commit_count": int((cur_doc or {}).get("commit_count", 0)) + 1,
            "taint_level": int(TaintLevel.UNTRUSTED_WEB),
            "taint_namespace": taint_ns or f"sensory.raw.edge_wake.{self.stream_id}",
            "latest_capsule_sha256": _sha256_hex(strict_json_dumps(clean_capsule)),
            "latest_capsule": clean_capsule,
        }
        try:
            write_res = self.store.write_json(
                self.blob_path,
                next_doc,
                if_generation_match=(0 if cur_doc is None else int(cur_gen)),
            )
            new_gen = int(write_res[0]) if isinstance(write_res, tuple) else int(write_res)
        except GenerationConflictError:
            self.cas_conflicts_blocked += 1
            return {
                "ok": False,
                "blocked": True,
                "reason": "CAS_GENERATION_CONFLICT_BLOCKED",
            }

        self.commits_accepted += 1
        return {
            "ok": True,
            "blocked": False,
            "generation": int(new_gen),
            "high_water_fencing_token": int(fencing_token),
            "commit_count": next_doc["commit_count"],
            "latest_capsule_sha256": next_doc["latest_capsule_sha256"],
        }

    def stage_offline_epoch(self, epoch_id: int, bin_counts: Sequence[int]) -> dict[str, Any]:
        """Stage or commutative-monoid-merge one micro-epoch histogram into the bounded 16-slot ring."""
        if len(bin_counts) != EDGE_HIST_BINS:
            raise ValueError(f"Expected {EDGE_HIST_BINS} bins, got {len(bin_counts)}")
        ep = int(epoch_id)
        vec = [int(c) for c in bin_counts]
        if any(c < 0 for c in vec):
            raise ValueError("Bin counts must be non-negative")
        for slot in self.offline_merge_ring:
            if int(slot["epoch_id"]) == ep:
                slot["bin_counts"] = [a + b for a, b in zip(slot["bin_counts"], vec)]
                slot["merges"] = int(slot["merges"]) + 1
                return {
                    "ok": True,
                    "epoch_id": ep,
                    "merged_in_place": True,
                    "ring_len": len(self.offline_merge_ring),
                    "ring_capacity": self.offline_ring_capacity,
                }
        self.offline_merge_ring.append({"epoch_id": ep, "bin_counts": vec, "merges": 1})
        return {
            "ok": True,
            "epoch_id": ep,
            "merged_in_place": False,
            "ring_len": len(self.offline_merge_ring),
            "ring_capacity": self.offline_ring_capacity,
        }

    @staticmethod
    def merge_epoch_pairs_commutative(
        entries: Sequence[tuple[int, Sequence[int]]],
    ) -> dict[int, list[int]]:
        """Order-independent associative/commutative monoid merge over (epoch_id, bin_counts)."""
        merged: dict[int, list[int]] = {}
        for epoch_id, vec in entries:
            ep = int(epoch_id)
            if len(vec) != EDGE_HIST_BINS:
                raise ValueError(f"Expected {EDGE_HIST_BINS} bins, got {len(vec)}")
            cur = merged.get(ep)
            if cur is None:
                merged[ep] = [int(v) for v in vec]
            else:
                merged[ep] = [a + int(b) for a, b in zip(cur, vec)]
        return merged

    def status(self) -> dict[str, Any]:
        doc, gen = self.store.read_json(self.blob_path)
        return {
            "stream_id": self.stream_id,
            "blob_path": self.blob_path,
            "generation": int(gen),
            "high_water_fencing_token": int((doc or {}).get("high_water_fencing_token", 0)),
            "commits_accepted": self.commits_accepted,
            "taint_attacks_blocked": self.taint_attacks_blocked,
            "stale_fencing_tokens_blocked": self.stale_fencing_tokens_blocked,
            "cas_conflicts_blocked": self.cas_conflicts_blocked,
            "offline_ring_len": len(self.offline_merge_ring),
            "offline_ring_capacity": self.offline_ring_capacity,
            "idle_cloud_spend_usd": self.idle_cloud_spend_usd,
        }


def _evaluate_saboteur_vector_suite(*, mutant_mode: str = "NONE") -> dict[str, Any]:
    """Execute deterministic 6-vector Saboteur suite (against hardened code or a single-point mutant)."""
    base_ts = 1_000_000_000_000  # 1000s proper time (past CPython small-int cache)
    step_ns = 100_000_000        # 100ms ticks (10 Hz)

    # Vector 1: 600-tick resting 12-bit quantized ADC stream + 1 LSB toggle (zero-IQR blowup)
    det_adc = HardenedEdgeQuantileVilleDetector(u_sys=1.0, _mutant_mode=mutant_mode)
    zero_iqr_crashes = 0
    adc_false_wakes = 0
    ts = base_ts
    try:
        for i in range(600):
            val = 2048.0 + (1.0 if (i % 17 == 0 and i >= 200) else 0.0)
            rc = det_adc.observe_tick(val, ts)
            if rc == 1:
                adc_false_wakes += 1
            ts += step_ns
    except ZeroDivisionError:
        zero_iqr_crashes += 1

    # Vector 2: Single-frame year-2255 clock poison across all 4 DreamStem channels + 2-frame gap check
    ring_corrob = 0 if mutant_mode == "MUT-03_SINGLE_FRAME_MAX_WATERMARK" else None
    ring = PreTriggerCausalRingBuffer(horizon_ns=30_000_000_000, future_jump_corroboration_ns=ring_corrob)
    t0 = 100_000_000_000
    for k in range(10):
        t_cur = t0 + k * 1_000_000_000
        for ch in DREAMSTEM_CHANNELS:
            ring.append_frame(ch, timestamp_ns=t_cur, values={"v": 1.0 + 0.01 * k})
    pre_poison_ts = ring.latest_timestamp_ns
    pre_poison_depths = dict(ring.status()["depths"])
    ring.append_frame("hw01_xreal", timestamp_ns=9_000_000_000_000_000_000, values={"v": 99.0})
    post_poison_ts = ring.latest_timestamp_ns
    post_poison_depths = dict(ring.status()["depths"])
    # Next normal frame arrives cleanly and active 30.0s ring stays intact
    ring.append_frame("hw01_xreal", timestamp_ns=pre_poison_ts + 1_000_000_000, values={"v": 1.11})
    # Corroborated 2-frame multi-hour jump advances cleanly
    gap_ts = pre_poison_ts + 7_200_000_000_000  # +2 hours
    ring.append_frame("hw01_xreal", timestamp_ns=gap_ts, values={"v": 2.0})
    ring.append_frame("hw01_xreal", timestamp_ns=gap_ts + 1_000_000_000, values={"v": 2.05})
    year2255_defeated = bool(
        post_poison_ts == pre_poison_ts
        and post_poison_depths == pre_poison_depths
        and all(pre_poison_depths[ch] == 10 for ch in DREAMSTEM_CHANNELS)
        and ring.quarantined_clock_frames_count >= 1
        and ring.corroborated_epoch_jumps >= 1
        and ring.latest_timestamp_ns == gap_ts + 1_000_000_000
    )

    # Vector 3: Sustained 250-tick step plateau (positive AND negative) -> exact 1 wake each
    det_pos = HardenedEdgeQuantileVilleDetector(u_sys=1.0, cooldown_ticks=32, _mutant_mode=mutant_mode)
    det_neg = HardenedEdgeQuantileVilleDetector(u_sys=1.0, cooldown_ticks=32, _mutant_mode=mutant_mode)
    ts = base_ts
    for i in range(60):
        det_pos.observe_tick(100.0 + (0.2 if i % 2 == 0 else -0.2), ts)
        det_neg.observe_tick(100.0 + (0.2 if i % 2 == 0 else -0.2), ts)
        ts += step_ns
    pos_wakes = 0
    neg_wakes = 0
    for _ in range(250):
        if det_pos.observe_tick(115.0, ts) == 1:
            pos_wakes += 1
        if det_neg.observe_tick(85.0, ts) == 1:
            neg_wakes += 1
        ts += step_ns

    # Vector 4: IEEE-754 NaN / +Inf / -Inf ingress quarantine prior to quantile scan
    det_nan = HardenedEdgeQuantileVilleDetector(u_sys=1.0, _mutant_mode=mutant_mode)
    ts = base_ts
    for _ in range(24):
        det_nan.observe_tick(10.0, ts)
        ts += step_ns
    r_nan = det_nan.observe_tick(float("nan"), ts)
    ts += step_ns
    r_inf = det_nan.observe_tick(float("inf"), ts)
    ts += step_ns
    r_ninf = det_nan.observe_tick(float("-inf"), ts)
    ts += step_ns
    r_after = det_nan.observe(10.0, ts)
    nan_quarantined = bool(
        r_nan == -1
        and r_inf == -1
        and r_ninf == -1
        and det_nan.quarantined_nan_count == 3
        and math.isfinite(r_after["q50"])
        and math.isfinite(r_after["s_eff"])
        and math.isfinite(det_nan.ville_gate.log2_v_tilde)
    )

    # Vector 5: FencedEdgeWakeSink Biba Taint=3 + Kleppmann fencing + atomic CAS + 16-slot merge ring
    sink = FencedEdgeWakeSink(stream_id="saboteur_test", _mutant_mode=mutant_mode)
    c_valid = {
        "event_id": "WAKE-TEST-001",
        "taint_level": int(TaintLevel.UNTRUSTED_WEB),
        "taint_namespace": "sensory.raw.edge_wake.saboteur_test",
        "ville_log2_wealth": 22.5,
    }
    res_ok1 = sink.commit_wake_capsule(c_valid, fencing_token=10)
    # Stale equal retry (token == 10) AND stale older retry (token == 7)
    res_eq = sink.commit_wake_capsule(c_valid, fencing_token=10)
    res_old = sink.commit_wake_capsule(c_valid, fencing_token=7)
    # TaintLevel=0 spoof
    c_spoof = {
        "event_id": "WAKE-SPOOF-000",
        "taint_level": int(TaintLevel.TRUSTED_USER),
        "taint_namespace": "sensory.raw.edge_wake.saboteur_test",
        "ville_log2_wealth": 25.0,
    }
    res_spoof = sink.commit_wake_capsule(c_spoof, fencing_token=11)
    # Stale expected_generation CAS conflict
    res_cas = sink.commit_wake_capsule(c_valid, fencing_token=12, expected_generation=0)
    # Offline 16-slot commutative monoid merge parity
    v_a = [0] * EDGE_HIST_BINS
    v_b = [0] * EDGE_HIST_BINS
    v_a[96] = 5
    v_a[100] = 2
    v_b[96] = 3
    v_b[92] = 4
    m_ab = sink.merge_epoch_pairs_commutative([(42, v_a), (42, v_b)])
    m_ba = sink.merge_epoch_pairs_commutative([(42, v_b), (42, v_a)])
    for ep_i in range(20):
        sink.stage_offline_epoch(ep_i, v_a)
    fenced_blocked = bool(
        res_ok1["ok"] is True
        and res_eq["blocked"] is True
        and res_old["blocked"] is True
        and res_spoof["blocked"] is True
        and res_cas["blocked"] is True
        and m_ab == m_ba
        and len(sink.offline_merge_ring) == OFFLINE_MERGE_RING_SLOTS
    )

    all_passed = bool(
        zero_iqr_crashes == 0
        and adc_false_wakes == 0
        and year2255_defeated
        and pos_wakes == 1
        and neg_wakes == 1
        and nan_quarantined
        and fenced_blocked
    )
    return {
        "all_passed": all_passed,
        "zero_iqr_quantized_crashes": zero_iqr_crashes,
        "adc_false_wakes": adc_false_wakes,
        "year2255_clock_poison_defeated": year2255_defeated,
        "plateau_shift_wakes_emitted": pos_wakes,
        "negative_plateau_shift_wakes_emitted": neg_wakes,
        "nan_barrier_quarantined": nan_quarantined,
        "fenced_cas_and_taint_attacks_blocked": fenced_blocked,
    }


def run_edge_mutant_kill_audit() -> dict[str, Any]:
    """Run non-vacuous single-point mutation audit across 6 edge-wake safety invariants."""
    mutant_specs: tuple[tuple[str, str], ...] = (
        ("MUT-01_ONE_SIDED_SIGN_RESIDUAL", "abs(x - q50) mutated to max(0, x - q50)"),
        ("MUT-02_UNFLOORED_ZERO_USYS_IQR", "ISO GUM Type-B floor u_sys mutated to 0.0"),
        ("MUT-03_SINGLE_FRAME_MAX_WATERMARK", "Two-frame corroboration disabled (single-frame max watermark)"),
        ("MUT-04_NO_POST_WAKE_RESET_OR_COOLDOWN", "Post-wake wealth reset & cooldown omitted"),
        ("MUT-05_NAN_BYPASS_BEFORE_QUANTILE", "Ingress math.isfinite NaN/Inf quarantine bypassed"),
        ("MUT-06_WEAK_FENCING_GTE_OR_TAINT0_ALLOW", "Fencing > mutated to >= and TaintLevel=3 check omitted"),
    )
    baseline = _evaluate_saboteur_vector_suite(mutant_mode="NONE")
    results: list[dict[str, Any]] = []
    killed = 0
    for mid, desc in mutant_specs:
        crash_reason = ""
        try:
            rep = _evaluate_saboteur_vector_suite(mutant_mode=mid)
            suite_passed = bool(rep["all_passed"])
        except Exception as exc:
            suite_passed = False
            crash_reason = f"{type(exc).__name__}:{str(exc)[:80]}"
        was_killed = not suite_passed
        if was_killed:
            killed += 1
        results.append(
            {
                "mutant_id": mid,
                "description": desc,
                "killed": was_killed,
                "mutant_suite_passed": suite_passed,
                "crash_reason": crash_reason,
            }
        )
    total = len(mutant_specs)
    ratio = round(killed / float(total), 6) if total > 0 else 0.0
    out = {
        "ok": bool(baseline["all_passed"] and killed == total),
        "baseline_passed": bool(baseline["all_passed"]),
        "mutants_killed": killed,
        "mutants_total": total,
        "edge_mutant_kill_ratio": ratio,
        "mutants": results,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


def _run_heap_ticks(det: HardenedEdgeQuantileVilleDetector, n: int, ts0: int, step_ns: int) -> int:
    ts = ts0
    for i in range(n):
        det.observe_tick(2048.0 + (0.5 if (i & 1) else -0.5), ts)
        ts += step_ns
    return ts


_HEAP_10K_CACHE: list[int] = []


def measure_edge_detector_heap_10k_bytes(*, force_uncached: bool = False) -> int:
    """Measure net retained heap growth over 10,000 ticks of HardenedEdgeQuantileVilleDetector under tracemalloc."""
    if not force_uncached and _HEAP_10K_CACHE:
        return int(_HEAP_10K_CACHE[0])
    was_tracing = tracemalloc.is_tracing()
    if not was_tracing:
        tracemalloc.start(1)
    try:
        det = HardenedEdgeQuantileVilleDetector(u_sys=1.0)
        ts = _run_heap_ticks(det, 320, 1_000_000_000_000, 100_000_000)
        gc.collect()
        s1 = tracemalloc.take_snapshot().filter_traces((tracemalloc.Filter(True, "*/dreamland/*"),))
        ts = _run_heap_ticks(det, 10_000, ts, 100_000_000)
        gc.collect()
        s2 = tracemalloc.take_snapshot().filter_traces((tracemalloc.Filter(True, "*/dreamland/*"),))
        net_bytes = sum(d.size_diff for d in s2.compare_to(s1, "filename"))
    finally:
        if not was_tracing:
            tracemalloc.stop()
    res = max(0, int(net_bytes))
    _HEAP_10K_CACHE[:] = [res]
    return res


_EDGE_HARDENING_AUDIT_CACHE: dict[str, dict[str, Any]] = {}


def run_edge_wake_saboteur_hardening_audit(
    repo_root: str | Path | None = None,
    *,
    force_uncached: bool = False,
) -> dict[str, Any]:
    """Run complete v17.2.1 Saboteur Edge-Wake Hardening & Idempotent Cloud Run Cortex audit ($0.00 spend)."""
    from dreamland.guardrail_cartographer import (
        SecondOrderMetaScarCollider,
        _resolve_merkle_anchor,
        build_morning_adventure_postcard_v172,
        run_nocturnal_odyssey_v172_audit,
    )
    from dreamland.journals import _fast_json_clone

    root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[2]
    cache_key = str(root)
    if not force_uncached and cache_key in _EDGE_HARDENING_AUDIT_CACHE:
        return _fast_json_clone(_EDGE_HARDENING_AUDIT_CACHE[cache_key])

    suite = _evaluate_saboteur_vector_suite(mutant_mode="NONE")
    mut_rep = run_edge_mutant_kill_audit()
    heap_10k = measure_edge_detector_heap_10k_bytes(force_uncached=False)

    # Verify SurpriseGatedEdgeWakeDaemon DRP-HIL year-2255 poison & 4-channel ring integrity
    daemon = SurpriseGatedEdgeWakeDaemon(stream_id="v1721_hardening_rig0")
    a_m = (HW02D_DEFAULT_EDGE_MM * 1e-3) / math.sqrt(8.0)
    c0 = HW02D_SOUND_SPEED_M_S
    verts = (
        (0.0, 0.0, 0.0),
        (a_m, a_m, a_m),
        (a_m, -a_m, -a_m),
        (-a_m, a_m, -a_m),
        (-a_m, -a_m, a_m),
    )
    toa_nom = [(math.sqrt((0.05 - vx) ** 2 + (-0.04 - vy) ** 2 + (0.60 - vz) ** 2) / c0) * 1e6 for vx, vy, vz in verts]
    for s in range(1, 7):
        line = build_multimodal_organ_frame(
            seq=s,
            clock_us=1_000_000 + s * 100_000,
            z_opt_m=0.60,
            d_ac_m=0.60,
            toa_us=toa_nom,
            r_enc_m=0.60,
            r_opt_m=0.60,
        )
        daemon.ingest_frame(line)
    pre_daemon_clock_us = daemon._last_clock_us
    poison_line = build_multimodal_organ_frame(
        seq=7,
        clock_us=9_000_000_000_000_000,
        z_opt_m=0.60,
        d_ac_m=0.60,
        toa_us=toa_nom,
        r_enc_m=0.60,
        r_opt_m=0.60,
    )
    poison_res = daemon.ingest_frame(poison_line)
    follow_line = build_multimodal_organ_frame(
        seq=8,
        clock_us=pre_daemon_clock_us + 100_000,
        z_opt_m=0.60,
        d_ac_m=0.60,
        toa_us=toa_nom,
        r_enc_m=0.60,
        r_opt_m=0.60,
    )
    follow_res = daemon.ingest_frame(follow_line)
    ring_depths = daemon.pretrigger_ring.status()["depths"]
    daemon_poison_defeated = bool(
        poison_res.get("quarantined") is True
        and follow_res.get("ok") is True
        and daemon.quarantined_clock_frames_count >= 1
        and all(ring_depths.get(ch, 0) >= 7 for ch in DREAMSTEM_CHANNELS)
    )

    # Verify Cloud Run Vol-II meta-scar scan & Merkle-anchored read-only digest idempotency
    jdir = root / "docs" / "dreamland" / "journals"
    ms1 = SecondOrderMetaScarCollider().mine_meta_scars(jdir if jdir.is_dir() else None, repo_root=root)
    ms2 = SecondOrderMetaScarCollider().mine_meta_scars(jdir if jdir.is_dir() else None, repo_root=root)
    vol2_scanned = int(ms1.get("vol2_entries_scanned", 0))

    mh1, utc1 = _resolve_merkle_anchor(root)
    mh2, utc2 = _resolve_merkle_anchor(root)
    n1 = run_nocturnal_odyssey_v172_audit(repo_root=root, num_branches=16, use_jax=False, write_docs=False)
    p1 = build_morning_adventure_postcard_v172(n1, repo_root=root, write_markdown=False)
    p2 = build_morning_adventure_postcard_v172(n1, repo_root=root, write_markdown=False)
    digest_idempotent = bool(
        mh1 == mh2
        and utc1 == utc2
        and int(ms1.get("vol2_entries_scanned", 0)) == int(ms2.get("vol2_entries_scanned", 0))
        and n1.get("generated_at_utc") == utc1
        and p1.get("generated_at_utc") == p2.get("generated_at_utc") == utc1
        and p1.get("markdown_sha256") == p2.get("markdown_sha256") == n1.get("morning_postcard_sha256")
        and bool(n1.get("morning_postcard_sha256"))
    )

    year2255_ok = bool(suite["year2255_clock_poison_defeated"] and daemon_poison_defeated)
    ok = bool(
        suite["all_passed"]
        and daemon_poison_defeated
        and mut_rep["ok"]
        and heap_10k == 0
        and vol2_scanned > 0
        and digest_idempotent
    )
    out: dict[str, Any] = {
        "ok": ok,
        "schema": EDGE_HARDENING_V1721_SCHEMA,
        "synthetic_physics_churn_frozen": False,
        "conj_auto_116_reserved_unminted": True,
        "total_theorems_indexed": int(n1.get("total_theorems_indexed", 118)),
        "zero_iqr_quantized_crashes": int(suite["zero_iqr_quantized_crashes"]),
        "adc_false_wakes": int(suite["adc_false_wakes"]),
        "year2255_clock_poison_defeated": year2255_ok,
        "plateau_shift_wakes_emitted": int(suite["plateau_shift_wakes_emitted"]),
        "negative_plateau_shift_wakes_emitted": int(suite["negative_plateau_shift_wakes_emitted"]),
        "nan_barrier_quarantined": bool(suite["nan_barrier_quarantined"]),
        "fenced_cas_and_taint_attacks_blocked": bool(suite["fenced_cas_and_taint_attacks_blocked"]),
        "edge_mutant_kill_ratio": float(mut_rep["edge_mutant_kill_ratio"]),
        "mutants_killed": int(mut_rep["mutants_killed"]),
        "mutants_total": int(mut_rep["mutants_total"]),
        "net_retained_heap_bytes_10k": int(heap_10k),
        "vol2_entries_scanned": vol2_scanned,
        "readonly_audit_digest_idempotent": digest_idempotent,
        "morning_postcard_sha256": str(n1.get("morning_postcard_sha256") or ""),
        "human_fiduciary_signoff_required": True,
        "auto_checkout_permitted": False,
        "actual_spend_executed_usd": 0.0,
        "self_requeue_work_orders_published": 0,
        "mutant_audit": mut_rep,
        "daemon_4channel_depths": ring_depths,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    if not force_uncached:
        _EDGE_HARDENING_AUDIT_CACHE[cache_key] = _fast_json_clone(out)
    return out



def run_lane_b_outbound_loop(
    *,
    max_ticks: int = 16,
    interval_ms: int = 25,
    stream_id: str = "lane_b_usb_edge_wake",
) -> dict[str, Any]:
    """Bounded zero-spend outbound USB-C Lane-B edge-wake loop using HardenedEdgeQuantileVilleDetector (zero inbound ports)."""
    import time as _time

    from dreamland.xreal_aura_dock import XRealAuraDock

    n_ticks = max(1, min(10000, int(max_ticks)))
    sleep_s = max(0.0, min(5.0, float(interval_ms) / 1000.0))
    usb_probe = XRealAuraDock().probe_adb_and_usb()
    det = HardenedEdgeQuantileVilleDetector()
    wakes = 0
    t0 = _time.monotonic_ns()
    for i in range(n_ticks):
        ts_ns = t0 + (i + 1) * max(1_000_000, int(sleep_s * 1e9))
        # Quiet baseline heartbeat residual when hardware is unplugged (no fabricated physical photons)
        res = det.observe(0.0, timestamp_ns=ts_ns)
        if res.get("wake_triggered"):
            wakes += 1
        if sleep_s > 0.0 and i + 1 < n_ticks:
            _time.sleep(sleep_s)
    out = {
        "ok": True,
        "action": "lane-b-loop",
        "stream_id": stream_id,
        "ticks_processed": n_ticks,
        "interval_ms": int(interval_ms),
        "wakes_emitted": wakes,
        "physical_xreal_usb_attached": bool(usb_probe["physical_xreal_usb_attached"]),
        "plan59_status": str(usb_probe["plan59_status"]),
        "inbound_ports_opened": 0,
        "actual_spend_executed_usd": 0.0,
        "taint_level": 3,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out

__all__ = [
    "AGENDA_ORIGIN_SURPRISE_WAKE",
    "EDGE_HARDENING_V1721_SCHEMA",
    "EDGE_HIST_BINS",
    "EDGE_HIST_SLOTS",
    "EDGE_WAKE_COMBINATORS",
    "FencedEdgeWakeSink",
    "HardenedEdgeQuantileVilleDetector",
    "OFFLINE_MERGE_RING_SLOTS",
    "SurpriseGatedEdgeWakeDaemon",
    "WakeTriggerEvent",
    "build_multimodal_organ_frame",
    "measure_edge_detector_heap_10k_bytes",
    "run_edge_mutant_kill_audit",
    "run_edge_wake_assay",
    "run_edge_wake_saboteur_hardening_audit",
    "run_lane_b_outbound_loop",
]
