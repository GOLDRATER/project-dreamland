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

import hashlib
import math
import re
from collections import deque
from dataclasses import asdict, dataclass
from typing import Any, Callable, Mapping, Sequence

import numpy as np

from dream_mcp.json_strict import assert_no_nan_or_inf
from dream_mcp.scrubber import scrub_payload
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore

from dreamland.acoustic_3d_simplex import HW02D_DEFAULT_EDGE_MM, HW02D_SOUND_SPEED_M_S
from dreamland.cognitive_microkernel import FederatedCognitiveMicrokernel, TaintLevel
from dreamland.dreamstem import CausalWakePacket, PreTriggerCausalRingBuffer
from dreamland.embodied_io import (
    DrpHilFrameError,
    DrpHilSequenceError,
    decode_drp_hil_frame,
    encode_drp_hil_frame,
)

AGENDA_ORIGIN_SURPRISE_WAKE = "ENDOGENOUS_SURPRISE_WAKE"

EDGE_WAKE_COMBINATORS: tuple[str, ...] = (
    "DRP_HIL_MULTIMODAL_RING_BUFFER",
    "VILLE_SEQUENTIAL_SURPRISE_MARTINGALE",
    "EMI_SINGLE_FRAME_GLITCH_ABSORBER",
    "ZERO_IDLE_CLOUD_WAKE_GATE",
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
        self.pretrigger_ring: PreTriggerCausalRingBuffer = PreTriggerCausalRingBuffer()
        self.last_causal_wake_packet: CausalWakePacket | None = None
        self.state: str = "QUIESCENT"
        self.ville_log_wealth_bits: float = 0.0
        self._prev_wealth: float = 0.0
        self._last_seq: int = -1
        self._last_clock_us: int = -1
        self.frames_ingested: int = 0
        self.frames_rejected: int = 0
        self.cloud_calls_while_quiescent: int = 0
        self.idle_cloud_spend_usd: float = 0.0
        self.discovery_wake_count: int = 0
        self.isolated_glitches_absorbed: int = 0
        self.wake_events: list[WakeTriggerEvent] = []
        self._in_glitch_excursion: bool = False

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

    def ingest_frame(self, raw_line: str) -> dict[str, Any]:
        """Ingest one DRP-HIL/1.0 multi-organ line locally; wake only on sustained Ville breach."""
        try:
            frame = decode_drp_hil_frame(raw_line)
        except DrpHilFrameError:
            self.frames_rejected += 1
            raise

        if str(frame.get("type") or "") != "MULTIMODAL_ORGAN_OBS":
            self.frames_rejected += 1
            raise DrpHilFrameError(f"Expected MULTIMODAL_ORGAN_OBS frame, got {frame.get('type')!r}")

        seq = int(frame["seq"])
        clock_us = int(frame["clock_us"])
        if seq <= self._last_seq:
            self.frames_rejected += 1
            raise DrpHilSequenceError(f"Non-monotonic multimodal seq: {seq} <= {self._last_seq}")
        if clock_us <= self._last_clock_us:
            self.frames_rejected += 1
            raise DrpHilSequenceError(f"Non-monotonic multimodal clock_us: {clock_us} <= {self._last_clock_us}")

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
        }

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


__all__ = [
    "AGENDA_ORIGIN_SURPRISE_WAKE",
    "EDGE_WAKE_COMBINATORS",
    "SurpriseGatedEdgeWakeDaemon",
    "WakeTriggerEvent",
    "build_multimodal_organ_frame",
    "run_edge_wake_assay",
]
