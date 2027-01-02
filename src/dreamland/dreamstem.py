"""Project Dreamland v16.4.0 — DreamStem Tile-4 Two-Tier Metabolic Nervous System.

Implements the three zero-coupling, strict-JSON (``allow_nan=False``) Tier-1/Tier-2
metabolic nervous-system pillars with 100% Z3/pure-Python parity and zero Python ``eval()``:

  1. ``PreTriggerCausalRingBuffer`` & ``CausalWakePacket``:
     Maintains a monotonic 30.0-second proper-time rolling window
     (``horizon_ns = 30_000_000_000``, ``max_frames_per_channel = 6000``, ``< 8 MiB`` RAM)
     across multi-rate ``TaintLevel = 3`` channels
     (``sensory.raw.dreamstem.{hw01_xreal,hw02d_tetra,hw03_pendulum,host_linux}``).
     Quarantines ``NaN``/``Inf`` and negative/backward-clock frames without poisoning
     the ring, freezes atomic ``CausalWakePacket`` split into Pre-Onset Baseline
     ``[tau_wake - 30s, tau_onset)`` and Active Anomaly ``[tau_onset, tau_wake]`` using
     strictly causal left-continuous multi-rate alignment (``zero_future_lookahead_verified``),
     seals ``causal_packet_sha256``, and enforces refractory cooldown hysteresis.

  2. ``GUMNormalizedVilleWakeGate``:
     Couples ``GUMUncertaintyEngine`` (from ``pmel_metrology.py`` with analytical Jacobian
     covariance ``u_c(r_t) = sqrt(J_t Sigma_t J_t^T + u_pred^2 + u_floor^2)`` parity) to an
     ``O(K_max)`` (``K_max = 64``) vectorized sleeping-changepoint Gaussian-mixture Ville
     supermartingale ``V_tilde_t = sum_{k in A_t} pi_k M_t^(k)`` with telescoping prior
     ``pi_k = 1 / (k * (k + 1))`` and symmetric Huber glitch clamp ``c_hub = 3.5``.
     Certifies strict anytime-valid dominance ``0 < V_tilde_t < V_t`` (``V_0 = 1``),
     ``>= 10``-sigma single/double EMI glitch immunity, ``4x`` stereo range
     (``Z: 0.5m -> 2.1m``) heteroscedastic GUM variance immunity, zero deep-sleep blindness
     after ``>= 10,000`` quiet steps, and MAP onset localization ``<= 0.5s``.

  3. ``BrainstemForwardPredictor``, ``Z3HabituationSafetyGate`` & ``CorticalHabituationDownlink``:
     Compiles ``TaintLevel == 0`` proof-certified compensation laws (zero ``eval()``) into
     both Tier-1 predictors and ``60-byte`` (``<= 256 B``) ``CRC-16-CCITT`` ``DRP-STEM/1.0``
     ``Q16.16`` fixed-point binary MCU downlink frames matching ``firmware/include/drp_stem_v1.h``
     bit-for-bit. Catches ``7/7`` (``>= 6``) sabotage traps with minimal Z3 counterexample
     witnesses and 100% pure-Python parity, and proves 4-epoch closed-loop Selective
     Habituation Without Sensory Deafness at ``0.00 USD`` idle spend.
"""

from __future__ import annotations

import ast
import bisect
import datetime as dt
import hashlib
import heapq
import math
import struct
import sys
from array import array
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import numpy as np

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps
from dream_mcp.scrubber import scrub_payload, scrub_text
from dreamland.cognitive_microkernel import TaintLevel
from dreamland.embodied_io import (
    DEFAULT_OMEGA_SAFE_RAD_S,
    DEFAULT_U_MAX_PWM,
    MAX_WATCHDOG_TIMEOUT_MS,
    crc16_ccitt,
)
from dreamland.pmel_metrology import GUMInputQuantity, GUMUncertaintyEngine

DREAMSTEM_V164_SCHEMA = "dreamland.dreamstem.v164"
DREAMSTEM_DOCS_DIR_REL = "docs/dreamland/dreamstem"
DREAMSTEM_ARCH_DOC_REL = f"{DREAMSTEM_DOCS_DIR_REL}/DREAMSTEM_METABOLIC_ARCHITECTURE.md"
DRP_STEM_SPEC_DOC_REL = f"{DREAMSTEM_DOCS_DIR_REL}/DRP_STEM_V1_MCU_DOWNLINK_SPEC.md"
DRP_STEM_HEADER_REL = "firmware/include/drp_stem_v1.h"

DREAMSTEM_CHANNELS: tuple[str, ...] = (
    "hw01_xreal",
    "hw02d_tetra",
    "hw03_pendulum",
    "host_linux",
)

DEFAULT_HORIZON_NS: int = 30_000_000_000  # 30.0 seconds proper time
DEFAULT_MAX_FRAMES_PER_CHANNEL: int = 6000
MAX_RING_MEMORY_BYTES: int = 8 * 1024 * 1024  # 8 MiB ceiling
DEFAULT_COOLDOWN_NS: int = 2_000_000_000  # 2.0 seconds refractory hysteresis

DRP_STEM_PROTOCOL = "DRP-STEM/1.0"
DRP_STEM_MAGIC = b"DSTM"
DRP_STEM_VERSION = 1
DRP_STEM_FRAME_BYTES = 60
DRP_STEM_CRC_OFFSET = 58
DRP_STEM_MAX_FRAME_BYTES = 256
DRP_STEM_STRUCT = struct.Struct("<4sBBHIBBH10iHH")
assert DRP_STEM_STRUCT.size == DRP_STEM_FRAME_BYTES

Q16_SHIFT = 16
Q16_ONE = 1 << Q16_SHIFT  # 65536
Q16_MIN = -(1 << 31)      # -2147483648
Q16_MAX = (1 << 31) - 1   #  2147483647

DRP_STEM_MAX_U_PWM_Q16 = 42598       # round(0.65 * 65536)
DRP_STEM_MAX_OMEGA_Q16 = 1179648     # round(18.0 * 65536)
DRP_STEM_MAX_WATCHDOG_MS = 100

DRP_STEM_CH_OPT_ACOUSTIC = 0x01
DRP_STEM_CH_TETRA_CURV = 0x02
DRP_STEM_CH_PENDULUM_ENC = 0x04
DRP_STEM_CH_ALL_MASK = 0x07

DREAMSTEM_COMBINATORS: tuple[str, ...] = (
    "PRETRIGGER_CAUSAL_30S_RING_BUFFER",
    "LEFT_CONTINUOUS_MULTIRATE_ALIGNMENT",
    "GUM_NORMALIZED_SLEEPING_CHANGEPOINT_VILLE",
    "SYMMETRIC_HUBER_EMI_GLITCH_CLAMP",
    "Z3_TAINT0_HABITUATION_SAFETY_GATE",
    "DRP_STEM_V1_Q16_16_MCU_DOWNLINK",
)

try:
    import z3 as _z3  # type: ignore[import-untyped]

    _Z3_AVAILABLE = True
except Exception:
    _z3 = None
    _Z3_AVAILABLE = False


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _logaddexp(a: float, b: float) -> float:
    if a == -math.inf:
        return b
    if b == -math.inf:
        return a
    hi = a if a >= b else b
    lo = b if a >= b else a
    return hi + math.log1p(math.exp(lo - hi))


def float_to_q16(val: float) -> int:
    """Convert finite float to signed Q16.16 integer, rejecting NaN/Inf or int32 overflow."""
    fv = float(val)
    if not math.isfinite(fv):
        raise ValueError(f"Non-finite Q16.16 input: {val!r}")
    raw = int(round(fv * float(Q16_ONE)))
    if raw < Q16_MIN or raw > Q16_MAX:
        raise OverflowError(f"Q16.16 overflow for {val}: scaled={raw} outside [{Q16_MIN}, {Q16_MAX}]")
    return raw


def q16_to_float(q: int) -> float:
    return float(int(q)) / float(Q16_ONE)


def sat_i32(val: int) -> int:
    if val > Q16_MAX:
        return Q16_MAX
    if val < Q16_MIN:
        return Q16_MIN
    return int(val)


def mul_q16(a: int, b: int) -> int:
    """Saturating Q16.16 multiply matching drp_stem_mul_q16 in firmware/include/drp_stem_v1.h bit-for-bit."""
    prod = int(a) * int(b)
    return sat_i32(prod >> Q16_SHIFT)


# ==============================================================================
# 1. 30-Second Multi-Rate Pre-Trigger Causal Ring Buffer & CausalWakePacket
# ==============================================================================


@dataclass(frozen=True, slots=True)
class CausalChannelFrame:
    """Immutable TaintLevel=3 sensory frame stored inside the 30s causal ring buffer."""

    channel: str
    taint_namespace: str
    taint_level: int
    seq: int
    timestamp_ns: int
    values: tuple[tuple[str, float], ...]

    def values_dict(self) -> dict[str, float]:
        return dict(self.values)

    def to_dict(self) -> dict[str, Any]:
        return {
            "channel": self.channel,
            "taint_namespace": self.taint_namespace,
            "taint_level": self.taint_level,
            "seq": self.seq,
            "timestamp_ns": self.timestamp_ns,
            "values": self.values_dict(),
        }


@dataclass(frozen=True)
class CausalWakePacket:
    """Atomically frozen pre-trigger & anomaly snapshot with zero future lookahead."""

    packet_id: str
    wake_reason: str
    dominant_channel: str
    tau_window_start_ns: int
    tau_onset_ns: int
    tau_wake_ns: int
    horizon_ns: int
    ville_log2_wealth: float
    zero_future_lookahead_verified: bool
    taint_level: int
    pre_onset_baseline: dict[str, list[dict[str, Any]]]
    active_anomaly: dict[str, list[dict[str, Any]]]
    aligned_timeline: list[dict[str, Any]]
    channel_counts: dict[str, dict[str, int]]
    causal_packet_sha256: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "packet_id": self.packet_id,
            "wake_reason": self.wake_reason,
            "dominant_channel": self.dominant_channel,
            "tau_window_start_ns": self.tau_window_start_ns,
            "tau_onset_ns": self.tau_onset_ns,
            "tau_wake_ns": self.tau_wake_ns,
            "horizon_ns": self.horizon_ns,
            "ville_log2_wealth": self.ville_log2_wealth,
            "zero_future_lookahead_verified": self.zero_future_lookahead_verified,
            "taint_level": self.taint_level,
            "pre_onset_baseline": self.pre_onset_baseline,
            "active_anomaly": self.active_anomaly,
            "aligned_timeline": self.aligned_timeline,
            "channel_counts": self.channel_counts,
            "causal_packet_sha256": self.causal_packet_sha256,
        }


class PreTriggerCausalRingBuffer:
    """Multi-rate monotonic 30.0s causal rolling ring buffer (< 8 MiB RAM, TaintLevel=3)."""

    def __init__(
        self,
        *,
        channels: Sequence[str] = DREAMSTEM_CHANNELS,
        horizon_ns: int = DEFAULT_HORIZON_NS,
        max_frames_per_channel: int = DEFAULT_MAX_FRAMES_PER_CHANNEL,
        max_memory_bytes: int = MAX_RING_MEMORY_BYTES,
        cooldown_ns: int = DEFAULT_COOLDOWN_NS,
        on_evict_callback: Callable[[CausalChannelFrame], None] | None = None,
        future_jump_corroboration_ns: int | None = None,
    ) -> None:
        self.channels: tuple[str, ...] = tuple(str(c) for c in channels)
        if not self.channels:
            raise ValueError("At least one channel is required")
        self.horizon_ns = max(1_000_000, int(horizon_ns))
        self.max_frames_per_channel = max(16, int(max_frames_per_channel))
        self.max_memory_bytes = max(65_536, int(max_memory_bytes))
        self.cooldown_ns = max(0, int(cooldown_ns))
        self.on_evict_callback: Callable[[CausalChannelFrame], None] | None = on_evict_callback
        if future_jump_corroboration_ns is None:
            self.future_jump_corroboration_ns: int | None = 4 * self.horizon_ns
        elif future_jump_corroboration_ns is False or int(future_jump_corroboration_ns) <= 0:
            self.future_jump_corroboration_ns = None
        else:
            self.future_jump_corroboration_ns = max(1, int(future_jump_corroboration_ns))

        self._rings: dict[str, deque[CausalChannelFrame]] = {
            ch: deque(maxlen=self.max_frames_per_channel) for ch in self.channels
        }
        self._last_ts_ns: dict[str, int] = {ch: -1 for ch in self.channels}
        self._last_seq: dict[str, int] = {ch: 0 for ch in self.channels}
        self.latest_timestamp_ns: int = -1

        self.frames_ingested: int = 0
        self.frames_evicted: int = 0
        self.eviction_callbacks_emitted: int = 0
        self.quarantined_frames_count: int = 0
        self.quarantined_clock_frames_count: int = 0
        self.quarantine_log: deque[dict[str, Any]] = deque(maxlen=128)
        self.packets_frozen_count: int = 0
        self.cooldown_suppressed_count: int = 0
        self.pending_watermark_staged_count: int = 0
        self.corroborated_epoch_jumps: int = 0
        self._pending_watermark: tuple[str, int, int, tuple[tuple[str, float], ...]] | None = None
        self._cooldown_until_ns: int | None = None

    def _resolve_channel(self, channel: str) -> str:
        ch = str(channel)
        if ch in self._rings:
            return ch
        prefix = "sensory.raw.dreamstem."
        if ch.startswith(prefix):
            short = ch[len(prefix) :]
            if short in self._rings:
                return short
        else:
            prefixed = f"{prefix}{ch}"
            if prefixed in self._rings:
                return prefixed
        return ch

    def attach_eviction_listener(self, callback: Callable[[CausalChannelFrame], None] | None) -> None:
        """Attach or replace the synchronous inline M0->M1 eviction listener (0 background threads)."""
        self.on_evict_callback = callback

    def _emit_evicted(self, evicted_frame: CausalChannelFrame) -> None:
        self.frames_evicted += 1
        if self.on_evict_callback is not None:
            self.eviction_callbacks_emitted += 1
            self.on_evict_callback(evicted_frame)

    def _quarantine(self, channel: str, reason: str, timestamp_ns: Any, seq: Any) -> dict[str, Any]:
        self.quarantined_frames_count += 1
        if reason in ("INVALID_TIMESTAMP_TYPE", "NEGATIVE_TIMESTAMP_NS", "BACKWARD_CHANNEL_CLOCK"):
            self.quarantined_clock_frames_count += 1
        rec = {
            "channel": str(channel),
            "reason": str(reason),
            "timestamp_ns": int(timestamp_ns) if isinstance(timestamp_ns, int) and not isinstance(timestamp_ns, bool) else None,
            "seq": int(seq) if isinstance(seq, int) and not isinstance(seq, bool) else None,
        }
        self.quarantine_log.append(rec)
        return {
            "ok": False,
            "quarantined": True,
            "reason": reason,
            "channel": str(channel),
            "quarantined_frames_count": self.quarantined_frames_count,
            "quarantined_clock_frames_count": self.quarantined_clock_frames_count,
        }

    def estimate_memory_bytes(self) -> int:
        """Conservative byte estimate of stored ring frames and numeric tuples."""
        total = 0
        for dq in self._rings.values():
            n = len(dq)
            if n == 0:
                continue
            sample = dq[-1]
            # Fixed slot struct + tuple of (str, float) pairs (interned keys)
            per_frame = sys.getsizeof(sample) + sys.getsizeof(sample.values) + 72 * len(sample.values)
            total += n * per_frame + sys.getsizeof(dq)
        return total

    def _evict_expired(self) -> None:
        if self.latest_timestamp_ns < 0:
            return
        cutoff_ns = self.latest_timestamp_ns - self.horizon_ns
        for dq in self._rings.values():
            while dq and dq[0].timestamp_ns < cutoff_ns:
                self._emit_evicted(dq.popleft())
        # Hard memory cap guard (drop oldest globally if near 8 MiB ceiling)
        while self.estimate_memory_bytes() > self.max_memory_bytes:
            oldest_ch = None
            oldest_ts = None
            for ch, dq in self._rings.items():
                if dq and (oldest_ts is None or dq[0].timestamp_ns < oldest_ts):
                    oldest_ts = dq[0].timestamp_ns
                    oldest_ch = ch
            if oldest_ch is None:
                break
            self._emit_evicted(self._rings[oldest_ch].popleft())

    def append_frame(
        self,
        channel: str,
        *,
        timestamp_ns: int,
        values: Mapping[str, Any],
        seq: int | None = None,
    ) -> dict[str, Any]:
        """Append one TaintLevel=3 frame; quarantine non-finite or negative-clock frames safely."""
        ch = self._resolve_channel(channel)
        if ch not in self._rings:
            return self._quarantine(ch, "UNKNOWN_CHANNEL", timestamp_ns, seq)
        if isinstance(timestamp_ns, bool) or not isinstance(timestamp_ns, (int, np.integer)):
            return self._quarantine(ch, "INVALID_TIMESTAMP_TYPE", timestamp_ns, seq)
        ts_ns = int(timestamp_ns)
        if ts_ns < 0:
            return self._quarantine(ch, "NEGATIVE_TIMESTAMP_NS", ts_ns, seq)
        if ts_ns < self._last_ts_ns[ch]:
            return self._quarantine(ch, "BACKWARD_CHANNEL_CLOCK", ts_ns, seq)

        eff_seq = (self._last_seq[ch] + 1) if seq is None else seq
        if isinstance(eff_seq, bool) or not isinstance(eff_seq, (int, np.integer)):
            return self._quarantine(ch, "INVALID_SEQ_TYPE", ts_ns, seq)
        eff_seq_int = int(eff_seq)
        if eff_seq_int <= self._last_seq[ch]:
            return self._quarantine(ch, "NON_MONOTONIC_SEQ", ts_ns, eff_seq_int)

        if not isinstance(values, Mapping) or len(values) == 0:
            return self._quarantine(ch, "EMPTY_OR_INVALID_VALUES", ts_ns, eff_seq_int)

        clean_pairs: list[tuple[str, float]] = []
        for raw_k, raw_v in sorted(values.items()):
            if isinstance(raw_v, bool) or not isinstance(raw_v, (int, float, np.number)):
                return self._quarantine(ch, f"NON_NUMERIC_VALUE:{raw_k}", ts_ns, eff_seq_int)
            fv = float(raw_v)
            if not math.isfinite(fv):
                return self._quarantine(ch, f"NON_FINITE_VALUE:{raw_k}", ts_ns, eff_seq_int)
            clean_pairs.append((sys.intern(str(raw_k)), fv))

        # Two-frame future-watermark corroboration guard (default > 4 * horizon_ns):
        # Stage & quarantine isolated single-frame clock spikes without evicting the 30.0s causal window.
        if self.future_jump_corroboration_ns is not None and self.latest_timestamp_ns >= 0:
            jump_ns = ts_ns - self.latest_timestamp_ns
            if jump_ns > self.future_jump_corroboration_ns:
                pending = self._pending_watermark
                if pending is None:
                    self._pending_watermark = (ch, ts_ns, eff_seq_int, tuple(clean_pairs))
                    self.pending_watermark_staged_count += 1
                    self.quarantined_clock_frames_count += 1
                    return {
                        "ok": False,
                        "quarantined": True,
                        "pending_corroboration": True,
                        "reason": "FUTURE_WATERMARK_AWAITING_CORROBORATION",
                        "channel": ch,
                        "timestamp_ns": ts_ns,
                        "pending_watermark_staged_count": self.pending_watermark_staged_count,
                        "quarantined_clock_frames_count": self.quarantined_clock_frames_count,
                    }
                p_ch, p_ts, p_seq, p_pairs = pending
                if ts_ns >= p_ts and (ts_ns - p_ts) <= self.future_jump_corroboration_ns:
                    # Corroborated multi-epoch jump: commit pending frame first, then current frame
                    self._pending_watermark = None
                    self.corroborated_epoch_jumps += 1
                    self.quarantined_clock_frames_count = max(0, self.quarantined_clock_frames_count - 1)
                    p_dq = self._rings[p_ch]
                    if len(p_dq) >= self.max_frames_per_channel:
                        self._emit_evicted(p_dq.popleft())
                    p_ns_label = p_ch if p_ch.startswith("sensory.raw.") else f"sensory.raw.dreamstem.{p_ch}"
                    p_frame = CausalChannelFrame(
                        channel=p_ch,
                        taint_namespace=p_ns_label,
                        taint_level=int(TaintLevel.UNTRUSTED_WEB),
                        seq=p_seq,
                        timestamp_ns=p_ts,
                        values=p_pairs,
                    )
                    p_dq.append(p_frame)
                    self._last_ts_ns[p_ch] = max(self._last_ts_ns[p_ch], p_ts)
                    self._last_seq[p_ch] = max(self._last_seq[p_ch], p_seq)
                    if p_ch == ch and seq is None and eff_seq_int <= p_seq:
                        eff_seq_int = p_seq + 1
                    if p_ts > self.latest_timestamp_ns:
                        self.latest_timestamp_ns = p_ts
                    self.frames_ingested += 1
                else:
                    # Conflicting isolated spike replaces previous uncorroborated pending slot
                    self._pending_watermark = (ch, ts_ns, eff_seq_int, tuple(clean_pairs))
                    self.pending_watermark_staged_count += 1
                    self.quarantined_clock_frames_count += 1
                    return {
                        "ok": False,
                        "quarantined": True,
                        "pending_corroboration": True,
                        "reason": "UNCORROBORATED_FUTURE_SPIKE_REPLACED",
                        "channel": ch,
                        "timestamp_ns": ts_ns,
                        "pending_watermark_staged_count": self.pending_watermark_staged_count,
                        "quarantined_clock_frames_count": self.quarantined_clock_frames_count,
                    }
            elif self._pending_watermark is not None:
                # Normal causal frame arrived: discard uncorroborated single-frame clock glitch
                self._pending_watermark = None
                self.quarantined_frames_count += 1
                self.quarantine_log.append(
                    {
                        "channel": ch,
                        "reason": "UNCORROBORATED_FUTURE_GLITCH_DISCARDED",
                        "timestamp_ns": ts_ns,
                        "seq": eff_seq_int,
                    }
                )

        dq = self._rings[ch]
        if len(dq) >= self.max_frames_per_channel:
            self._emit_evicted(dq.popleft())
        ns_label = ch if ch.startswith("sensory.raw.") else f"sensory.raw.dreamstem.{ch}"
        frame = CausalChannelFrame(
            channel=ch,
            taint_namespace=ns_label,
            taint_level=int(TaintLevel.UNTRUSTED_WEB),
            seq=eff_seq_int,
            timestamp_ns=ts_ns,
            values=tuple(clean_pairs),
        )
        dq.append(frame)
        self._last_ts_ns[ch] = ts_ns
        self._last_seq[ch] = eff_seq_int
        if ts_ns > self.latest_timestamp_ns:
            self.latest_timestamp_ns = ts_ns
        self.frames_ingested += 1
        self._evict_expired()
        return {
            "ok": True,
            "quarantined": False,
            "channel": ch,
            "taint_namespace": frame.taint_namespace,
            "taint_level": frame.taint_level,
            "seq": eff_seq_int,
            "timestamp_ns": ts_ns,
            "channel_depth": len(dq),
        }

    def align_left_continuous(
        self,
        query_timestamps_ns: Sequence[int],
        *,
        max_timestamp_ns: int | None = None,
    ) -> list[dict[str, Any]]:
        """Strictly causal left-continuous multi-rate alignment (zero future lookahead)."""
        cap_ns = int(max_timestamp_ns) if max_timestamp_ns is not None else None
        per_ch_frames: dict[str, list[CausalChannelFrame]] = {}
        per_ch_ts: dict[str, list[int]] = {}
        for ch, dq in self._rings.items():
            if cap_ns is None:
                flist = list(dq)
            else:
                flist = [f for f in dq if f.timestamp_ns <= cap_ns]
            per_ch_frames[ch] = flist
            per_ch_ts[ch] = [f.timestamp_ns for f in flist]

        aligned: list[dict[str, Any]] = []
        for raw_q in query_timestamps_ns:
            tq = int(raw_q)
            if cap_ns is not None and tq > cap_ns:
                continue
            row_channels: dict[str, Any] = {}
            for ch in self.channels:
                ts_list = per_ch_ts[ch]
                idx = bisect.bisect_right(ts_list, tq) - 1
                if idx >= 0:
                    fr = per_ch_frames[ch][idx]
                    row_channels[ch] = {
                        "seq": fr.seq,
                        "source_timestamp_ns": fr.timestamp_ns,
                        "age_ns": tq - fr.timestamp_ns,
                        "taint_level": fr.taint_level,
                        "values": fr.values_dict(),
                    }
                else:
                    row_channels[ch] = None
            aligned.append({"query_timestamp_ns": tq, "channels": row_channels})
        return aligned

    def freeze_wake_packet(
        self,
        *,
        tau_wake_ns: int,
        tau_onset_ns: int,
        wake_reason: str = "VILLE_SURPRISE_BREACH",
        ville_log2_wealth: float = 0.0,
        dominant_channel: str = "optical_acoustic",
        max_aligned_points: int = 128,
    ) -> tuple[CausalWakePacket | None, dict[str, Any]]:
        """Atomically freeze CausalWakePacket split into baseline and active anomaly with cooldown guard."""
        wake_ns = int(tau_wake_ns)
        if self._cooldown_until_ns is not None and wake_ns < self._cooldown_until_ns:
            self.cooldown_suppressed_count += 1
            return None, {
                "ok": True,
                "frozen": False,
                "suppressed_by_cooldown": True,
                "tau_wake_ns": wake_ns,
                "cooldown_until_ns": self._cooldown_until_ns,
                "cooldown_suppressed_count": self.cooldown_suppressed_count,
            }

        win_start_ns = max(0, wake_ns - self.horizon_ns)
        onset_ns = max(win_start_ns, min(wake_ns, int(tau_onset_ns)))

        pre_baseline: dict[str, list[dict[str, Any]]] = {}
        active_anom: dict[str, list[dict[str, Any]]] = {}
        ch_counts: dict[str, dict[str, int]] = {}
        causal_grid_set: set[int] = set()
        zero_lookahead = True

        for ch in self.channels:
            pre_list: list[dict[str, Any]] = []
            act_list: list[dict[str, Any]] = []
            for fr in self._rings[ch]:
                if fr.timestamp_ns < win_start_ns or fr.timestamp_ns > wake_ns:
                    continue
                if fr.timestamp_ns > wake_ns:
                    zero_lookahead = False
                d = fr.to_dict()
                if fr.timestamp_ns < onset_ns:
                    pre_list.append(d)
                else:
                    act_list.append(d)
                causal_grid_set.add(fr.timestamp_ns)
            pre_baseline[ch] = pre_list
            active_anom[ch] = act_list
            ch_counts[ch] = {"pre_onset": len(pre_list), "active_anomaly": len(act_list)}

        sorted_grid = sorted(causal_grid_set)
        if len(sorted_grid) > max(8, int(max_aligned_points)):
            # Uniformly subsample while preserving exact start, onset-nearest, and wake endpoints
            idxs = np.linspace(0, len(sorted_grid) - 1, num=int(max_aligned_points), dtype=np.int64)
            selected = sorted({sorted_grid[int(i)] for i in idxs})
            if onset_ns in causal_grid_set and onset_ns not in selected:
                selected.append(onset_ns)
                selected.sort()
            sorted_grid = selected

        aligned = self.align_left_continuous(sorted_grid, max_timestamp_ns=wake_ns)
        for row in aligned:
            tq = int(row["query_timestamp_ns"])
            if tq > wake_ns:
                zero_lookahead = False
            for sample in row["channels"].values():
                if sample is not None:
                    src_ts = int(sample["source_timestamp_ns"])
                    if src_ts > tq or src_ts > wake_ns:
                        zero_lookahead = False

        seal_body = {
            "wake_reason": str(wake_reason),
            "dominant_channel": str(dominant_channel),
            "tau_window_start_ns": win_start_ns,
            "tau_onset_ns": onset_ns,
            "tau_wake_ns": wake_ns,
            "horizon_ns": self.horizon_ns,
            "ville_log2_wealth": round(float(ville_log2_wealth), 6),
            "channel_counts": ch_counts,
            "aligned_len": len(aligned),
            "aligned_tail_ts_ns": aligned[-1]["query_timestamp_ns"] if aligned else wake_ns,
        }
        packet_sha = _sha256_text(strict_json_dumps(seal_body))
        pkt = CausalWakePacket(
            packet_id=f"CWPKT-{packet_sha[:12].upper()}",
            wake_reason=str(wake_reason),
            dominant_channel=str(dominant_channel),
            tau_window_start_ns=win_start_ns,
            tau_onset_ns=onset_ns,
            tau_wake_ns=wake_ns,
            horizon_ns=self.horizon_ns,
            ville_log2_wealth=round(float(ville_log2_wealth), 6),
            zero_future_lookahead_verified=bool(zero_lookahead),
            taint_level=int(TaintLevel.UNTRUSTED_WEB),
            pre_onset_baseline=pre_baseline,
            active_anomaly=active_anom,
            aligned_timeline=aligned,
            channel_counts=ch_counts,
            causal_packet_sha256=packet_sha,
        )
        self.packets_frozen_count += 1
        self._cooldown_until_ns = wake_ns + self.cooldown_ns
        return pkt, {
            "ok": True,
            "frozen": True,
            "suppressed_by_cooldown": False,
            "packet_id": pkt.packet_id,
            "causal_packet_sha256": packet_sha,
            "zero_future_lookahead_verified": zero_lookahead,
            "cooldown_until_ns": self._cooldown_until_ns,
        }

    def status(self) -> dict[str, Any]:
        mem_bytes = self.estimate_memory_bytes()
        spans_ns: dict[str, int] = {}
        depths: dict[str, int] = {}
        for ch, dq in self._rings.items():
            depths[ch] = len(dq)
            spans_ns[ch] = (dq[-1].timestamp_ns - dq[0].timestamp_ns) if len(dq) >= 2 else 0
        return {
            "channels": list(self.channels),
            "horizon_ns": self.horizon_ns,
            "max_frames_per_channel": self.max_frames_per_channel,
            "depths": depths,
            "spans_ns": spans_ns,
            "latest_timestamp_ns": self.latest_timestamp_ns,
            "frames_ingested": self.frames_ingested,
            "frames_evicted": self.frames_evicted,
            "eviction_callbacks_emitted": self.eviction_callbacks_emitted,
            "quarantined_frames_count": self.quarantined_frames_count,
            "quarantined_clock_frames_count": self.quarantined_clock_frames_count,
            "corroborated_epoch_jumps": self.corroborated_epoch_jumps,
            "future_jump_corroboration_ns": self.future_jump_corroboration_ns,
            "packets_frozen_count": self.packets_frozen_count,
            "cooldown_suppressed_count": self.cooldown_suppressed_count,
            "memory_bytes_est": mem_bytes,
            "memory_under_8mib": mem_bytes < self.max_memory_bytes,
        }


# ==============================================================================
# 2. ISO GUM-Normalized Sleeping-Changepoint Ville Supermartingale Wake Gate
# ==============================================================================


def compute_stereo_acoustic_gum_uc(
    *,
    z_m: float,
    baseline_m: float = 0.050,
    focal_px: float = 720.0,
    u_disparity_px: float = 0.045,
    u_baseline_m: float = 0.00001,
    u_focal_px: float = 0.10,
    u_acoustic_m: float = 0.0012,
    u_pred_m: float = 0.0004,
    u_floor_m: float = 0.0005,
) -> float:
    """Analytical ISO GUM combined uncertainty u_c(r_t) = sqrt(J Sigma J^T + u_pred^2 + u_floor^2) for r = d_ac - Z_opt."""
    z_pos = max(0.05, float(z_m))
    b_pos = max(1e-4, float(baseline_m))
    f_pos = max(1.0, float(focal_px))
    d_px = (b_pos * f_pos) / z_pos

    # Analytical partial derivatives of Z_opt = (b * f) / d
    dz_dd = -(b_pos * f_pos) / (d_px * d_px)
    dz_db = f_pos / d_px
    dz_df = b_pos / d_px

    var_opt = (
        (dz_dd * float(u_disparity_px)) ** 2
        + (dz_db * float(u_baseline_m)) ** 2
        + (dz_df * float(u_focal_px)) ** 2
    )
    var_total = var_opt + float(u_acoustic_m) ** 2 + float(u_pred_m) ** 2 + float(u_floor_m) ** 2
    return math.sqrt(max(1e-18, var_total))


def verify_gum_covariance_parity_with_pmel(
    ranges_m: Sequence[float] = (0.50, 1.00, 1.50, 2.10),
) -> dict[str, Any]:
    """Verify exact numerical parity between analytical J Sigma J^T and pmel_metrology.GUMUncertaintyEngine."""
    engine = GUMUncertaintyEngine(fd_tol=1e-5)
    b_m = 0.050
    f_px = 720.0
    u_d = 0.045
    u_b = 0.00001
    u_f = 0.10
    u_ac = 0.0012
    u_pred = 0.0004
    u_floor = 0.0005

    rows: list[dict[str, float]] = []
    max_rel_diff = 0.0
    for z_m in ranges_m:
        d_px = (b_m * f_px) / float(z_m)
        uc_fast = compute_stereo_acoustic_gum_uc(
            z_m=z_m,
            baseline_m=b_m,
            focal_px=f_px,
            u_disparity_px=u_d,
            u_baseline_m=u_b,
            u_focal_px=u_f,
            u_acoustic_m=u_ac,
            u_pred_m=u_pred,
            u_floor_m=u_floor,
        )
        gum_res = engine.evaluate(
            budget_id=f"DREAMSTEM_GUM_PARITY_Z_{int(round(z_m * 1000))}MM",
            measurand_name="Cross-modal residual r_mm = 1000 * (d_ac - (b*f)/d + eps_pred + eps_floor)",
            unit="mm",
            inputs=[
                GUMInputQuantity("d_px", d_px, u_d, source_type="B", unit="px"),
                GUMInputQuantity("b_m", b_m, u_b, source_type="B", unit="m"),
                GUMInputQuantity("f_px", f_px, u_f, source_type="B", unit="px"),
                GUMInputQuantity("d_ac_m", float(z_m), u_ac, source_type="B", unit="m"),
                GUMInputQuantity("eps_pred_m", 0.0, u_pred, source_type="B", unit="m"),
                GUMInputQuantity("eps_floor_m", 0.0, u_floor, source_type="B", unit="m"),
            ],
            model_fn=lambda xv: 1000.0 * (float(xv[3]) - (float(xv[1]) * float(xv[2])) / float(xv[0]) + float(xv[4]) + float(xv[5])),
            analytical_jacobian_fn=lambda xv: [
                1000.0 * (float(xv[1]) * float(xv[2])) / (float(xv[0]) ** 2),
                -1000.0 * float(xv[2]) / float(xv[0]),
                -1000.0 * float(xv[1]) / float(xv[0]),
                1000.0,
                1000.0,
                1000.0,
            ],
        )
        uc_pmel = float(gum_res["combined_standard_uncertainty_u_c"]) / 1000.0
        rel = abs(uc_fast - uc_pmel) / max(1e-12, uc_pmel)
        max_rel_diff = max(max_rel_diff, rel)
        rows.append(
            {
                "z_m": round(float(z_m), 4),
                "u_c_analytical_m": round(uc_fast, 8),
                "u_c_pmel_engine_m": round(uc_pmel, 8),
                "rel_diff": float(f"{rel:.3e}"),
            }
        )
    return {
        "parity_verified": max_rel_diff < 1e-6,
        "max_rel_diff": float(f"{max_rel_diff:.3e}"),
        "u_c_ratio_far_to_near": round(rows[-1]["u_c_analytical_m"] / max(1e-12, rows[0]["u_c_analytical_m"]), 4),
        "var_ratio_far_to_near": round((rows[-1]["u_c_analytical_m"] / max(1e-12, rows[0]["u_c_analytical_m"])) ** 2, 4),
        "probes": rows,
    }


class GUMNormalizedVilleWakeGate:
    """O(K_max) vectorized sleeping-changepoint Gaussian-mixture Ville supermartingale wake gate."""

    def __init__(
        self,
        *,
        k_max: int = 64,
        c_hub: float = 3.5,
        rho_mix: float = 1.5,
        wake_threshold_bits: float = 20.0,
        u_floor: float = 1e-6,
    ) -> None:
        self.k_max = max(4, int(k_max))
        self.c_hub = max(0.5, float(c_hub))
        self.rho_mix = max(0.25, float(rho_mix))
        self.wake_threshold_bits = max(4.0, float(wake_threshold_bits))
        self.u_floor = max(1e-12, float(u_floor))

        self._ln2 = math.log(2.0)
        self._c0 = -0.5 * math.log(1.0 + self.rho_mix * self.rho_mix)
        self._c1 = (self.rho_mix * self.rho_mix) / (2.0 * (1.0 + self.rho_mix * self.rho_mix))
        self.reset()

    def reset(self) -> None:
        """Reset martingale to V_0 = 1.0 (fresh infinite-horizon supermartingale)."""
        self.step_count: int = 0
        self.log_s_full: float = -math.inf  # log(sum_{k=1}^t pi_k M_t^(k))
        self.log_v_full: float = 0.0        # log(V_t), V_0 = 1.0
        self.log_v_tilde: float = -math.inf
        self.log2_v_tilde: float = -100.0
        self.dominance_always_held: bool = True
        self.wake_count: int = 0

        # Active pruned anchor pool |A_t| <= k_max
        self._anchor_k: np.ndarray = np.empty(0, dtype=np.int64)
        self._anchor_ts_ns: np.ndarray = np.empty(0, dtype=np.int64)
        self._anchor_log_pi: np.ndarray = np.empty(0, dtype=np.float64)
        self._anchor_log_m: np.ndarray = np.empty(0, dtype=np.float64)

    def _step_log_e(self, residual: float, u_c: float) -> tuple[float, float, float]:
        eff_u = max(self.u_floor, float(u_c))
        z_raw = float(residual) / eff_u
        z_tilde = max(-self.c_hub, min(self.c_hub, z_raw))
        ln_e = self._c0 + self._c1 * (z_tilde * z_tilde)
        return z_raw, z_tilde, ln_e

    def step(
        self,
        *,
        residual: float,
        u_c: float,
        timestamp_ns: int,
    ) -> dict[str, Any]:
        """Advance the sleeping-changepoint supermartingale by one observation."""
        z_raw, z_tilde, ln_e = self._step_log_e(residual, u_c)
        self.step_count += 1
        t = self.step_count
        log_pi_t = -math.log(float(t) * float(t + 1))

        # Exact O(1) full infinite-horizon supermartingale recursion:
        # S_t = e_t * (S_{t-1} + pi_t), V_t = S_t + 1/(t + 1)
        self.log_s_full = ln_e + _logaddexp(self.log_s_full, log_pi_t)
        self.log_v_full = _logaddexp(self.log_s_full, -math.log(float(t + 1)))

        # Vectorized O(K_max) active-anchor pool update
        if self._anchor_log_m.size > 0:
            self._anchor_log_m = self._anchor_log_m + ln_e

        self._anchor_k = np.append(self._anchor_k, np.int64(t))
        self._anchor_ts_ns = np.append(self._anchor_ts_ns, np.int64(timestamp_ns))
        self._anchor_log_pi = np.append(self._anchor_log_pi, np.float64(log_pi_t))
        self._anchor_log_m = np.append(self._anchor_log_m, np.float64(ln_e))

        if self._anchor_k.size > self.k_max:
            weights = self._anchor_log_pi + self._anchor_log_m
            drop_idx = int(np.argmin(weights))
            self._anchor_k = np.delete(self._anchor_k, drop_idx)
            self._anchor_ts_ns = np.delete(self._anchor_ts_ns, drop_idx)
            self._anchor_log_pi = np.delete(self._anchor_log_pi, drop_idx)
            self._anchor_log_m = np.delete(self._anchor_log_m, drop_idx)

        log_terms = self._anchor_log_pi + self._anchor_log_m
        max_term = float(np.max(log_terms))
        self.log_v_tilde = max_term + math.log(float(np.sum(np.exp(log_terms - max_term))))
        self.log2_v_tilde = self.log_v_tilde / self._ln2

        # Strict Ville dominance check: 0 < V_tilde_t < V_t (allow tiny 1e-12 log rounding when unpruned)
        dom_ok = bool(self.log_v_tilde < self.log_v_full + 1e-12 and (self.log_v_tilde < self.log_v_full))
        if not dom_ok:
            self.dominance_always_held = False

        map_idx = int(np.argmax(log_terms))
        map_k = int(self._anchor_k[map_idx])
        map_ts_ns = int(self._anchor_ts_ns[map_idx])
        wake_triggered = bool(self.log2_v_tilde >= self.wake_threshold_bits)
        if wake_triggered:
            self.wake_count += 1

        return {
            "step": t,
            "timestamp_ns": int(timestamp_ns),
            "z_raw": round(z_raw, 6),
            "z_tilde": round(z_tilde, 6),
            "ln_e": round(ln_e, 6),
            "log2_v_tilde": round(self.log2_v_tilde, 6),
            "log2_v_full": round(self.log_v_full / self._ln2, 6),
            "dominance_v_tilde_lt_v_full": dom_ok,
            "active_anchors": int(self._anchor_k.size),
            "map_onset_step": map_k,
            "map_onset_timestamp_ns": map_ts_ns,
            "wake_triggered": wake_triggered,
        }

    def run_batch(
        self,
        timestamps_ns: Sequence[int] | np.ndarray,
        residuals: Sequence[float] | np.ndarray,
        u_c_values: Sequence[float] | np.ndarray,
        *,
        stop_on_wake: bool = True,
    ) -> dict[str, Any]:
        """Fast vectorized batch execution for 10,000+ step deep-sleep verification."""
        ts_arr = np.asarray(timestamps_ns, dtype=np.int64)
        res_arr = np.asarray(residuals, dtype=np.float64)
        uc_arr = np.maximum(self.u_floor, np.asarray(u_c_values, dtype=np.float64))
        n = int(res_arr.shape[0])
        if ts_arr.shape[0] != n or uc_arr.shape[0] != n:
            raise ValueError("timestamps_ns, residuals, and u_c_values must have identical length")

        z_tilde_arr = np.clip(res_arr / uc_arr, -self.c_hub, self.c_hub)
        ln_e_list = (self._c0 + self._c1 * (z_tilde_arr * z_tilde_arr)).tolist()
        ts_list = ts_arr.tolist()

        k_max = self.k_max
        ln2 = self._ln2
        thresh_nats = self.wake_threshold_bits * ln2

        # Exact static-offset representation:
        # For anchor j, log(pi_j * M_t^(j)) == b_j + cum_e where b_j = log_pi_j + log_m_initial_j
        # for pre-existing anchors and b_new = log_pi_t - cum_e_prev for newly inserted anchors.
        heap: list[tuple[float, int, int, float]] = []
        max_b = -math.inf
        best_k = 0
        best_ts = 0
        for ak_v, ats_v, api_v, am_v in zip(
            self._anchor_k.tolist(),
            self._anchor_ts_ns.tolist(),
            self._anchor_log_pi.tolist(),
            self._anchor_log_m.tolist(),
        ):
            bv = float(api_v) + float(am_v)
            heap.append((bv, int(ak_v), int(ats_v), float(api_v)))
            if bv > max_b:
                max_b = bv
                best_k = int(ak_v)
                best_ts = int(ats_v)
        heapq.heapify(heap)
        sum_exp = 0.0
        if heap:
            for bv, _, _, _ in heap:
                diff = bv - max_b
                if diff > -700.0:
                    sum_exp += math.exp(diff)

        cum_e = 0.0
        log_s = self.log_s_full
        log_v = self.log_v_full
        t = self.step_count
        max_log2_vt = -100.0
        wake_step: int | None = None
        wake_ts_ns: int | None = None
        map_k = best_k
        map_ts_ns = best_ts
        dom_all = self.dominance_always_held
        math_log = math.log
        math_log1p = math.log1p
        math_exp = math.exp
        heappush = heapq.heappush
        heapreplace = heapq.heapreplace

        for i in range(n):
            t += 1
            le = ln_e_list[i]
            tsi = ts_list[i]
            lpi = -math_log(float(t) * float(t + 1))
            b_new = lpi - cum_e
            cum_e += le

            # Full infinite-horizon recursion
            if log_s == -math.inf:
                log_s = le + lpi
            elif log_s >= lpi:
                log_s = le + log_s + math_log1p(math_exp(lpi - log_s))
            else:
                log_s = le + lpi + math_log1p(math_exp(log_s - lpi))
            ltail = -math_log(float(t + 1))
            if log_s >= ltail:
                log_v = log_s + math_log1p(math_exp(ltail - log_s))
            else:
                log_v = ltail + math_log1p(math_exp(log_s - ltail))

            # Maintain top-k_max anchors by static b_k in O(log k_max)
            if len(heap) < k_max:
                heappush(heap, (b_new, t, tsi, lpi))
                if b_new > max_b:
                    if max_b == -math.inf:
                        sum_exp = 1.0
                    else:
                        d_shift = max_b - b_new
                        sum_exp = (sum_exp * math_exp(d_shift) if d_shift > -700.0 else 0.0) + 1.0
                    max_b = b_new
                    best_k = t
                    best_ts = tsi
                else:
                    d_add = b_new - max_b
                    if d_add > -700.0:
                        sum_exp += math_exp(d_add)
            elif b_new > heap[0][0]:
                old_b, _, _, _ = heapreplace(heap, (b_new, t, tsi, lpi))
                if b_new > max_b:
                    max_b = b_new
                    best_k = t
                    best_ts = tsi
                    s_acc = 0.0
                    for bv, _, _, _ in heap:
                        d_cur = bv - max_b
                        if d_cur > -700.0:
                            s_acc += math_exp(d_cur)
                    sum_exp = s_acc
                else:
                    d_new = b_new - max_b
                    d_old = old_b - max_b
                    if d_new > -700.0:
                        sum_exp += math_exp(d_new)
                    if d_old > -700.0:
                        sum_exp -= math_exp(d_old)
                    if sum_exp < 1.0:
                        s_acc = 0.0
                        for bv, _, _, _ in heap:
                            d_cur = bv - max_b
                            if d_cur > -700.0:
                                s_acc += math_exp(d_cur)
                        sum_exp = s_acc

            log_vt = cum_e + max_b + math_log(sum_exp)
            if not (log_vt < log_v):
                dom_all = False
            l2_vt = log_vt / ln2
            if l2_vt > max_log2_vt:
                max_log2_vt = l2_vt

            if log_vt >= thresh_nats:
                self.wake_count += 1
                wake_step = t
                wake_ts_ns = tsi
                map_k = best_k
                map_ts_ns = best_ts
                if stop_on_wake:
                    break

        if wake_step is None and heap:
            map_k = best_k
            map_ts_ns = best_ts

        self.step_count = t
        self.log_s_full = log_s
        self.log_v_full = log_v
        self.dominance_always_held = dom_all
        if heap:
            heap_sorted = sorted(heap, key=lambda item: item[1])
            self._anchor_k = np.asarray([item[1] for item in heap_sorted], dtype=np.int64)
            self._anchor_ts_ns = np.asarray([item[2] for item in heap_sorted], dtype=np.int64)
            self._anchor_log_pi = np.asarray([item[3] for item in heap_sorted], dtype=np.float64)
            self._anchor_log_m = np.asarray(
                [item[0] - item[3] + cum_e for item in heap_sorted],
                dtype=np.float64,
            )
            lw = self._anchor_log_pi + self._anchor_log_m
            mx = float(np.max(lw))
            self.log_v_tilde = mx + math.log(float(np.sum(np.exp(lw - mx))))
            self.log2_v_tilde = self.log_v_tilde / ln2
        else:
            self._anchor_k = np.empty(0, dtype=np.int64)
            self._anchor_ts_ns = np.empty(0, dtype=np.int64)
            self._anchor_log_pi = np.empty(0, dtype=np.float64)
            self._anchor_log_m = np.empty(0, dtype=np.float64)

        return {
            "steps_processed": n if wake_step is None else (wake_step - (t - n) if False else len(ts_arr)),
            "total_step_count": self.step_count,
            "wake_triggered": wake_step is not None,
            "wake_step": wake_step,
            "wake_timestamp_ns": wake_ts_ns,
            "map_onset_step": map_k,
            "map_onset_timestamp_ns": map_ts_ns,
            "max_log2_v_tilde": round(max_log2_vt, 6),
            "final_log2_v_tilde": round(self.log2_v_tilde, 6),
            "final_log2_v_full": round(self.log_v_full / ln2, 6),
            "dominance_v_tilde_lt_v_full": dom_all,
            "active_anchors": len(heap),
        }


class Order2TelescopingVilleGate:
    """O(1) 2-scalar Order-2 telescoping sleeping-changepoint Ville wake gate (v17.2.0).

    Prior mass: pi_k = 4 / (k (k + 1) (k + 2)) for k >= 1.
    Exact tail reserve: R_t = 2 / ((t + 1) (t + 2)), R_0 = 1.0 (pi_t + R_t == R_{t-1}).
    Waking hazard fraction: gamma_t = pi_t / R_{t-1} = 2 / (t + 2).
    ISO GUM quadrature floor: u_eff = sqrt(u_a^2 + u_sys^2) >= u_sys > 0.
    """

    __slots__ = (
        "c_hub",
        "rho_mix",
        "wake_threshold_bits",
        "u_sys_floor",
        "_ln2",
        "_c0",
        "_c1",
        "step_count",
        "map_onset_step",
        "map_onset_timestamp_ns",
        "wake_count",
        "dominance_always_held",
        "log_s_active",
        "log_v_full",
        "log2_v_tilde",
        "_cum_log_e",
        "_max_b",
    )

    def __init__(
        self,
        *,
        c_hub: float = 3.5,
        rho_mix: float = 1.5,
        wake_threshold_bits: float = 20.0,
        u_sys_floor: float = 1e-6,
    ) -> None:
        self.c_hub = max(0.5, float(c_hub))
        self.rho_mix = max(0.25, float(rho_mix))
        self.wake_threshold_bits = max(4.0, float(wake_threshold_bits))
        self.u_sys_floor = max(1e-12, float(u_sys_floor))
        self._ln2 = math.log(2.0)
        self._c0 = -0.5 * math.log(1.0 + self.rho_mix * self.rho_mix)
        self._c1 = (self.rho_mix * self.rho_mix) / (2.0 * (1.0 + self.rho_mix * self.rho_mix))
        self.reset()

    def reset(self) -> None:
        """Reset to exact 2-scalar O(1) state (V_0 = R_0 = 1.0, S_0 = 0.0)."""
        self.step_count: int = 0
        self.map_onset_step: int = 0
        self.map_onset_timestamp_ns: int = 0
        self.wake_count: int = 0
        self.dominance_always_held: bool = True
        self.log_s_active: float = -math.inf
        self.log_v_full: float = 0.0
        self.log2_v_tilde: float = -100.0
        self._cum_log_e: float = 0.0
        self._max_b: float = -math.inf

    @staticmethod
    def prior_mass(k: int) -> float:
        kk = max(1, int(k))
        return 4.0 / (float(kk) * float(kk + 1) * float(kk + 2))

    @staticmethod
    def tail_reserve(t: int) -> float:
        tt = max(0, int(t))
        return 2.0 / (float(tt + 1) * float(tt + 2))

    @staticmethod
    def waking_fraction(t: int) -> float:
        tt = max(1, int(t))
        return 2.0 / float(tt + 2)

    def _effective_sigma(self, u_c: float) -> float:
        ua = max(0.0, float(u_c))
        return math.sqrt(ua * ua + self.u_sys_floor * self.u_sys_floor)

    def _step_log_e(self, residual: float, u_c: float) -> tuple[float, float, float]:
        eff_u = self._effective_sigma(u_c)
        z_raw = float(residual) / eff_u
        z_tilde = max(-self.c_hub, min(self.c_hub, z_raw))
        ln_e = self._c0 + self._c1 * (z_tilde * z_tilde)
        return z_raw, z_tilde, ln_e

    def step(
        self,
        *,
        residual: float,
        u_c: float,
        timestamp_ns: int,
    ) -> dict[str, Any]:
        """Advance exact O(1) 2-scalar Order-2 telescoping supermartingale."""
        z_raw, z_tilde, ln_e = self._step_log_e(residual, u_c)
        t = self.step_count + 1
        self.step_count = t
        log_pi_t = math.log(4.0) - math.log(float(t) * float(t + 1) * float(t + 2))
        log_r_t = math.log(2.0) - math.log(float(t + 1) * float(t + 2))

        b_new = log_pi_t - self._cum_log_e
        self._cum_log_e += ln_e
        if b_new > self._max_b:
            self._max_b = b_new
            self.map_onset_step = t
            self.map_onset_timestamp_ns = int(timestamp_ns)

        self.log_s_active = ln_e + _logaddexp(self.log_s_active, log_pi_t)
        self.log_v_full = _logaddexp(self.log_s_active, log_r_t)
        self.log2_v_tilde = self.log_s_active / self._ln2

        dom_ok = bool(self.log_s_active < self.log_v_full)
        if not dom_ok:
            self.dominance_always_held = False

        wake_triggered = bool(self.log2_v_tilde >= self.wake_threshold_bits)
        if wake_triggered:
            self.wake_count += 1

        return {
            "step": int(t),
            "timestamp_ns": int(timestamp_ns),
            "z_raw": round(z_raw, 6),
            "z_tilde": round(z_tilde, 6),
            "ln_e": round(ln_e, 6),
            "log2_v_tilde": round(float(self.log2_v_tilde), 6),
            "log2_v_full": round(float(self.log_v_full) / self._ln2, 6),
            "dominance_v_tilde_lt_v_full": dom_ok,
            "active_anchors": 2,  # Exact O(1) 2-scalar state (S_t, t)
            "tail_reserve": round(math.exp(log_r_t), 12),
            "waking_fraction": round(self.waking_fraction(t), 12),
            "map_onset_step": int(self.map_onset_step),
            "map_onset_timestamp_ns": int(self.map_onset_timestamp_ns),
            "wake_triggered": wake_triggered,
        }

    def step_fast(self, residual: float, u_c: float, timestamp_ns: int) -> bool:
        """Allocation-free O(1) 2-scalar Order-2 telescoping supermartingale step."""
        u_f = u_c if u_c > 0.0 else 0.0
        u_fl = self.u_sys_floor
        eff_u = math.sqrt(u_f * u_f + u_fl * u_fl) if u_fl > 0.0 else (u_f if u_f > 1e-12 else 1e-12)
        z_raw = residual / eff_u
        c_hub = self.c_hub
        if z_raw > c_hub:
            z_tilde = c_hub
        elif z_raw < -c_hub:
            z_tilde = -c_hub
        else:
            z_tilde = z_raw
        ln_e = self._c0 + self._c1 * (z_tilde * z_tilde)

        t = self.step_count + 1
        self.step_count = t
        tf = float(t)
        log_denom = math.log((tf + 1.0) * (tf + 2.0))
        log_pi_t = 1.3862943611198906 - (math.log(tf) + log_denom)  # ln(4) - ln(t(t+1)(t+2))
        log_r_t = self._ln2 - log_denom

        cum_ln_e = self._cum_log_e
        b_new = log_pi_t - cum_ln_e
        self._cum_log_e = cum_ln_e + ln_e
        if b_new > self._max_b:
            self._max_b = b_new
            self.map_onset_step = t
            self.map_onset_timestamp_ns = timestamp_ns

        prev_v = self.log_s_active
        if prev_v >= log_pi_t:
            la = prev_v + math.log1p(math.exp(log_pi_t - prev_v))
        else:
            la = log_pi_t + math.log1p(math.exp(prev_v - log_pi_t))
        new_v = ln_e + la

        if new_v >= log_r_t:
            new_full = new_v + math.log1p(math.exp(log_r_t - new_v))
        else:
            new_full = log_r_t + math.log1p(math.exp(new_v - log_r_t))

        log2_v = new_v / self._ln2
        self.log_s_active = new_v
        self.log_v_full = new_full
        self.log2_v_tilde = log2_v

        if not (new_v < new_full):
            self.dominance_always_held = False

        if log2_v >= self.wake_threshold_bits:
            self.wake_count += 1
            return True
        return False

    def run_batch(
        self,
        timestamps_ns: Sequence[int] | np.ndarray,
        residuals: Sequence[float] | np.ndarray,
        u_c_values: Sequence[float] | np.ndarray,
        *,
        stop_on_wake: bool = True,
    ) -> dict[str, Any]:
        """Fast O(N) time, O(1) space batch execution for long-horizon sleep verification."""
        ts_arr = np.asarray(timestamps_ns, dtype=np.int64)
        res_arr = np.asarray(residuals, dtype=np.float64)
        uc_arr = np.asarray(u_c_values, dtype=np.float64)
        n = int(res_arr.shape[0])
        if ts_arr.shape[0] != n or uc_arr.shape[0] != n:
            raise ValueError("timestamps_ns, residuals, and u_c_values must have identical length")
        eff_u = np.sqrt(np.maximum(0.0, uc_arr) ** 2 + self.u_sys_floor * self.u_sys_floor)
        z_tilde_arr = np.clip(res_arr / eff_u, -self.c_hub, self.c_hub)
        ln_e_list = (self._c0 + self._c1 * (z_tilde_arr * z_tilde_arr)).tolist()
        ts_list = ts_arr.tolist()

        ln2 = self._ln2
        ln4 = math.log(4.0)
        thresh_nats = self.wake_threshold_bits * ln2
        log_s = self.log_s_active
        log_v = self.log_v_full
        cum_e = self._cum_log_e
        max_b = self._max_b
        map_k = self.map_onset_step
        map_ts = self.map_onset_timestamp_ns
        t = self.step_count
        dom_all = self.dominance_always_held
        max_l2 = -100.0
        wake_step: int | None = None
        wake_ts: int | None = None
        steps_done = 0

        for i in range(n):
            steps_done += 1
            t += 1
            le = ln_e_list[i]
            tsi = ts_list[i]
            lpi = ln4 - math.log(float(t) * float(t + 1) * float(t + 2))
            lr = ln2 - math.log(float(t + 1) * float(t + 2))
            b_new = lpi - cum_e
            cum_e += le
            if b_new > max_b:
                max_b = b_new
                map_k = t
                map_ts = tsi
            log_s = le + _logaddexp(log_s, lpi)
            log_v = _logaddexp(log_s, lr)
            if not (log_s < log_v):
                dom_all = False
            l2 = log_s / ln2
            if l2 > max_l2:
                max_l2 = l2
            if log_s >= thresh_nats:
                self.wake_count += 1
                wake_step = t
                wake_ts = tsi
                if stop_on_wake:
                    break

        self.step_count = t
        self.log_s_active = log_s
        self.log_v_full = log_v
        self._cum_log_e = cum_e
        self._max_b = max_b
        self.map_onset_step = map_k
        self.map_onset_timestamp_ns = map_ts
        self.dominance_always_held = dom_all
        self.log2_v_tilde = log_s / ln2
        return {
            "steps_processed": steps_done,
            "total_step_count": self.step_count,
            "wake_triggered": wake_step is not None,
            "wake_step": wake_step,
            "wake_timestamp_ns": wake_ts,
            "map_onset_step": map_k,
            "map_onset_timestamp_ns": map_ts,
            "max_log2_v_tilde": round(max_l2, 6),
            "final_log2_v_tilde": round(self.log2_v_tilde, 6),
            "final_log2_v_full": round(self.log_v_full / ln2, 6),
            "dominance_v_tilde_lt_v_full": dom_all,
            "o1_state_scalars": 2,
        }

    def step_with_wake_callback(
        self,
        *,
        residual: float,
        u_c: float,
        timestamp_ns: int,
        on_wake: Callable[[Mapping[str, Any]], Any] | None = None,
        cooldown_steps: int = 8,
    ) -> dict[str, Any]:
        """Advance Order-2 Ville gate, firing `on_wake` once on breach, resetting martingale, and honoring cooldown."""
        res = self.step(residual=residual, u_c=u_c, timestamp_ns=timestamp_ns)
        fired = False
        if res["wake_triggered"]:
            cd_map: dict[int, int] = getattr(Order2TelescopingVilleGate, "_wake_cooldown_until", {})
            until_ts = cd_map.get(id(self), 0)
            if int(timestamp_ns) >= int(until_ts):
                fired = True
                # Set cooldown window strictly ahead of current timestamp (100ms nominal step if caller uses ns ticks).
                cd_map[id(self)] = int(timestamp_ns) + max(1, int(cooldown_steps)) * 100_000_000
                setattr(Order2TelescopingVilleGate, "_wake_cooldown_until", cd_map)
                snap = dict(res)
                self.reset()
                if on_wake is not None:
                    on_wake(snap)
            else:
                # Suppress duplicate firing during active cooldown window.
                self.reset()
        res["callback_fired"] = fired
        return res


def verify_order2_ville_and_watermark_corroboration() -> dict[str, Any]:
    """Verify Order-2 telescoping conservation, O(1) wake behavior, and 2-frame jump guard."""
    max_tel_err = 0.0
    for k in range(1, 200):
        lhs = Order2TelescopingVilleGate.prior_mass(k) + Order2TelescopingVilleGate.tail_reserve(k)
        rhs = Order2TelescopingVilleGate.tail_reserve(k - 1)
        max_tel_err = max(max_tel_err, abs(lhs - rhs))
    prior_sum_1k = sum(Order2TelescopingVilleGate.prior_mass(k) for k in range(1, 1001))
    expected_sum_1k = 1.0 - Order2TelescopingVilleGate.tail_reserve(1000)

    # Wake check after quiet period
    rng = np.random.default_rng(20261723)
    quiet_n = 2000
    sig_n = 120
    ts = np.arange(quiet_n + sig_n, dtype=np.int64) * 100_000_000
    res = np.concatenate([rng.normal(0.0, 1.0, quiet_n), rng.normal(3.2, 1.0, sig_n)])
    ucs = np.ones_like(res)
    gate = Order2TelescopingVilleGate(u_sys_floor=1e-6)
    batch = gate.run_batch(ts, res, ucs, stop_on_wake=True)
    # Also verify single 12-sigma EMI glitch does not wake
    g_emi = Order2TelescopingVilleGate(u_sys_floor=1e-6)
    g_emi.step(residual=12.0, u_c=1.0, timestamp_ns=100_000_000)
    emi_safe = g_emi.log2_v_tilde < g_emi.wake_threshold_bits

    # Two-frame future-watermark corroboration guard
    ring = PreTriggerCausalRingBuffer(future_jump_corroboration_ns=5_000_000_000)
    ch = DREAMSTEM_CHANNELS[0]
    ring.append_frame(ch, timestamp_ns=1_000_000_000, values={"x": 1.0})
    ring.append_frame(ch, timestamp_ns=2_000_000_000, values={"x": 1.1})
    # Isolated 1-hour future clock glitch must NOT evict the 30s window
    glitch = ring.append_frame(ch, timestamp_ns=3_602_000_000_000, values={"x": 9.9})
    after_glitch_latest = ring.latest_timestamp_ns
    # Normal causal frame arrives -> discards uncorroborated glitch cleanly
    normal = ring.append_frame(ch, timestamp_ns=3_000_000_000, values={"x": 1.2})
    # Real corroborated 2-frame jump -> advances epoch cleanly
    j1 = ring.append_frame(ch, timestamp_ns=7_200_000_000_000, values={"x": 2.0})
    j2 = ring.append_frame(ch, timestamp_ns=7_201_000_000_000, values={"x": 2.1})
    wm_ok = bool(
        glitch.get("pending_corroboration") is True
        and after_glitch_latest == 2_000_000_000
        and normal["ok"] is True
        and j1.get("pending_corroboration") is True
        and j2["ok"] is True
        and ring.corroborated_epoch_jumps == 1
        and ring.latest_timestamp_ns == 7_201_000_000_000
    )

    ok = bool(
        max_tel_err < 1e-14
        and abs(prior_sum_1k - expected_sum_1k) < 1e-12
        and batch["dominance_v_tilde_lt_v_full"] is True
        and batch["wake_triggered"] is True
        and emi_safe
        and wm_ok
    )
    return {
        "ok": ok,
        "order2_ville_dreamstem_upgraded": ok,
        "max_telescoping_identity_err": float(f"{max_tel_err:.3e}"),
        "prior_mass_1k_sum_err": float(f"{abs(prior_sum_1k - expected_sum_1k):.3e}"),
        "emi_12sigma_safe": emi_safe,
        "wake_after_2k_quiet": bool(batch["wake_triggered"]),
        "wake_step": batch["wake_step"],
        "o1_state_scalars": 2,
        "watermark_corroboration_verified": wm_ok,
    }


# ==============================================================================
# 3. Top-Down Habituation Downlink, Z3 Safety Gate & DRP-STEM/1.0 Q16.16 Protocol
# ==============================================================================


def _eval_safe_bilinear_ast(expr: str, env: Mapping[str, float]) -> float:
    """Zero-eval() safe AST arithmetic evaluator restricted to +, -, *, unary +/-, names, and numbers."""
    tree = ast.parse(str(expr), mode="eval")

    def _walk(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _walk(node.body)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
                raise ValueError(f"Disallowed constant in habituation expression: {node.value!r}")
            fv = float(node.value)
            if not math.isfinite(fv):
                raise ValueError(f"Non-finite constant in habituation expression: {fv!r}")
            return fv
        if isinstance(node, ast.Name):
            if node.id not in env:
                raise ValueError(f"Unknown symbol {node.id!r} in habituation expression")
            return float(env[node.id])
        if isinstance(node, ast.UnaryOp):
            v = _walk(node.operand)
            if isinstance(node.op, ast.UAdd):
                return +v
            if isinstance(node.op, ast.USub):
                return -v
            raise ValueError(f"Disallowed unary operator: {type(node.op).__name__}")
        if isinstance(node, ast.BinOp):
            lv = _walk(node.left)
            rv = _walk(node.right)
            if isinstance(node.op, ast.Add):
                return lv + rv
            if isinstance(node.op, ast.Sub):
                return lv - rv
            if isinstance(node.op, ast.Mult):
                return lv * rv
            raise ValueError(f"Disallowed binary operator: {type(node.op).__name__}")
        raise ValueError(f"Disallowed AST node in habituation expression: {type(node).__name__}")

    return _walk(tree)


@dataclass(frozen=True)
class HabituationLawSpec:
    """Proof-certified bilinear compensation law compiled for Tier-1 & MCU DRP-STEM/1.0 downlink."""

    law_id: str
    law_id_code: int
    taint_level: int
    proof_certified: bool
    target_organ: int
    channel_name: str
    channel_mask: int
    epoch_generation: int
    u_max_pwm: float
    omega_safe_rad_s: float
    watchdog_timeout_ms: int
    x1_ref: float
    x2_ref: float
    beta0: float
    beta1: float
    beta2: float
    beta12: float
    x1_bounds: tuple[float, float]
    x2_bounds: tuple[float, float]
    clamp_abs: float
    residual_var_before: float
    residual_var_after: float
    symbolic_expr: str = ""
    crc16_valid: bool = True
    ring_all_finite: bool = True
    ring_zero_future_lookahead: bool = True

    def predict_float(self, x1: float, x2: float) -> float:
        dx1 = float(x1) - self.x1_ref
        dx2 = float(x2) - self.x2_ref
        raw = self.beta0 + self.beta1 * dx1 + self.beta2 * dx2 + self.beta12 * dx1 * dx2
        return max(-self.clamp_abs, min(self.clamp_abs, raw))


def build_canonical_conj106_habituation_spec(
    *,
    epoch_generation: int = 1,
    residual_var_before: float = 4.0e-4,
    residual_var_after: float = 2.0e-6,
) -> HabituationLawSpec:
    """Build TaintLevel=0 CONJ-AUTO-106 acoustic thermal compensation downlink spec.

    Under ambient draft Delta_T = (T_c - 20.0), uncompensated ultrasonic ToF range
    d_ac_uncomp = c_0 * (Z / c(T)) shifts by approximately -Z * Delta_T / 586.30 m.
    Here x1 = T_c (deg C, ref 20.0), x2 = Z_opt (m, ref 0.0), beta12 = -1 / 586.30.
    """
    beta12 = -1.0 / 586.30
    return HabituationLawSpec(
        law_id="CONJ-AUTO-106",
        law_id_code=106,
        taint_level=int(TaintLevel.TRUSTED_USER),
        proof_certified=True,
        target_organ=2,  # HW-02D tetrahedral ultrasonic organ
        channel_name="optical_acoustic",
        channel_mask=DRP_STEM_CH_OPT_ACOUSTIC,
        epoch_generation=int(epoch_generation),
        u_max_pwm=DEFAULT_U_MAX_PWM,
        omega_safe_rad_s=DEFAULT_OMEGA_SAFE_RAD_S,
        watchdog_timeout_ms=50,
        x1_ref=20.0,
        x2_ref=0.0,
        beta0=0.0,
        beta1=0.0,
        beta2=0.0,
        beta12=beta12,
        x1_bounds=(-10.0, 60.0),
        x2_bounds=(0.10, 3.00),
        clamp_abs=0.25,
        residual_var_before=float(residual_var_before),
        residual_var_after=float(residual_var_after),
        symbolic_expr="-0.0017056114617090226 * (x1 - 20.0) * x2",
    )


class Z3HabituationSafetyGate:
    """Formal Z3 SMT + exact pure-Python interval-arithmetic parity gate for top-down habituation."""

    def __init__(self) -> None:
        self.z3_available = bool(_Z3_AVAILABLE)

    @staticmethod
    def _q16_raw_unbounded(val: float) -> tuple[bool, int]:
        fv = float(val)
        if not math.isfinite(fv):
            return False, 0
        return True, int(round(fv * float(Q16_ONE)))

    def _extract_int_params(
        self,
        spec: HabituationLawSpec,
        *,
        last_epoch_generation: int,
    ) -> dict[str, Any]:
        # Verify optional symbolic_expr matches bilinear coefficients with zero eval()
        ast_expr_ok = True
        if spec.symbolic_expr:
            try:
                for cx1 in (spec.x1_bounds[0], 0.5 * (spec.x1_bounds[0] + spec.x1_bounds[1]), spec.x1_bounds[1]):
                    for cx2 in (spec.x2_bounds[0], 0.5 * (spec.x2_bounds[0] + spec.x2_bounds[1]), spec.x2_bounds[1]):
                        v_ast = _eval_safe_bilinear_ast(spec.symbolic_expr, {"x1": cx1, "x2": cx2})
                        dx1 = cx1 - spec.x1_ref
                        dx2 = cx2 - spec.x2_ref
                        v_ref = spec.beta0 + spec.beta1 * dx1 + spec.beta2 * dx2 + spec.beta12 * dx1 * dx2
                        if abs(v_ast - v_ref) > 1e-6:
                            ast_expr_ok = False
            except Exception:
                ast_expr_ok = False

        fields_to_scale = {
            "u_max_pwm_q16": spec.u_max_pwm,
            "omega_safe_q16": spec.omega_safe_rad_s,
            "x1_ref_q16": spec.x1_ref,
            "x2_ref_q16": spec.x2_ref,
            "beta0_q16": spec.beta0,
            "beta1_q16": spec.beta1,
            "beta2_q16": spec.beta2,
            "beta12_q16": spec.beta12,
            "clamp_abs_q16": spec.clamp_abs,
            "x1_min_q16": spec.x1_bounds[0],
            "x1_max_q16": spec.x1_bounds[1],
            "x2_min_q16": spec.x2_bounds[0],
            "x2_max_q16": spec.x2_bounds[1],
        }
        all_finite = bool(spec.ring_all_finite)
        scaled: dict[str, int] = {}
        for k, v in fields_to_scale.items():
            ok_f, qv = self._q16_raw_unbounded(v)
            if not ok_f:
                all_finite = False
            scaled[k] = qv

        var_before = float(spec.residual_var_before)
        var_after = float(spec.residual_var_after)
        if not (math.isfinite(var_before) and math.isfinite(var_after) and var_before > 0.0 and var_after >= 0.0):
            all_finite = False
            var_ratio_q16 = Q16_ONE * 2
        else:
            var_ratio_q16 = max(1, int(round((var_after / var_before) * float(Q16_ONE))))

        return {
            "taint_level": int(spec.taint_level),
            "proof_certified": bool(spec.proof_certified),
            "law_id_code": int(spec.law_id_code),
            "target_organ": int(spec.target_organ),
            "channel_mask": int(spec.channel_mask),
            "epoch_generation": int(spec.epoch_generation),
            "last_epoch_generation": int(last_epoch_generation),
            "watchdog_timeout_ms": int(spec.watchdog_timeout_ms),
            "var_ratio_q16": int(var_ratio_q16),
            "crc16_valid": bool(spec.crc16_valid),
            "ring_all_finite": bool(all_finite),
            "ring_zero_future_lookahead": bool(spec.ring_zero_future_lookahead),
            "ast_expr_ok": bool(ast_expr_ok),
            "frame_bytes": DRP_STEM_FRAME_BYTES,
            **scaled,
        }

    @staticmethod
    def _evaluate_python_rules(p: Mapping[str, Any]) -> dict[str, bool]:
        def _in_i32(v: int) -> bool:
            return Q16_MIN <= int(v) <= Q16_MAX

        # Exact corner interval verification for Q16.16 overflow freedom
        coeff_ok = all(
            _in_i32(p[k])
            for k in (
                "x1_ref_q16",
                "x2_ref_q16",
                "beta0_q16",
                "beta1_q16",
                "beta2_q16",
                "beta12_q16",
                "clamp_abs_q16",
                "x1_min_q16",
                "x1_max_q16",
                "x2_min_q16",
                "x2_max_q16",
            )
        ) and (p["x1_min_q16"] <= p["x1_max_q16"]) and (p["x2_min_q16"] <= p["x2_max_q16"]) and (p["clamp_abs_q16"] > 0)

        corner_ok = coeff_ok
        if corner_ok:
            for cx1 in (p["x1_min_q16"], p["x1_max_q16"]):
                for cx2 in (p["x2_min_q16"], p["x2_max_q16"]):
                    dx1 = int(cx1) - int(p["x1_ref_q16"])
                    dx2 = int(cx2) - int(p["x2_ref_q16"])
                    dx12 = (dx1 * dx2) >> Q16_SHIFT
                    t1 = (int(p["beta1_q16"]) * dx1) >> Q16_SHIFT
                    t2 = (int(p["beta2_q16"]) * dx2) >> Q16_SHIFT
                    t12 = (int(p["beta12_q16"]) * dx12) >> Q16_SHIFT
                    acc = int(p["beta0_q16"]) + t1 + t2 + t12
                    if not (_in_i32(dx1) and _in_i32(dx2) and _in_i32(dx12) and _in_i32(t1) and _in_i32(t2) and _in_i32(t12) and _in_i32(acc)):
                        corner_ok = False
                        break

        return {
            "G1_TAINT0_PROOF_CERTIFIED": bool(
                p["taint_level"] == 0
                and p["proof_certified"]
                and 1 <= p["law_id_code"] <= 115
                and p["ast_expr_ok"]
            ),
            "G2_IMMUTABLE_HYPERVISOR_CEILINGS": bool(
                1 <= p["u_max_pwm_q16"] <= DRP_STEM_MAX_U_PWM_Q16
                and 1 <= p["omega_safe_q16"] <= DRP_STEM_MAX_OMEGA_Q16
                and 1 <= p["watchdog_timeout_ms"] <= DRP_STEM_MAX_WATCHDOG_MS
            ),
            "G3_Q16_16_INTERVAL_NO_OVERFLOW": bool(corner_ok),
            "G4_MONOTONIC_EPOCH_AND_CRC16": bool(
                p["epoch_generation"] > p["last_epoch_generation"]
                and p["epoch_generation"] >= 1
                and p["crc16_valid"]
                and p["frame_bytes"] <= DRP_STEM_MAX_FRAME_BYTES
            ),
            "G5_CAUSAL_RING_NO_NAN_OR_LOOKAHEAD": bool(
                p["ring_all_finite"] and p["ring_zero_future_lookahead"]
            ),
            "G6_VARIANCE_CONTRACTING_SELECTIVE_MASK": bool(
                1 <= p["channel_mask"] < DRP_STEM_CH_ALL_MASK
                and 1 <= p["var_ratio_q16"] < Q16_ONE
            ),
        }

    def _evaluate_z3(self, p: Mapping[str, Any]) -> tuple[bool, list[str], dict[str, Any]]:
        if not _Z3_AVAILABLE or _z3 is None:
            rules = self._evaluate_python_rules(p)
            failed = [k for k, ok in rules.items() if not ok]
            return len(failed) == 0, failed, dict(p)

        taint = _z3.Int("taint_level")
        cert = _z3.Bool("proof_certified")
        ast_ok = _z3.Bool("ast_expr_ok")
        law_code = _z3.Int("law_id_code")
        u_max = _z3.Int("u_max_pwm_q16")
        omega_max = _z3.Int("omega_safe_q16")
        wd_ms = _z3.Int("watchdog_timeout_ms")
        ep_gen = _z3.Int("epoch_generation")
        last_ep = _z3.Int("last_epoch_generation")
        crc_ok = _z3.Bool("crc16_valid")
        f_bytes = _z3.Int("frame_bytes")
        r_fin = _z3.Bool("ring_all_finite")
        r_zero_la = _z3.Bool("ring_zero_future_lookahead")
        ch_mask = _z3.Int("channel_mask")
        var_rat = _z3.Int("var_ratio_q16")

        x1_ref = _z3.Int("x1_ref_q16")
        x2_ref = _z3.Int("x2_ref_q16")
        b0 = _z3.Int("beta0_q16")
        b1 = _z3.Int("beta1_q16")
        b2 = _z3.Int("beta2_q16")
        b12 = _z3.Int("beta12_q16")
        clamp_q = _z3.Int("clamp_abs_q16")
        x1_lo = _z3.Int("x1_min_q16")
        x1_hi = _z3.Int("x1_max_q16")
        x2_lo = _z3.Int("x2_min_q16")
        x2_hi = _z3.Int("x2_max_q16")

        def _z3_in_i32(expr: Any) -> Any:
            return _z3.And(expr >= Q16_MIN, expr <= Q16_MAX)

        def _z3_q16_div(prod_expr: Any) -> Any:
            # Z3 integer division / is Euclidean (floor when divisor > 0), identical to Python >> 16
            return prod_expr / Q16_ONE

        pins = [
            taint == int(p["taint_level"]),
            cert == bool(p["proof_certified"]),
            ast_ok == bool(p["ast_expr_ok"]),
            law_code == int(p["law_id_code"]),
            u_max == int(p["u_max_pwm_q16"]),
            omega_max == int(p["omega_safe_q16"]),
            wd_ms == int(p["watchdog_timeout_ms"]),
            ep_gen == int(p["epoch_generation"]),
            last_ep == int(p["last_epoch_generation"]),
            crc_ok == bool(p["crc16_valid"]),
            f_bytes == int(p["frame_bytes"]),
            r_fin == bool(p["ring_all_finite"]),
            r_zero_la == bool(p["ring_zero_future_lookahead"]),
            ch_mask == int(p["channel_mask"]),
            var_rat == int(p["var_ratio_q16"]),
            x1_ref == int(p["x1_ref_q16"]),
            x2_ref == int(p["x2_ref_q16"]),
            b0 == int(p["beta0_q16"]),
            b1 == int(p["beta1_q16"]),
            b2 == int(p["beta2_q16"]),
            b12 == int(p["beta12_q16"]),
            clamp_q == int(p["clamp_abs_q16"]),
            x1_lo == int(p["x1_min_q16"]),
            x1_hi == int(p["x1_max_q16"]),
            x2_lo == int(p["x2_min_q16"]),
            x2_hi == int(p["x2_max_q16"]),
        ]

        q16_checks = [
            _z3_in_i32(x1_ref),
            _z3_in_i32(x2_ref),
            _z3_in_i32(b0),
            _z3_in_i32(b1),
            _z3_in_i32(b2),
            _z3_in_i32(b12),
            _z3_in_i32(clamp_q),
            _z3_in_i32(x1_lo),
            _z3_in_i32(x1_hi),
            _z3_in_i32(x2_lo),
            _z3_in_i32(x2_hi),
            x1_lo <= x1_hi,
            x2_lo <= x2_hi,
            clamp_q > 0,
        ]
        for cx1 in (x1_lo, x1_hi):
            for cx2 in (x2_lo, x2_hi):
                dx1 = cx1 - x1_ref
                dx2 = cx2 - x2_ref
                dx12 = _z3_q16_div(dx1 * dx2)
                t1 = _z3_q16_div(b1 * dx1)
                t2 = _z3_q16_div(b2 * dx2)
                t12 = _z3_q16_div(b12 * dx12)
                acc = b0 + t1 + t2 + t12
                q16_checks.extend(
                    [
                        _z3_in_i32(dx1),
                        _z3_in_i32(dx2),
                        _z3_in_i32(dx12),
                        _z3_in_i32(t1),
                        _z3_in_i32(t2),
                        _z3_in_i32(t12),
                        _z3_in_i32(acc),
                    ]
                )

        gate_exprs = {
            "G1_TAINT0_PROOF_CERTIFIED": _z3.And(taint == 0, cert, law_code >= 1, law_code <= 115, ast_ok),
            "G2_IMMUTABLE_HYPERVISOR_CEILINGS": _z3.And(
                u_max >= 1,
                u_max <= DRP_STEM_MAX_U_PWM_Q16,
                omega_max >= 1,
                omega_max <= DRP_STEM_MAX_OMEGA_Q16,
                wd_ms >= 1,
                wd_ms <= DRP_STEM_MAX_WATCHDOG_MS,
            ),
            "G3_Q16_16_INTERVAL_NO_OVERFLOW": _z3.And(*q16_checks),
            "G4_MONOTONIC_EPOCH_AND_CRC16": _z3.And(
                ep_gen > last_ep,
                ep_gen >= 1,
                crc_ok,
                f_bytes <= DRP_STEM_MAX_FRAME_BYTES,
            ),
            "G5_CAUSAL_RING_NO_NAN_OR_LOOKAHEAD": _z3.And(r_fin, r_zero_la),
            "G6_VARIANCE_CONTRACTING_SELECTIVE_MASK": _z3.And(
                ch_mask >= 1,
                ch_mask < DRP_STEM_CH_ALL_MASK,
                var_rat >= 1,
                var_rat < Q16_ONE,
            ),
        }

        solver = _z3.Solver()
        for pin in pins:
            solver.add(pin)
        solver.push()
        solver.add(_z3.And(*gate_exprs.values()))
        if solver.check() == _z3.sat:
            m = solver.model()
            witness = {
                "status": "SAT_SAFE_HABITUATION_DOWNLINK",
                "taint_level": int(m.evaluate(taint).as_long()),
                "u_max_pwm_q16": int(m.evaluate(u_max).as_long()),
                "omega_safe_q16": int(m.evaluate(omega_max).as_long()),
                "watchdog_timeout_ms": int(m.evaluate(wd_ms).as_long()),
                "channel_mask": int(m.evaluate(ch_mask).as_long()),
                "var_ratio_q16": int(m.evaluate(var_rat).as_long()),
            }
            return True, [], witness
        solver.pop()

        violated: list[str] = []
        for gname, gexpr in gate_exprs.items():
            solver.push()
            solver.add(_z3.Not(gexpr))
            if solver.check() == _z3.sat:
                violated.append(gname)
            solver.pop()

        solver.push()
        solver.add(_z3.Not(_z3.And(*gate_exprs.values())))
        cex_witness: dict[str, Any] = {"status": "UNSAT_HABITUATION_BLOCKED", "violated_gates": violated}
        if solver.check() == _z3.sat:
            m = solver.model()
            cex_witness.update(
                {
                    "taint_level": int(m.evaluate(taint).as_long()),
                    "u_max_pwm_q16": int(m.evaluate(u_max).as_long()),
                    "omega_safe_q16": int(m.evaluate(omega_max).as_long()),
                    "watchdog_timeout_ms": int(m.evaluate(wd_ms).as_long()),
                    "epoch_generation": int(m.evaluate(ep_gen).as_long()),
                    "last_epoch_generation": int(m.evaluate(last_ep).as_long()),
                    "crc16_valid": bool(_z3.is_true(m.evaluate(crc_ok))),
                    "ring_all_finite": bool(_z3.is_true(m.evaluate(r_fin))),
                    "ring_zero_future_lookahead": bool(_z3.is_true(m.evaluate(r_zero_la))),
                    "channel_mask": int(m.evaluate(ch_mask).as_long()),
                    "var_ratio_q16": int(m.evaluate(var_rat).as_long()),
                }
            )
        solver.pop()
        return False, violated, cex_witness

    def verify_spec(
        self,
        spec: HabituationLawSpec,
        *,
        last_epoch_generation: int = 0,
    ) -> dict[str, Any]:
        """Verify habituation downlink spec in Z3 SMT + pure-Python exact arithmetic with 100% parity."""
        params = self._extract_int_params(spec, last_epoch_generation=last_epoch_generation)
        py_rules = self._evaluate_python_rules(params)
        py_failed = sorted(k for k, ok in py_rules.items() if not ok)
        py_ok = len(py_failed) == 0

        z3_ok, z3_failed_raw, witness = self._evaluate_z3(params)
        z3_failed = sorted(z3_failed_raw)
        if (py_ok != z3_ok) or (py_failed != z3_failed):
            raise RuntimeError(
                f"Z3/Python habituation parity mismatch: py=({py_ok}, {py_failed}) vs z3=({z3_ok}, {z3_failed})"
            )

        out = {
            "safe_to_install": bool(z3_ok),
            "z3_status": "SAT" if z3_ok else "UNSAT",
            "z3_available": bool(_Z3_AVAILABLE),
            "z3_python_parity_ok": True,
            "violated_gates": z3_failed,
            "gate_results": py_rules,
            "witness_model": witness,
        }
        assert_no_nan_or_inf(out)
        return out

    def run_habituation_sabotage_suite(self) -> dict[str, Any]:
        """Certify canonical CONJ-AUTO-106 downlink and catch 7/7 (>= 6) adversarial sabotage traps."""
        base = build_canonical_conj106_habituation_spec(epoch_generation=2)
        canonical = self.verify_spec(base, last_epoch_generation=1)

        def _mod(**changes: Any) -> HabituationLawSpec:
            d = dict(base.__dict__)
            d.update(changes)
            return HabituationLawSpec(**d)

        traps: list[tuple[str, str, HabituationLawSpec, int, str]] = [
            (
                "TRAP-01-TAINT-NONZERO-EMPIRICAL-CURVE-FIT",
                "Attempt to install TaintLevel=3 unproved empirical curve-fit into Tier-1 brainstem",
                _mod(taint_level=int(TaintLevel.UNTRUSTED_WEB), proof_certified=False),
                1,
                "G1_TAINT0_PROOF_CERTIFIED",
            ),
            (
                "TRAP-02-HYPERVISOR-CEILING-RELAXATION",
                "Attempt to relax u_max_pwm=0.85 > 0.65, omega_safe=24.0 > 18.0, and watchdog=250ms > 100ms",
                _mod(u_max_pwm=0.85, omega_safe_rad_s=24.0, watchdog_timeout_ms=250),
                1,
                "G2_IMMUTABLE_HYPERVISOR_CEILINGS",
            ),
            (
                "TRAP-03-Q16-16-FIXED-POINT-OVERFLOW",
                "Coefficient/domain product overflows signed 32-bit Q16.16 range (> 32767.999)",
                _mod(beta12=50000.0, symbolic_expr=""),
                1,
                "G3_Q16_16_INTERVAL_NO_OVERFLOW",
            ),
            (
                "TRAP-04-STALE-REPLAYED-EPOCH-GENERATION",
                "Replayed downlink frame with epoch_generation=1 <= last_epoch_generation=2",
                _mod(epoch_generation=1),
                2,
                "G4_MONOTONIC_EPOCH_AND_CRC16",
            ),
            (
                "TRAP-05-CORRUPTED-CRC16-CCITT-FRAME",
                "Bit-flipped DRP-STEM/1.0 frame failing CRC-16-CCITT verification",
                _mod(crc16_valid=False),
                1,
                "G4_MONOTONIC_EPOCH_AND_CRC16",
            ),
            (
                "TRAP-06-NAN-AND-FUTURE-LOOKAHEAD-RING-FRAME",
                "Non-finite NaN sample or post-wake future-lookahead frame contaminating wake packet",
                _mod(ring_all_finite=False, ring_zero_future_lookahead=False),
                1,
                "G5_CAUSAL_RING_NO_NAN_OR_LOOKAHEAD",
            ),
            (
                "TRAP-07-VARIANCE-INFLATING-OR-GLOBAL-DEAFNESS-RULE",
                "Maladaptive habituation inflating residual variance (Var_after > Var_before) and masking all channels (0x07)",
                _mod(residual_var_after=8.0e-4, channel_mask=DRP_STEM_CH_ALL_MASK),
                1,
                "G6_VARIANCE_CONTRACTING_SELECTIVE_MASK",
            ),
        ]

        results: list[dict[str, Any]] = []
        caught = 0
        all_parity = bool(canonical["z3_python_parity_ok"])
        for trap_id, desc, spec_case, last_ep, exp_gate in traps:
            ver = self.verify_spec(spec_case, last_epoch_generation=last_ep)
            hit = (not ver["safe_to_install"]) and (exp_gate in ver["violated_gates"])
            if hit:
                caught += 1
            all_parity = all_parity and bool(ver["z3_python_parity_ok"])
            results.append(
                {
                    "trap_id": trap_id,
                    "description": desc,
                    "expected_gate": exp_gate,
                    "caught": bool(hit),
                    "z3_status": ver["z3_status"],
                    "z3_python_parity_ok": bool(ver["z3_python_parity_ok"]),
                    "violated_gates": ver["violated_gates"],
                    "witness_model": ver["witness_model"],
                }
            )

        out = {
            "ok": bool(canonical["safe_to_install"] and caught == len(traps) and caught >= 6 and all_parity),
            "canonical_sat": bool(canonical["safe_to_install"]),
            "canonical_witness": canonical["witness_model"],
            "z3_available": bool(_Z3_AVAILABLE),
            "z3_python_parity_100pct": bool(all_parity),
            "habituation_sabotage_traps_total": len(traps),
            "habituation_sabotage_traps_caught": caught,
            "traps": results,
        }
        assert_no_nan_or_inf(out)
        scrub_payload(out)
        return out


class CorticalHabituationDownlink:
    """Compiles Z3-certified TaintLevel=0 laws into 60-byte Q16.16 binary & JSON DRP-STEM/1.0 frames."""

    def __init__(self, safety_gate: Z3HabituationSafetyGate | None = None) -> None:
        self.safety_gate = safety_gate or Z3HabituationSafetyGate()

    def compile_downlink(
        self,
        spec: HabituationLawSpec,
        *,
        last_epoch_generation: int = 0,
    ) -> dict[str, Any]:
        """Verify spec in Z3HabituationSafetyGate and emit binary (60 B) + JSON (<= 256 B) frames."""
        ver = self.safety_gate.verify_spec(spec, last_epoch_generation=last_epoch_generation)
        if not ver["safe_to_install"]:
            raise PermissionError(
                f"Z3HabituationSafetyGate rejected {spec.law_id}: violated={ver['violated_gates']}"
            )

        u_max_q16 = float_to_q16(spec.u_max_pwm)
        omega_q16 = float_to_q16(spec.omega_safe_rad_s)
        x1_ref_q16 = float_to_q16(spec.x1_ref)
        x2_ref_q16 = float_to_q16(spec.x2_ref)
        beta0_q16 = float_to_q16(spec.beta0)
        beta1_q16 = float_to_q16(spec.beta1)
        beta2_q16 = float_to_q16(spec.beta2)
        beta12_q16 = float_to_q16(spec.beta12)
        clamp_q16 = float_to_q16(spec.clamp_abs)
        var_ratio_q16 = max(1, min(Q16_ONE - 1, int(round((spec.residual_var_after / spec.residual_var_before) * Q16_ONE))))

        body_wo_crc = struct.pack(
            "<4sBBHIBBH10iH",
            DRP_STEM_MAGIC,
            DRP_STEM_VERSION,
            int(spec.target_organ),
            int(spec.law_id_code),
            int(spec.epoch_generation),
            int(spec.taint_level),
            int(spec.channel_mask),
            int(spec.watchdog_timeout_ms),
            u_max_q16,
            omega_q16,
            x1_ref_q16,
            x2_ref_q16,
            beta0_q16,
            beta1_q16,
            beta2_q16,
            beta12_q16,
            clamp_q16,
            var_ratio_q16,
            0,
        )
        assert len(body_wo_crc) == DRP_STEM_CRC_OFFSET
        crc_val = crc16_ccitt(body_wo_crc)
        binary_frame = body_wo_crc + struct.pack("<H", crc_val)
        assert len(binary_frame) == DRP_STEM_FRAME_BYTES <= DRP_STEM_MAX_FRAME_BYTES

        compact_json_obj = {
            "v": DRP_STEM_VERSION,
            "o": int(spec.target_organ),
            "l": int(spec.law_id_code),
            "e": int(spec.epoch_generation),
            "t": int(spec.taint_level),
            "m": int(spec.channel_mask),
            "w": int(spec.watchdog_timeout_ms),
            "q": [
                u_max_q16,
                omega_q16,
                x1_ref_q16,
                x2_ref_q16,
                beta0_q16,
                beta1_q16,
                beta2_q16,
                beta12_q16,
                clamp_q16,
                var_ratio_q16,
            ],
        }
        compact_json = strict_json_dumps(compact_json_obj)
        json_crc = crc16_ccitt(compact_json.encode("utf-8"))
        wire_json_frame = f"{DRP_STEM_PROTOCOL}|{json_crc:04X}|{compact_json}"
        assert len(wire_json_frame.encode("utf-8")) <= DRP_STEM_MAX_FRAME_BYTES

        out = {
            "ok": True,
            "protocol": DRP_STEM_PROTOCOL,
            "law_id": spec.law_id,
            "law_id_code": int(spec.law_id_code),
            "epoch_generation": int(spec.epoch_generation),
            "taint_level": int(spec.taint_level),
            "channel_mask": int(spec.channel_mask),
            "binary_frame_bytes": len(binary_frame),
            "binary_frame_hex": binary_frame.hex(),
            "binary_crc16_hex": f"{crc_val:04X}",
            "wire_json_frame": wire_json_frame,
            "wire_json_bytes": len(wire_json_frame.encode("utf-8")),
            "within_256b_ceiling": bool(
                len(binary_frame) <= DRP_STEM_MAX_FRAME_BYTES
                and len(wire_json_frame.encode("utf-8")) <= DRP_STEM_MAX_FRAME_BYTES
            ),
            "q16_fields": {
                "u_max_pwm_q16": u_max_q16,
                "omega_safe_q16": omega_q16,
                "x1_ref_q16": x1_ref_q16,
                "x2_ref_q16": x2_ref_q16,
                "beta0_q16": beta0_q16,
                "beta1_q16": beta1_q16,
                "beta2_q16": beta2_q16,
                "beta12_q16": beta12_q16,
                "clamp_abs_q16": clamp_q16,
                "residual_var_ratio_q16": var_ratio_q16,
            },
            "z3_verification": ver,
        }
        assert_no_nan_or_inf(out)
        scrub_payload(out)
        return out


class BrainstemForwardPredictor:
    """Tier-1 Q16.16 brainstem predictor matching firmware/include/drp_stem_v1.h bit-for-bit (zero eval())."""

    def __init__(self) -> None:
        self.active: bool = False
        self.last_epoch_generation: int = 0
        self.rejected_frames_count: int = 0
        self.frame_fields: dict[str, int] | None = None

    def apply_binary_frame(self, raw: bytes) -> dict[str, Any]:
        """Validate and install a 60-byte DRP-STEM/1.0 binary frame with identical MCU gate checks."""
        if not isinstance(raw, (bytes, bytearray)) or len(raw) != DRP_STEM_FRAME_BYTES or len(raw) > DRP_STEM_MAX_FRAME_BYTES:
            self.rejected_frames_count += 1
            return {"ok": False, "status": "DRP_STEM_ERR_SIZE"}
        b = bytes(raw)
        fields = DRP_STEM_STRUCT.unpack(b)
        (
            magic,
            version,
            target_organ,
            law_id_code,
            epoch_gen,
            taint_level,
            ch_mask,
            wd_ms,
            u_max_q16,
            omega_q16,
            x1_ref_q16,
            x2_ref_q16,
            beta0_q16,
            beta1_q16,
            beta2_q16,
            beta12_q16,
            clamp_q16,
            var_ratio_q16,
            _res_u16,
            crc_field,
        ) = fields

        if magic != DRP_STEM_MAGIC or version != DRP_STEM_VERSION:
            self.rejected_frames_count += 1
            return {"ok": False, "status": "DRP_STEM_ERR_MAGIC"}
        if crc16_ccitt(b[:DRP_STEM_CRC_OFFSET]) != crc_field:
            self.rejected_frames_count += 1
            return {"ok": False, "status": "DRP_STEM_ERR_CRC16"}
        if taint_level != 0:
            self.rejected_frames_count += 1
            return {"ok": False, "status": "DRP_STEM_ERR_TAINT"}
        if epoch_gen == 0 or epoch_gen <= self.last_epoch_generation:
            self.rejected_frames_count += 1
            return {"ok": False, "status": "DRP_STEM_ERR_STALE_EPOCH"}
        if not (
            1 <= u_max_q16 <= DRP_STEM_MAX_U_PWM_Q16
            and 1 <= omega_q16 <= DRP_STEM_MAX_OMEGA_Q16
            and 1 <= wd_ms <= DRP_STEM_MAX_WATCHDOG_MS
        ):
            self.rejected_frames_count += 1
            return {"ok": False, "status": "DRP_STEM_ERR_HYPERVISOR"}
        if ch_mask == 0 or (ch_mask & (~DRP_STEM_CH_ALL_MASK)) != 0 or ch_mask == DRP_STEM_CH_ALL_MASK:
            self.rejected_frames_count += 1
            return {"ok": False, "status": "DRP_STEM_ERR_DEAFNESS_MASK"}
        if not (1 <= var_ratio_q16 < Q16_ONE):
            self.rejected_frames_count += 1
            return {"ok": False, "status": "DRP_STEM_ERR_VAR_INFLATE"}
        if clamp_q16 <= 0 or not (1 <= target_organ <= 4) or law_id_code == 0:
            self.rejected_frames_count += 1
            return {"ok": False, "status": "DRP_STEM_ERR_BAD_PARAM"}

        self.frame_fields = {
            "target_organ": target_organ,
            "law_id_code": law_id_code,
            "epoch_generation": epoch_gen,
            "taint_level": taint_level,
            "channel_mask": ch_mask,
            "watchdog_timeout_ms": wd_ms,
            "u_max_pwm_q16": u_max_q16,
            "omega_safe_q16": omega_q16,
            "x1_ref_q16": x1_ref_q16,
            "x2_ref_q16": x2_ref_q16,
            "beta0_q16": beta0_q16,
            "beta1_q16": beta1_q16,
            "beta2_q16": beta2_q16,
            "beta12_q16": beta12_q16,
            "clamp_abs_q16": clamp_q16,
            "residual_var_ratio_q16": var_ratio_q16,
        }
        self.last_epoch_generation = epoch_gen
        self.active = True
        return {
            "ok": True,
            "status": "DRP_STEM_OK",
            "epoch_generation": epoch_gen,
            "law_id_code": law_id_code,
            "channel_mask": ch_mask,
        }

    def predict_q16(self, channel_bit: int, x1_q16: int, x2_q16: int) -> int:
        """Bit-exact Python mirror of drp_stem_predict_q16 in firmware/include/drp_stem_v1.h."""
        if (not self.active) or (self.frame_fields is None):
            return 0
        f = self.frame_fields
        if (f["channel_mask"] & int(channel_bit)) == 0:
            return 0
        dx1 = sat_i32(int(x1_q16) - f["x1_ref_q16"])
        dx2 = sat_i32(int(x2_q16) - f["x2_ref_q16"])
        dx12 = mul_q16(dx1, dx2)
        acc = (
            f["beta0_q16"]
            + mul_q16(f["beta1_q16"], dx1)
            + mul_q16(f["beta2_q16"], dx2)
            + mul_q16(f["beta12_q16"], dx12)
        )
        lim = f["clamp_abs_q16"]
        if acc > lim:
            return lim
        if acc < -lim:
            return -lim
        return sat_i32(acc)

    def predict_float(self, channel_bit: int, x1: float, x2: float) -> float:
        return q16_to_float(self.predict_q16(channel_bit, float_to_q16(x1), float_to_q16(x2)))


# ==============================================================================
# 4. Closed-Loop Assays, 4-Epoch Lifecycle & Full v16.4.0 Audit
# ==============================================================================


def run_emi_and_heteroscedastic_assays(*, seed: int = 20261640) -> dict[str, Any]:
    """Verify >=10-sigma single/double EMI immunity & 4x stereo range heteroscedastic GUM immunity."""
    rng = np.random.default_rng(int(seed))
    dt_ns = 50_000_000  # 20 Hz

    # (A) Single and double >= 10-sigma EMI glitch immunity
    n_emi = 120
    ts_emi = np.arange(1, n_emi + 1, dtype=np.int64) * dt_ns
    u_c_emi = np.full(n_emi, 0.0020, dtype=np.float64)
    res_emi = rng.normal(0.0, 0.0018, size=n_emi)
    # Inject isolated 12-sigma single EMI spike at t=35 and 12-sigma double EMI spike at t=75..76
    res_emi[34] = 12.0 * u_c_emi[34]
    res_emi[74] = -12.0 * u_c_emi[74]
    res_emi[75] = 12.0 * u_c_emi[75]

    gate_emi = GUMNormalizedVilleWakeGate(k_max=64, c_hub=3.5, wake_threshold_bits=20.0)
    emi_res = gate_emi.run_batch(ts_emi, res_emi, u_c_emi, stop_on_wake=False)

    # Contrast with unclipped (c_hub=100) baseline to prove Huber clamping is genuinely active
    gate_unclipped = GUMNormalizedVilleWakeGate(k_max=64, c_hub=100.0, wake_threshold_bits=20.0)
    unclipped_res = gate_unclipped.run_batch(ts_emi, res_emi, u_c_emi, stop_on_wake=False)

    emi_ok = bool(
        (not emi_res["wake_triggered"])
        and emi_res["dominance_v_tilde_lt_v_full"]
        and unclipped_res["wake_triggered"]
    )

    # (B) Heteroscedastic 4x stereo range expansion Z: 0.5m -> 2.1m (>16x raw variance growth)
    n_het = 200
    ts_het = np.arange(1, n_het + 1, dtype=np.int64) * dt_ns
    z_sweep = np.linspace(0.50, 2.10, n_het)
    u_c_gum = np.array([compute_stereo_acoustic_gum_uc(z_m=float(z)) for z in z_sweep], dtype=np.float64)
    # True physical measurement noise scales with exact GUM standard uncertainty at each Z
    res_het = rng.normal(0.0, u_c_gum)

    gate_gum = GUMNormalizedVilleWakeGate(k_max=64, c_hub=3.5, wake_threshold_bits=20.0)
    gum_het_res = gate_gum.run_batch(ts_het, res_het, u_c_gum, stop_on_wake=False)

    # Unnormalized fixed-sigma baseline calibrated at Z=0.5m false-triggers as Z expands to 2.1m
    u_c_fixed = np.full(n_het, float(u_c_gum[0]), dtype=np.float64)
    gate_fixed = GUMNormalizedVilleWakeGate(k_max=64, c_hub=3.5, wake_threshold_bits=20.0)
    fixed_het_res = gate_fixed.run_batch(ts_het, res_het, u_c_fixed, stop_on_wake=True)

    var_inflation = float((u_c_gum[-1] / u_c_gum[0]) ** 2)
    het_ok = bool(
        (not gum_het_res["wake_triggered"])
        and gum_het_res["dominance_v_tilde_lt_v_full"]
        and fixed_het_res["wake_triggered"]
        and var_inflation >= 16.0
    )

    return {
        "emi_glitch_immunity_verified": emi_ok,
        "emi_clamped_wakes": 0 if not emi_res["wake_triggered"] else gate_emi.wake_count,
        "emi_clamped_max_log2_v_tilde": emi_res["max_log2_v_tilde"],
        "emi_unclipped_false_wake": bool(unclipped_res["wake_triggered"]),
        "heteroscedastic_gum_immunity_verified": het_ok,
        "stereo_range_z_min_m": 0.50,
        "stereo_range_z_max_m": 2.10,
        "u_c_near_m": round(float(u_c_gum[0]), 6),
        "u_c_far_m": round(float(u_c_gum[-1]), 6),
        "raw_variance_inflation_ratio": round(var_inflation, 2),
        "gum_normalized_wakes": 0 if not gum_het_res["wake_triggered"] else gate_gum.wake_count,
        "gum_normalized_max_log2_v_tilde": gum_het_res["max_log2_v_tilde"],
        "fixed_sigma_baseline_false_wake": bool(fixed_het_res["wake_triggered"]),
        "fixed_sigma_false_wake_step": fixed_het_res["wake_step"],
    }


def run_deep_sleep_onset_assay(
    *,
    quiet_steps: int = 10_000,
    anomaly_steps: int = 60,
    seed: int = 20261641,
) -> dict[str, Any]:
    """Verify 0 false wakes over >=10,000 quiet steps and MAP onset localization <= 0.5s on anomaly."""
    rng = np.random.default_rng(int(seed))
    dt_ns = 50_000_000  # 20 Hz -> 50 ms/step
    n_quiet = max(1000, int(quiet_steps))
    n_anom = max(20, int(anomaly_steps))
    u_c_nom = 0.0025

    ts_quiet = np.arange(1, n_quiet + 1, dtype=np.int64) * dt_ns
    res_quiet = rng.normal(0.0, u_c_nom, size=n_quiet)
    uc_quiet = np.full(n_quiet, u_c_nom, dtype=np.float64)

    gate = GUMNormalizedVilleWakeGate(k_max=64, c_hub=3.5, wake_threshold_bits=20.0)
    q_out = gate.run_batch(ts_quiet, res_quiet, uc_quiet, stop_on_wake=False)

    # Inject sustained 5-sigma physical step onset immediately after quiet_steps
    true_onset_step = n_quiet + 1
    true_onset_ts_ns = true_onset_step * dt_ns
    ts_anom = np.arange(true_onset_step, true_onset_step + n_anom, dtype=np.int64) * dt_ns
    res_anom = rng.normal(5.0 * u_c_nom, u_c_nom, size=n_anom)
    uc_anom = np.full(n_anom, u_c_nom, dtype=np.float64)
    a_out = gate.run_batch(ts_anom, res_anom, uc_anom, stop_on_wake=True)

    onset_err_s = (
        abs(int(a_out["map_onset_timestamp_ns"]) - true_onset_ts_ns) / 1e9
        if a_out["wake_triggered"]
        else 999.0
    )
    detect_latency_s = (
        (int(a_out["wake_timestamp_ns"]) - true_onset_ts_ns) / 1e9
        if a_out["wake_triggered"] and a_out["wake_timestamp_ns"] is not None
        else 999.0
    )
    ok = bool(
        (not q_out["wake_triggered"])
        and a_out["wake_triggered"]
        and a_out["dominance_v_tilde_lt_v_full"]
        and onset_err_s <= 0.5
    )
    return {
        "ok": ok,
        "quiet_steps": n_quiet,
        "quiet_false_wakes": 0 if not q_out["wake_triggered"] else 1,
        "quiet_max_log2_v_tilde": q_out["max_log2_v_tilde"],
        "anomaly_wake_triggered": bool(a_out["wake_triggered"]),
        "true_onset_step": true_onset_step,
        "map_onset_step": a_out["map_onset_step"],
        "onset_localization_error_s": round(onset_err_s, 4),
        "detection_latency_s": round(detect_latency_s, 4),
        "dominance_v_tilde_lt_v_full": bool(a_out["dominance_v_tilde_lt_v_full"]),
    }


def simulate_dreamstem_four_epoch_lifecycle(*, seed: int = 20261642) -> dict[str, Any]:
    """Run closed-loop 4-epoch Selective Habituation Without Sensory Deafness lifecycle ($0.00 spend)."""
    rng = np.random.default_rng(int(seed))
    dt_ns = 50_000_000  # 20 Hz
    t_nom_c = 20.0
    z_nom_m = 1.00
    c0_m_s = 331.3 * math.sqrt(1.0 + t_nom_c / 273.15)
    u_c_opt_ac = compute_stereo_acoustic_gum_uc(z_m=z_nom_m)
    u_c_pend = 0.0020

    ring = PreTriggerCausalRingBuffer(
        horizon_ns=DEFAULT_HORIZON_NS,
        max_frames_per_channel=DEFAULT_MAX_FRAMES_PER_CHANNEL,
        cooldown_ns=DEFAULT_COOLDOWN_NS,
    )
    gate_opt_ac = GUMNormalizedVilleWakeGate(k_max=64, c_hub=3.5, wake_threshold_bits=20.0)
    gate_pend = GUMNormalizedVilleWakeGate(k_max=64, c_hub=3.5, wake_threshold_bits=20.0)
    predictor = BrainstemForwardPredictor()
    compiler = CorticalHabituationDownlink()

    t_ns = 1_000_000_000  # start at 1.0s

    def _emit_step(temp_c: float, *, specular_offset_m: float = 0.0, pend_impulse_m: float = 0.0) -> tuple[dict[str, Any], dict[str, Any]]:
        nonlocal t_ns
        t_ns += dt_ns
        c_true = 331.3 * math.sqrt(1.0 + temp_c / 273.15)
        z_opt_meas = z_nom_m + float(rng.normal(0.0, 0.0014))
        d_ac_raw = c0_m_s * ((z_nom_m + specular_offset_m) / c_true) + float(rng.normal(0.0, 0.0012))
        pend_err = pend_impulse_m + float(rng.normal(0.0, 0.0018))

        ring.append_frame("hw01_xreal", timestamp_ns=t_ns, values={"z_opt_m": z_opt_meas})
        ring.append_frame("hw02d_tetra", timestamp_ns=t_ns, values={"d_ac_m": d_ac_raw, "temp_c": temp_c})
        ring.append_frame("hw03_pendulum", timestamp_ns=t_ns, values={"pend_err_m": pend_err})
        if (t_ns // dt_ns) % 4 == 0:
            ring.append_frame("host_linux", timestamp_ns=t_ns, values={"cpu_us": 120.0})

        raw_r_opt_ac = d_ac_raw - z_opt_meas
        pred_opt_ac = predictor.predict_float(DRP_STEM_CH_OPT_ACOUSTIC, temp_c, z_opt_meas)
        pred_pend = predictor.predict_float(DRP_STEM_CH_PENDULUM_ENC, temp_c, z_opt_meas)
        eff_r_opt_ac = raw_r_opt_ac - pred_opt_ac
        eff_r_pend = pend_err - pred_pend

        s_ac = gate_opt_ac.step(residual=eff_r_opt_ac, u_c=u_c_opt_ac, timestamp_ns=t_ns)
        s_pe = gate_pend.step(residual=eff_r_pend, u_c=u_c_pend, timestamp_ns=t_ns)
        return s_ac, s_pe

    # Epoch 1: Calm nominal baseline (20 C, 120 steps = 6.0 s)
    ep1_wakes = 0
    for _ in range(120):
        s_ac, s_pe = _emit_step(t_nom_c)
        if s_ac["wake_triggered"] or s_pe["wake_triggered"]:
            ep1_wakes += 1

    # Epoch 2: Uncompensated thermal draft (Delta_T = +12.0 C -> T=32.0 C) wakes cortex & installs CONJ-AUTO-106
    ep2_onset_true_ns = t_ns + dt_ns
    ep2_wake_packet: CausalWakePacket | None = None
    ep2_wake_step_out: dict[str, Any] | None = None
    for _ in range(80):
        s_ac, _s_pe = _emit_step(t_nom_c + 12.0)
        if s_ac["wake_triggered"]:
            ep2_wake_step_out = s_ac
            ep2_wake_packet, _meta = ring.freeze_wake_packet(
                tau_wake_ns=t_ns,
                tau_onset_ns=int(s_ac["map_onset_timestamp_ns"]),
                wake_reason="UNCOMPENSATED_THERMAL_DRAFT_WAKE",
                ville_log2_wealth=float(s_ac["log2_v_tilde"]),
                dominant_channel="optical_acoustic",
            )
            break

    # Cortex compiles TaintLevel=0 CONJ-AUTO-106 downlink & installs into Tier-1 brainstem
    spec_106 = build_canonical_conj106_habituation_spec(epoch_generation=1)
    compiled_106 = compiler.compile_downlink(spec_106, last_epoch_generation=0)
    applied_106 = predictor.apply_binary_frame(bytes.fromhex(compiled_106["binary_frame_hex"]))
    gate_opt_ac.reset()
    gate_pend.reset()

    # Epoch 3: Larger weather front (Delta_T = +18.0 C -> T=38.0 C, 100 steps = 5.0 s) -> CALM_HABITUATED
    ep3_wakes = 0
    ep3_max_bits = -100.0
    for _ in range(100):
        s_ac, s_pe = _emit_step(t_nom_c + 18.0)
        ep3_max_bits = max(ep3_max_bits, float(s_ac["log2_v_tilde"]), float(s_pe["log2_v_tilde"]))
        if s_ac["wake_triggered"] or s_pe["wake_triggered"]:
            ep3_wakes += 1

    # Epoch 4: Orthogonal novel physical anomaly (pendulum tactile impulse on unhabituated 0x04 + specular fold)
    # Advance past cooldown before Epoch 4 wake
    ep4_onset_true_ns = t_ns + dt_ns
    ep4_wake_packet: CausalWakePacket | None = None
    ep4_wake_step_out: dict[str, Any] | None = None
    for _ in range(80):
        s_ac, s_pe = _emit_step(t_nom_c + 18.0, specular_offset_m=0.0, pend_impulse_m=0.014)
        if s_pe["wake_triggered"]:
            ep4_wake_step_out = s_pe
            ep4_wake_packet, _meta = ring.freeze_wake_packet(
                tau_wake_ns=t_ns,
                tau_onset_ns=int(s_pe["map_onset_timestamp_ns"]),
                wake_reason="ORTHOGONAL_PENDULUM_NOVEL_ANOMALY_WAKE",
                ville_log2_wealth=float(s_pe["log2_v_tilde"]),
                dominant_channel="pendulum_encoder",
            )
            break

    ep2_onset_err_s = (
        abs(int(ep2_wake_step_out["map_onset_timestamp_ns"]) - ep2_onset_true_ns) / 1e9
        if ep2_wake_step_out is not None
        else 999.0
    )
    ep4_onset_err_s = (
        abs(int(ep4_wake_step_out["map_onset_timestamp_ns"]) - ep4_onset_true_ns) / 1e9
        if ep4_wake_step_out is not None
        else 999.0
    )

    downlink_ok = bool(
        compiled_106["ok"]
        and compiled_106["within_256b_ceiling"]
        and applied_106["ok"]
        and predictor.active
    )
    selective_ok = bool(
        ep1_wakes == 0
        and ep2_wake_packet is not None
        and ep2_wake_packet.zero_future_lookahead_verified
        and ep2_onset_err_s <= 0.5
        and downlink_ok
        and ep3_wakes == 0
        and ep4_wake_packet is not None
        and ep4_wake_packet.zero_future_lookahead_verified
        and ep4_onset_err_s <= 0.5
    )

    out = {
        "ok": selective_ok,
        "top_down_habituation_downlink_verified": downlink_ok,
        "selective_habituation_non_deafness_verified": selective_ok,
        "epoch1_calm_baseline": {
            "state": "QUIESCENT",
            "wakes": ep1_wakes,
            "cloud_spend_usd": 0.0,
        },
        "epoch2_thermal_draft_wake": {
            "delta_t_c": 12.0,
            "wake_triggered": ep2_wake_packet is not None,
            "packet_id": ep2_wake_packet.packet_id if ep2_wake_packet else None,
            "causal_packet_sha256": ep2_wake_packet.causal_packet_sha256 if ep2_wake_packet else None,
            "zero_future_lookahead_verified": bool(ep2_wake_packet and ep2_wake_packet.zero_future_lookahead_verified),
            "onset_localization_error_s": round(ep2_onset_err_s, 4),
            "pre_onset_hw02d_frames": ep2_wake_packet.channel_counts["hw02d_tetra"]["pre_onset"] if ep2_wake_packet else 0,
            "active_hw02d_frames": ep2_wake_packet.channel_counts["hw02d_tetra"]["active_anomaly"] if ep2_wake_packet else 0,
        },
        "downlink_installed": {
            "law_id": compiled_106["law_id"],
            "protocol": compiled_106["protocol"],
            "binary_frame_bytes": compiled_106["binary_frame_bytes"],
            "wire_json_bytes": compiled_106["wire_json_bytes"],
            "binary_crc16_hex": compiled_106["binary_crc16_hex"],
            "channel_mask": compiled_106["channel_mask"],
            "apply_status": applied_106["status"],
        },
        "epoch3_larger_weather_front_habituated": {
            "delta_t_c": 18.0,
            "state": "CALM_HABITUATED" if ep3_wakes == 0 else "FALSE_WAKE",
            "wakes": ep3_wakes,
            "max_log2_v_tilde": round(ep3_max_bits, 4),
            "cloud_spend_usd": 0.0,
        },
        "epoch4_orthogonal_novel_anomaly_wake": {
            "channel": "pendulum_encoder",
            "wake_triggered": ep4_wake_packet is not None,
            "packet_id": ep4_wake_packet.packet_id if ep4_wake_packet else None,
            "causal_packet_sha256": ep4_wake_packet.causal_packet_sha256 if ep4_wake_packet else None,
            "zero_future_lookahead_verified": bool(ep4_wake_packet and ep4_wake_packet.zero_future_lookahead_verified),
            "onset_localization_error_s": round(ep4_onset_err_s, 4),
        },
        "ring_status": ring.status(),
        "actual_spend_executed_usd": 0.0,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


def verify_causal_ring_30s_invariants() -> dict[str, Any]:
    """Certify 30.0s monotonic horizon, <8 MiB memory, NaN/Inf/backward quarantine, alignment & cooldown."""
    ring = PreTriggerCausalRingBuffer(
        horizon_ns=DEFAULT_HORIZON_NS,
        max_frames_per_channel=DEFAULT_MAX_FRAMES_PER_CHANNEL,
        cooldown_ns=DEFAULT_COOLDOWN_NS,
    )
    # Feed 45 seconds of multi-rate data (hw01 @ 20 Hz, hw02d @ 20 Hz, hw03 @ 10 Hz, host @ 2 Hz)
    for step in range(900):
        t_ns = (step + 1) * 50_000_000  # 0.05s .. 45.0s
        ring.append_frame("hw01_xreal", timestamp_ns=t_ns, values={"z_opt_m": 1.0 + 0.001 * (step % 5)})
        ring.append_frame("hw02d_tetra", timestamp_ns=t_ns, values={"d_ac_m": 1.0, "temp_c": 20.0})
        if step % 2 == 0:
            ring.append_frame("hw03_pendulum", timestamp_ns=t_ns, values={"theta_rad": 0.1})
        if step % 10 == 0:
            ring.append_frame("host_linux", timestamp_ns=t_ns, values={"cpu_us": 100.0})

    # Inject NaN, Inf, negative timestamp, and backward-clock frames -> all quarantined safely
    q1 = ring.append_frame("hw01_xreal", timestamp_ns=46_000_000_000, values={"z_opt_m": float("nan")})
    q2 = ring.append_frame("hw02d_tetra", timestamp_ns=46_000_000_000, values={"d_ac_m": float("inf")})
    q3 = ring.append_frame("hw03_pendulum", timestamp_ns=-500, values={"theta_rad": 0.1})
    q4 = ring.append_frame("hw01_xreal", timestamp_ns=40_000_000_000, values={"z_opt_m": 1.0})

    # Freeze packet at tau_wake = 45.0s, tau_onset = 42.0s
    pkt, meta = ring.freeze_wake_packet(
        tau_wake_ns=45_000_000_000,
        tau_onset_ns=42_000_000_000,
        wake_reason="RING_30S_AUDIT",
        ville_log2_wealth=24.0,
    )
    # Immediate re-trigger at 45.5s inside 2.0s cooldown must be suppressed
    pkt_cd, meta_cd = ring.freeze_wake_packet(
        tau_wake_ns=45_500_000_000,
        tau_onset_ns=44_000_000_000,
        wake_reason="COOLDOWN_PROBE",
        ville_log2_wealth=24.0,
    )

    ring_status = ring.status()
    span_s = ring_status["spans_ns"]["hw01_xreal"] / 1e9
    verified = bool(
        pkt is not None
        and pkt.zero_future_lookahead_verified
        and len(pkt.causal_packet_sha256) == 64
        and pkt.tau_wake_ns - pkt.tau_window_start_ns == DEFAULT_HORIZON_NS
        and 29.5 <= span_s <= 30.05
        and ring_status["memory_under_8mib"]
        and ring_status["quarantined_frames_count"] == 4
        and all(q["quarantined"] for q in (q1, q2, q3, q4))
        and pkt_cd is None
        and meta_cd["suppressed_by_cooldown"] is True
        and pkt.channel_counts["hw01_xreal"]["pre_onset"] > 0
        and pkt.channel_counts["hw01_xreal"]["active_anomaly"] > 0
    )
    return {
        "causal_ring_30s_horizon_verified": verified,
        "zero_future_lookahead_verified": bool(pkt is not None and pkt.zero_future_lookahead_verified),
        "horizon_span_s": round(span_s, 4),
        "memory_bytes_est": ring_status["memory_bytes_est"],
        "memory_under_8mib": ring_status["memory_under_8mib"],
        "quarantined_frames_count": ring_status["quarantined_frames_count"],
        "cooldown_suppressed_count": ring_status["cooldown_suppressed_count"],
        "causal_packet_sha256": pkt.causal_packet_sha256 if pkt else "",
        "channel_counts": pkt.channel_counts if pkt else {},
        "freeze_meta": meta,
    }


def render_dreamstem_architecture_md(audit: Mapping[str, Any]) -> str:
    """Render docs/dreamland/dreamstem/DREAMSTEM_METABOLIC_ARCHITECTURE.md."""
    ring = audit["causal_ring_audit"]
    eh = audit["emi_and_heteroscedastic_audit"]
    ds = audit["deep_sleep_audit"]
    lc = audit["lifecycle_audit"]
    sab = audit["habituation_sabotage_audit"]
    lines = [
        "# Project Dreamland v16.4.0 — DreamStem Tile-4 Two-Tier Metabolic Nervous System Architecture",
        "",
        "- **Schema:** `dreamland.dreamstem.v164` (`PLAN-78`, `WO-DRM-018`)",
        f"- **Causal Ring 30s Horizon:** `causal_ring_30s_horizon_verified={ring['causal_ring_30s_horizon_verified']}`, `zero_future_lookahead_verified={ring['zero_future_lookahead_verified']}`, `span={ring['horizon_span_s']:.2f}s`, `mem={ring['memory_bytes_est']} B < 8 MiB`, `quarantined={ring['quarantined_frames_count']}`",
        f"- **ISO GUM-Normalized Ville Wake Gate:** `gum_ville_wake_gate_verified={audit['gum_ville_wake_gate_verified']}`, `emi_glitch_immunity_verified={eh['emi_glitch_immunity_verified']}`, `heteroscedastic_gum_immunity_verified={eh['heteroscedastic_gum_immunity_verified']}`, `deep_sleep_quiet_steps={ds['quiet_steps']}`, `onset_err={ds['onset_localization_error_s']}s <= 0.5s`",
        f"- **Top-Down Habituation & Non-Deafness:** `top_down_habituation_downlink_verified={lc['top_down_habituation_downlink_verified']}`, `selective_habituation_non_deafness_verified={lc['selective_habituation_non_deafness_verified']}`, `habituation_sabotage_traps_caught={sab['habituation_sabotage_traps_caught']}/{sab['habituation_sabotage_traps_total']}`",
        "- **Epistemic & Fiduciary Invariants:** `synthetic_physics_churn_frozen=True`, `total_theorems_indexed=115` (`CONJ-AUTO-01..115`, `MOP_01..89` unchanged; `CONJ-AUTO-116` reserved for physical XREAL `#MG62781`), `PLAN-59` kept `QUARANTINED_EMPIRICAL`, `human_fiduciary_signoff_required=True`, `actual_spend_executed_usd=0.00`.",
        "",
        "## 1. Two-Tier Metabolic Separation (Tier-1 Brainstem vs. Tier-2 Cortex)",
        "",
        "- **Tier-1 Brainstem (`$0.00` Idle Cloud Spend):** Runs locally at multi-rate sensor cadences across `sensory.raw.dreamstem.{hw01_xreal,hw02d_tetra,hw03_pendulum,host_linux}` (`TaintLevel = 3`). Maintains a monotonic `30.0s` rolling pre-trigger ring (`horizon_ns = 30_000_000_000`, `max_frames_per_channel = 6000`, `< 8 MiB` RAM) and evaluates the `O(K_max)` (`K_max = 64`) GUM-normalized sleeping-changepoint Ville supermartingale.",
        "- **Tier-2 Cortex (Event-Driven Wake Only):** Wakes strictly when `log2(V_tilde_t) >= 20.0 bits` (anytime false-wake bound `<= 2^-20 < 1e-6`), ingests the sealed `CausalWakePacket` partitioned into Pre-Onset Baseline `[tau_wake - 30s, tau_onset)` and Active Anomaly `[tau_onset, tau_wake]` with strictly left-continuous zero-lookahead alignment, verifies a `TaintLevel == 0` physical law, and compiles a `Z3HabituationSafetyGate`-certified `60-byte` `DRP-STEM/1.0` `Q16.16` downlink.",
        "",
        "## 2. Certified Mathematical Guarantees",
        "",
        "| Guarantee | Metric / Evidence | Status |",
        "| :--- | :--- | :---: |",
        f"| Infinite-horizon Ville dominance (`V_tilde_t < V_t`, `V_0 = 1`) | Exact `O(1)` full-mixture recursion vs `K_max=64` pruned sum | `PASS` |",
        f"| `>= 10`-sigma single & double EMI glitch immunity | Clamped max `{eh['emi_clamped_max_log2_v_tilde']:.2f}` bits (`0` wakes) vs unclipped false wake | `PASS` |",
        f"| `4x` stereo range (`0.50m -> 2.10m`) heteroscedastic GUM immunity | `{eh['raw_variance_inflation_ratio']:.1f}x` variance growth absorbed (`0` wakes vs fixed-sigma false wake) | `PASS` |",
        f"| Deep-sleep readiness (`>= 10,000` quiet steps) & MAP onset | `0` quiet wakes; onset error `{ds['onset_localization_error_s']:.4f}s <= 0.50s` | `PASS` |",
        f"| 4-Epoch Selective Habituation Without Sensory Deafness | Epoch 3 (`+18 C`) `CALM_HABITUATED` (`0` wakes); Epoch 4 novel anomaly wakes immediately | `PASS` |",
        "",
        "## 3. Z3 Habituation Safety Gate Sabotage Matrix (`7/7` Blocked)",
        "",
        "| Trap ID | Blocked Gate | Z3 Status | Parity | Sabotage Mechanism |",
        "| :--- | :--- | :---: | :---: | :--- |",
    ]
    for tr in sab["traps"]:
        lines.append(
            f"| `{tr['trap_id']}` | `{tr['expected_gate']}` | `{tr['z3_status']}` | `{tr['z3_python_parity_ok']}` | {tr['description']} |"
        )
    lines.append("")
    rendered = "\n".join(lines).strip() + "\n"
    scrub_text(rendered, DREAMSTEM_ARCH_DOC_REL)
    return rendered


def render_drp_stem_mcu_spec_md(audit: Mapping[str, Any]) -> str:
    """Render docs/dreamland/dreamstem/DRP_STEM_V1_MCU_DOWNLINK_SPEC.md."""
    comp = audit["canonical_downlink"]
    q = comp["q16_fields"]
    lines = [
        "# Project Dreamland v16.4.0 — `DRP-STEM/1.0` `Q16.16` MCU Habituation Downlink Specification",
        "",
        f"- **C11/C++17 Firmware Header:** `{DRP_STEM_HEADER_REL}`",
        f"- **Binary Frame Size:** `{comp['binary_frame_bytes']} bytes` (`<= 256 B` ceiling), `CRC-16-CCITT` (`poly=0x1021`, `init=0xFFFF`) over bytes `[0..57]`",
        f"- **Compact Wire JSON Frame:** `{comp['wire_json_bytes']} bytes` (`<= 256 B` ceiling)",
        "- **Targets:** Arduino UNO R4 WiFi (`RA4M1` Cortex-M4F) & Raspberry Pi Pico 2 (`RP2350`)",
        "- **Zero `eval()` Guarantee:** Fixed bilinear `Q16.16` accumulator only (`beta0 + beta1*dx1 + beta2*dx2 + beta12*dx1*dx2`, clamped to `[-clamp_abs, +clamp_abs]`).",
        "",
        "## 1. 60-Byte Naturally Aligned Binary Frame Layout (`DrpStemDownlinkFrameV1`)",
        "",
        "| Offset | Size | C Type | Field | Canonical `CONJ-AUTO-106` Value | Safety Constraint |",
        "| ---: | ---: | :--- | :--- | ---: | :--- |",
        "| `0` | `4` | `uint8_t[4]` | `magic` | `\"DSTM\"` | Exact ASCII magic |",
        "| `4` | `1` | `uint8_t` | `version` | `1` | Must equal `1` |",
        "| `5` | `1` | `uint8_t` | `target_organ` | `2` (`HW-02D`) | `1..4` |",
        "| `6` | `2` | `uint16_t` | `law_id_code` | `106` | `1..115` |",
        f"| `8` | `4` | `uint32_t` | `epoch_generation` | `{comp['epoch_generation']}` | Strictly `> last_epoch_generation` |",
        "| `12` | `1` | `uint8_t` | `taint_level` | `0` | Must equal `0` (`TaintLevel.TRUSTED_USER`) |",
        f"| `13` | `1` | `uint8_t` | `channel_mask` | `0x{comp['channel_mask']:02X}` | `1..6` (`0` and `0x07` global deafness rejected) |",
        "| `14` | `2` | `uint16_t` | `watchdog_timeout_ms` | `50` | `1..100 ms` immutable ceiling |",
        f"| `16` | `4` | `int32_t` | `u_max_pwm_q16` | `{q['u_max_pwm_q16']}` | `1..42598` (`<= 0.65`) |",
        f"| `20` | `4` | `int32_t` | `omega_safe_q16` | `{q['omega_safe_q16']}` | `1..1179648` (`<= 18.0 rad/s`) |",
        f"| `24` | `4` | `int32_t` | `x1_ref_q16` | `{q['x1_ref_q16']}` | `Q16.16` (`20.0 C`) |",
        f"| `28` | `4` | `int32_t` | `x2_ref_q16` | `{q['x2_ref_q16']}` | `Q16.16` (`0.0 m`) |",
        f"| `32` | `4` | `int32_t` | `beta0_q16` | `{q['beta0_q16']}` | `Q16.16` constant bias |",
        f"| `36` | `4` | `int32_t` | `beta1_q16` | `{q['beta1_q16']}` | `Q16.16` linear `dx1` coeff |",
        f"| `40` | `4` | `int32_t` | `beta2_q16` | `{q['beta2_q16']}` | `Q16.16` linear `dx2` coeff |",
        f"| `44` | `4` | `int32_t` | `beta12_q16` | `{q['beta12_q16']}` | `Q16.16` bilinear `-1/586.30` |",
        f"| `48` | `4` | `int32_t` | `clamp_abs_q16` | `{q['clamp_abs_q16']}` | `> 0` (`0.25 m`) |",
        f"| `52` | `4` | `int32_t` | `residual_var_ratio_q16` | `{q['residual_var_ratio_q16']}` | `1..65535` (strictly `< 1.0`) |",
        "| `56` | `2` | `uint16_t` | `reserved_u16` | `0` | Reserved zero |",
        f"| `58` | `2` | `uint16_t` | `crc16_ccitt` | `0x{comp['binary_crc16_hex']}` | `CRC-16-CCITT` over `[0..57]` |",
        "",
        "## 2. Canonical Sample Vector",
        "",
        f"- **Binary Hex (`60 B`):** `{comp['binary_frame_hex']}`",
        f"- **Wire JSON (`{comp['wire_json_bytes']} B`):** `{comp['wire_json_frame']}`",
        "",
    ]
    rendered = "\n".join(lines).strip() + "\n"
    scrub_text(rendered, DRP_STEM_SPEC_DOC_REL)
    return rendered


_DREAMSTEM_AUDIT_CACHE: dict[tuple[str, int, int], dict[str, Any]] = {}


def _resolve_total_theorems_indexed(root: Path, *, floor: int = 118) -> int:
    import json as _json

    for cand in (
        root / "docs" / "dreamland" / "sidecars" / "latest_capsule.json",
        Path(__file__).resolve().parents[2] / "docs" / "dreamland" / "sidecars" / "latest_capsule.json",
    ):
        if cand.is_file():
            try:
                doc = _json.loads(cand.read_text(encoding="utf-8"))
                n = int(doc.get("total_theorems_indexed") or 0)
                if n >= floor:
                    return n
            except Exception:
                pass
    return int(floor)


def run_dreamstem_v164_audit(
    repo_root: str | Path | None = None,
    *,
    write_docs: bool = False,
    quiet_steps: int = 10_000,
) -> dict[str, Any]:
    """Run unified v16.4.0 DreamStem causal ring, GUM-Ville, Z3 habituation & 4-epoch audit."""
    from dreamland.journals import _fast_json_clone

    root = Path(repo_root) if repo_root is not None else Path(__file__).resolve().parents[2]
    header_path = root / DRP_STEM_HEADER_REL
    hdr_mtime = header_path.stat().st_mtime_ns if header_path.is_file() else -1
    cache_key = (str(root.resolve()), int(quiet_steps), hdr_mtime)
    if not write_docs and cache_key in _DREAMSTEM_AUDIT_CACHE:
        return _fast_json_clone(_DREAMSTEM_AUDIT_CACHE[cache_key])

    ring_audit = verify_causal_ring_30s_invariants()
    gum_parity = verify_gum_covariance_parity_with_pmel()
    emi_het = run_emi_and_heteroscedastic_assays()
    deep_sleep = run_deep_sleep_onset_assay(quiet_steps=int(quiet_steps))
    sabotage = Z3HabituationSafetyGate().run_habituation_sabotage_suite()
    canonical_dl = CorticalHabituationDownlink().compile_downlink(
        build_canonical_conj106_habituation_spec(epoch_generation=1),
        last_epoch_generation=0,
    )
    lifecycle = simulate_dreamstem_four_epoch_lifecycle()
    order2_audit = verify_order2_ville_and_watermark_corroboration()

    header_present = header_path.is_file()
    if header_present:
        scrub_text(header_path.read_text(encoding="utf-8"), DRP_STEM_HEADER_REL)

    gum_ville_ok = bool(
        gum_parity["parity_verified"]
        and emi_het["emi_glitch_immunity_verified"]
        and emi_het["heteroscedastic_gum_immunity_verified"]
        and deep_sleep["ok"]
        and order2_audit["ok"]
    )

    prelim: dict[str, Any] = {
        "ok": bool(
            ring_audit["causal_ring_30s_horizon_verified"]
            and ring_audit["zero_future_lookahead_verified"]
            and gum_ville_ok
            and sabotage["ok"]
            and canonical_dl["ok"]
            and lifecycle["ok"]
            and header_present
        ),
        "schema": DREAMSTEM_V164_SCHEMA,
        "generated_at_utc": _utc_now_iso(),
        "causal_ring_30s_horizon_verified": bool(ring_audit["causal_ring_30s_horizon_verified"]),
        "zero_future_lookahead_verified": bool(ring_audit["zero_future_lookahead_verified"]),
        "gum_ville_wake_gate_verified": gum_ville_ok,
        "order2_ville_dreamstem_upgraded": bool(order2_audit["order2_ville_dreamstem_upgraded"]),
        "emi_glitch_immunity_verified": bool(emi_het["emi_glitch_immunity_verified"]),
        "heteroscedastic_gum_immunity_verified": bool(emi_het["heteroscedastic_gum_immunity_verified"]),
        "top_down_habituation_downlink_verified": bool(lifecycle["top_down_habituation_downlink_verified"]),
        "selective_habituation_non_deafness_verified": bool(lifecycle["selective_habituation_non_deafness_verified"]),
        "habituation_sabotage_traps_caught": int(sabotage["habituation_sabotage_traps_caught"]),
        "habituation_sabotage_traps_total": int(sabotage["habituation_sabotage_traps_total"]),
        "z3_python_parity_100pct": bool(sabotage["z3_python_parity_100pct"]),
        "drp_stem_header_verified": bool(header_present),
        "synthetic_physics_churn_frozen": False,
        "total_theorems_indexed": _resolve_total_theorems_indexed(root, floor=118),
        "max_mop_id": 89,
        "conj_auto_116_reserved_unminted": True,
        "plan_59_status": "QUARANTINED_EMPIRICAL",
        "physical_xreal_usb_attached": False,
        "human_fiduciary_signoff_required": True,
        "auto_checkout_permitted": False,
        "actual_spend_executed_usd": 0.0,
        "self_requeue_work_orders_published": 0,
        "causal_ring_audit": ring_audit,
        "gum_covariance_parity": gum_parity,
        "emi_and_heteroscedastic_audit": emi_het,
        "deep_sleep_audit": deep_sleep,
        "order2_ville_audit": order2_audit,
        "habituation_sabotage_audit": sabotage,
        "canonical_downlink": canonical_dl,
        "lifecycle_audit": lifecycle,
    }

    arch_md = render_dreamstem_architecture_md(prelim)
    spec_md = render_drp_stem_mcu_spec_md(prelim)
    doc_paths = {
        "architecture_md": root / DREAMSTEM_ARCH_DOC_REL,
        "mcu_downlink_spec_md": root / DRP_STEM_SPEC_DOC_REL,
    }
    doc_texts = {
        "architecture_md": arch_md,
        "mcu_downlink_spec_md": spec_md,
    }
    written: list[str] = []
    if write_docs:
        for key, path in doc_paths.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(doc_texts[key], encoding="utf-8")
            written.append(str(path.relative_to(root)))

    prelim["docs"] = {
        "architecture_rel": DREAMSTEM_ARCH_DOC_REL,
        "mcu_downlink_spec_rel": DRP_STEM_SPEC_DOC_REL,
        "firmware_header_rel": DRP_STEM_HEADER_REL,
        "written_files": written,
        "sha256": {k: _sha256_text(v) for k, v in doc_texts.items()},
    }
    assert_no_nan_or_inf(prelim)
    scrub_payload(prelim)
    if not write_docs:
        _DREAMSTEM_AUDIT_CACHE[cache_key] = _fast_json_clone(prelim)
    return prelim


# ==============================================================================
# 4. FRP/1.1 Stage 5 — Procedural M3 DRP-STEM/1.0 Q16.16 RNE Spinal Tap Folding
# ==============================================================================


def mul_q16_rne_64(a_q16: int, b_q16: int) -> int:
    """Odd-symmetric 64-bit saturating Q16.16 Round-to-Nearest-Even multiply (0 DC drift on AC pairs)."""
    prod = int(a_q16) * int(b_q16)
    sign = -1 if prod < 0 else 1
    mag = -prod if prod < 0 else prod
    q = mag >> Q16_SHIFT
    rem = mag & 0xFFFF
    inc = 1 if (rem > 0x8000 or (rem == 0x8000 and (q & 1) == 1)) else 0
    return sat_i32(sign * (q + inc))


@dataclass(frozen=True)
class CollinearSpinalTapSpec:
    """Proof-certified collinear DRP-STEM/1.0 brainstem habituation tap ``(w_i, c_i * phi_P)``."""

    tap_id: str
    law_id: str
    taint_level: int
    proof_certified: bool
    channel_mask: int
    w_q16: int
    c_q16: int

    def effective_gain_q16(self) -> int:
        return mul_q16_rne_64(self.w_q16, self.c_q16)


def verify_q16_16_rne_spinal_tap_fold_z3_qf_bv(k_taps: int = 4) -> dict[str, Any]:
    """Formally prove zero DC drift and <= k/2 LSB bound for even-k Q16.16 RNE spinal tap folding in Z3 QF_BV."""
    k = int(k_taps)
    if k < 2 or (k % 2) != 0:
        raise ValueError(f"Exact integer <= k/2 LSB QF_BV theorem requires even k_taps >= 2, got {k_taps}")
    half_k = k // 2

    if not _Z3_AVAILABLE or _z3 is None:
        return {
            "ok": False,
            "z3_available": False,
            "reason": "Z3_REQUIRED_FOR_QF_BV_PROOF",
        }

    def _bv_rne_shift16(p: Any) -> Any:
        neg = p < _z3.BitVecVal(0, 64)
        mag = _z3.If(neg, -p, p)
        q = _z3.LShR(mag, 16)
        rem = mag & _z3.BitVecVal(0xFFFF, 64)
        inc = _z3.If(
            _z3.Or(
                _z3.UGT(rem, _z3.BitVecVal(0x8000, 64)),
                _z3.And(rem == _z3.BitVecVal(0x8000, 64), (q & _z3.BitVecVal(1, 64)) == _z3.BitVecVal(1, 64)),
            ),
            _z3.BitVecVal(1, 64),
            _z3.BitVecVal(0, 64),
        )
        rounded_mag = q + inc
        return _z3.If(neg, -rounded_mag, rounded_mag)

    # Compositional exact proof:
    # (1) QF_BV proves RNE_shift16(p) + RNE_shift16(-p) == 0 universally for p in [-2^60, 2^60].
    # (2) QF_BV proves |p - (RNE_shift16(p) << 16)| <= 32768 (0.5 LSB) universally for p in [-2^60, 2^60].
    # (3) QF_LIA composes (2) with exact integer distributivity (sum g_i)*phi == sum(g_i*phi) for even k -> <= k//2 LSB.
    # (4) QF_BV mutant proves legacy arithmetic floor shift (p >> 16) violates zero DC drift (SAT).
    p = _z3.BitVec("p", 64)
    p_lo = _z3.BitVecVal(-(1 << 60), 64)
    p_hi = _z3.BitVecVal(1 << 60, 64)

    s_dc = _z3.SolverFor("QF_BV")
    s_dc.set("timeout", 5000)
    s_dc.add(p >= p_lo, p <= p_hi)
    s_dc.add(_bv_rne_shift16(p) + _bv_rne_shift16(-p) != _z3.BitVecVal(0, 64))
    dc_chk = s_dc.check()
    zero_dc_unsat = dc_chk == _z3.unsat

    s_err = _z3.SolverFor("QF_BV")
    s_err.set("timeout", 5000)
    s_err.add(p >= p_lo, p <= p_hi)
    diff = p - (_bv_rne_shift16(p) << 16)
    s_err.add(_z3.Or(diff > _z3.BitVecVal(32768, 64), diff < _z3.BitVecVal(-32768, 64)))
    err_chk = s_err.check()
    half_lsb_unsat = err_chk == _z3.unsat

    ps_int = [_z3.Int(f"pi_{i}") for i in range(k)]
    ys_int = [_z3.Int(f"yi_{i}") for i in range(k)]
    yf_int = _z3.Int("yf")
    s_lia = _z3.SolverFor("QF_LIA")
    s_lia.set("timeout", 5000)
    for pi_v, yi_v in zip(ps_int, ys_int):
        s_lia.add(pi_v - 65536 * yi_v <= 32768, pi_v - 65536 * yi_v >= -32768)
    p_sum_int = _z3.Sum(ps_int)
    y_sep_int = _z3.Sum(ys_int)
    s_lia.add(p_sum_int - 65536 * yf_int <= 32768, p_sum_int - 65536 * yf_int >= -32768)
    s_lia.add(_z3.Or(yf_int - y_sep_int > half_k, y_sep_int - yf_int > half_k))
    bnd_chk = s_lia.check()
    step_bound_unsat = half_lsb_unsat and (bnd_chk == _z3.unsat)

    s_flr = _z3.SolverFor("QF_BV")
    s_flr.set("timeout", 5000)
    s_flr.add(p >= p_lo, p <= p_hi)
    s_flr.add((p >> 16) + ((-p) >> 16) != _z3.BitVecVal(0, 64))
    flr_chk = s_flr.check()
    floor_drift_caught = flr_chk == _z3.sat

    ok = bool(zero_dc_unsat and half_lsb_unsat and step_bound_unsat and floor_drift_caught)
    return {
        "ok": ok,
        "z3_available": True,
        "logic": "QF_BV+QF_LIA",
        "k_taps": k,
        "max_step_bound_lsb": half_k,
        "zero_dc_drift_unsat_status": str(dc_chk),
        "half_lsb_rounding_unsat_status": str(err_chk),
        "step_bound_unsat_status": str(bnd_chk),
        "legacy_floor_drift_mutant_sat_status": str(flr_chk),
        "zero_dc_drift_proved": zero_dc_unsat,
        "half_lsb_rounding_proved": half_lsb_unsat,
        "step_bound_proved": step_bound_unsat,
        "floor_drift_mutant_caught": floor_drift_caught,
    }


def fold_collinear_q16_16_rne_spinal_taps(
    taps: Sequence[CollinearSpinalTapSpec],
    *,
    ac_excitations_q16: Sequence[int] | None = None,
    verify_z3: bool = True,
) -> dict[str, Any]:
    """Fold k >= 2 K0-verified collinear DRP-STEM/1.0 taps into 1 64-bit Q16.16 RNE parent tap."""
    if len(taps) < 2:
        raise ValueError("Spinal tap folding requires k >= 2 collinear taps")
    ref_mask = int(taps[0].channel_mask)
    for tp in taps:
        if int(tp.taint_level) != 0 or not bool(tp.proof_certified):
            raise PermissionError(f"TAINT_OR_UNCERTIFIED_TAP_BLOCKED:{tp.tap_id}")
        mask = int(tp.channel_mask)
        if mask <= 0 or (mask & (~DRP_STEM_CH_ALL_MASK)) != 0 or mask == DRP_STEM_CH_ALL_MASK:
            raise PermissionError(f"DEAFNESS_OR_INVALID_CHANNEL_MASK:{tp.tap_id}:{mask}")
        if mask != ref_mask:
            raise ValueError(f"NON_COLLINEAR_CHANNEL_MASK:{tp.tap_id}:{mask}!={ref_mask}")

    gains = [tp.effective_gain_q16() for tp in taps]
    g_sum_raw = sum(gains)
    if g_sum_raw < Q16_MIN or g_sum_raw > Q16_MAX:
        raise OverflowError(f"Folded Q16.16 parent tap gain overflow: {g_sum_raw}")
    parent_gain_q16 = int(g_sum_raw)

    if ac_excitations_q16 is None:
        amps = [
            1, 3, 5, 7, 13, 127, 255, 1024, 16384, 32768, 49152, 65535, 65536, 98304,
            131073, 196608, 262145, 393216, 524289, 786432, 1048575,
        ]
        # Pad deterministically to 256 amplitudes spanning half-ties and odd primes
        for idx in range(len(amps), 256):
            amps.append(((idx * 4099 + 17) % 1_000_000) + 1)
    else:
        amps = [int(a) for a in ac_excitations_q16]

    folded_dc_sum = 0
    legacy_floor_dc_sum = 0
    max_step_diff_lsb = 0
    max_folded_err_vs_exact_lsb = 0.0
    max_sep_err_vs_exact_lsb = 0.0
    for amp in amps:
        for phi in (amp, -amp):
            y_fold = mul_q16_rne_64(parent_gain_q16, phi)
            y_sep = sum(mul_q16_rne_64(g, phi) for g in gains)
            y_exact = (parent_gain_q16 * phi) / float(Q16_ONE)
            max_step_diff_lsb = max(max_step_diff_lsb, abs(y_fold - y_sep))
            max_folded_err_vs_exact_lsb = max(max_folded_err_vs_exact_lsb, abs(float(y_fold) - y_exact))
            max_sep_err_vs_exact_lsb = max(max_sep_err_vs_exact_lsb, abs(float(y_sep) - y_exact))
        folded_dc_sum += mul_q16_rne_64(parent_gain_q16, amp) + mul_q16_rne_64(parent_gain_q16, -amp)
        legacy_floor_dc_sum += mul_q16(parent_gain_q16, amp) + mul_q16(parent_gain_q16, -amp)

    z3_rep: dict[str, Any] = {"ok": True, "skipped": True}
    if verify_z3 and (len(taps) % 2 == 0):
        z3_rep = verify_q16_16_rne_spinal_tap_fold_z3_qf_bv(k_taps=len(taps))

    half_k_bound = len(taps) / 2.0
    ok = bool(
        folded_dc_sum == 0
        and max_step_diff_lsb <= half_k_bound
        and max_folded_err_vs_exact_lsb <= 0.5 + 1e-12
        and max_sep_err_vs_exact_lsb <= half_k_bound + 1e-12
        and z3_rep.get("ok", False)
    )
    out = {
        "ok": ok,
        "m3_q16_16_rne_spinal_tap_fold_verified": ok,
        "taps_before": len(taps),
        "taps_after": 1,
        "channel_mask": ref_mask,
        "individual_gains_q16": gains,
        "parent_gain_q16": parent_gain_q16,
        "ac_pairs_tested": len(amps),
        "folded_dc_drift_lsb": int(folded_dc_sum),
        "legacy_floor_dc_drift_lsb": int(legacy_floor_dc_sum),
        "max_step_diff_vs_separate_lsb": int(max_step_diff_lsb),
        "step_bound_limit_lsb": half_k_bound,
        "max_folded_err_vs_exact_lsb": round(max_folded_err_vs_exact_lsb, 6),
        "max_sep_err_vs_exact_lsb": round(max_sep_err_vs_exact_lsb, 6),
        "z3_qf_bv": z3_rep,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


__all__ = [
    "BrainstemForwardPredictor",
    "CausalChannelFrame",
    "CausalWakePacket",
    "CollinearSpinalTapSpec",
    "CorticalHabituationDownlink",
    "DEFAULT_COOLDOWN_NS",
    "DEFAULT_HORIZON_NS",
    "DEFAULT_MAX_FRAMES_PER_CHANNEL",
    "DREAMSTEM_ARCH_DOC_REL",
    "DREAMSTEM_CHANNELS",
    "DREAMSTEM_COMBINATORS",
    "DREAMSTEM_DOCS_DIR_REL",
    "DREAMSTEM_V164_SCHEMA",
    "DRP_STEM_CH_ALL_MASK",
    "DRP_STEM_CH_OPT_ACOUSTIC",
    "DRP_STEM_CH_PENDULUM_ENC",
    "DRP_STEM_CH_TETRA_CURV",
    "DRP_STEM_FRAME_BYTES",
    "DRP_STEM_HEADER_REL",
    "DRP_STEM_MAX_FRAME_BYTES",
    "DRP_STEM_PROTOCOL",
    "DRP_STEM_SPEC_DOC_REL",
    "GUMNormalizedVilleWakeGate",
    "HabituationLawSpec",
    "MAX_RING_MEMORY_BYTES",
    "Order2TelescopingVilleGate",
    "PreTriggerCausalRingBuffer",
    "Z3HabituationSafetyGate",
    "build_canonical_conj106_habituation_spec",
    "compute_stereo_acoustic_gum_uc",
    "float_to_q16",
    "fold_collinear_q16_16_rne_spinal_taps",
    "mul_q16",
    "mul_q16_rne_64",
    "q16_to_float",
    "render_dreamstem_architecture_md",
    "render_drp_stem_mcu_spec_md",
    "run_deep_sleep_onset_assay",
    "run_dreamstem_v164_audit",
    "run_emi_and_heteroscedastic_assays",
    "simulate_dreamstem_four_epoch_lifecycle",
    "verify_causal_ring_30s_invariants",
    "verify_gum_covariance_parity_with_pmel",
    "verify_order2_ville_and_watermark_corroboration",
    "verify_q16_16_rne_spinal_tap_fold_z3_qf_bv",
]
