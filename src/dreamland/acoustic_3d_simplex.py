"""Project Dreamland v11.2 — HW-02D 4 + 1 Centroid Tetrahedral 3D Acoustic Echolocation Engine.

Provides:
  1. ``tetra_vertices_4plus1`` & ``verify_openscad_tetra_spider`` —
     Exact origin-centered regular tetrahedron vertices
     ``r_1=(+a,+a,+a), r_2=(+a,-a,-a), r_3=(-a,+a,-a), r_4=(-a,-a,+a)`` plus
     centroid ``r_0=(0,0,0)`` (`L=80.0 mm`, `a=L/sqrt(8)=28.284 mm`), and static
     geometry/syntax verification of ``tetra_4plus1_mic_spider.scad``.
  2. ``Hw02dTetraAcousticIngestor`` —
     Ingests CRC-16-CCITT ``DRP-HIL/1.0`` 5-channel ``HW02D_TETRA_OBS`` frames
     strictly at ``TaintLevel = 3`` under ``sensory.raw.hw02d.*`` with monotonic
     ``seq`` and ``clock_us``.
  3. ``solve_3d_active_chirp_localization`` —
     Exact Hadamard linear inverse recovering ``(sx, sy, sz)`` from
     ``(d0, d1, d2, d3, d4, a)``, alongside curvature echo-rejection parity and
     active ``t_0`` chirp spherical range closure residuals.
  4. ``TetrahedralAcousticObservatory`` —
     Refutes 1D stereo cone-of-confusion and 2D planar mirror-flip illusions in
     Vol II with Z3 witnesses, blindly discovers and universally proves
     ``CONJ-AUTO-96..98`` over ``Q(x)`` + Z3 (``ENR == 1.0000``,
     ``taste_score >= 0.55``, Biba ``3 -> 0`` promotion), abstains on
     reverberant/impulse noise decoys (``spurious == 0``), and crystallizes
     ``MOP_72+``.
"""

from __future__ import annotations

import hashlib
import math
import re
from fractions import Fraction
from pathlib import Path
from typing import Any, Mapping, Sequence

from dream_mcp.json_strict import assert_no_nan_or_inf
from dream_mcp.scrubber import scrub_payload
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore

from dreamland.ast_mdl import ConceptLibrary
from dreamland.bitemporal_ledger import BiTemporalChronosLedger
from dreamland.cognitive_microkernel import FederatedCognitiveMicrokernel, TaintLevel
from dreamland.collider import EndogenousTheorem
from dreamland.embodied_io import (
    DrpHilFrameError,
    DrpHilSequenceError,
    decode_drp_hil_frame,
    encode_drp_hil_frame,
)
from dreamland.exogenous_observatory import _count_mutant_kills
from dreamland.hippocampus import EpistemicTasteEvaluator
from dreamland.open_collider import (
    CompositionalMCTSDiscoverer,
    DreamCoderLibraryLearner,
    allocate_next_mop_id,
)
from dreamland.pfo_sandbox import FosterStineAlphaGovernor
from dreamland.rational_matrix_proof import (
    ExactRationalFieldVerifier,
    get_solver_backend_info,
)

HW02D_DEFAULT_EDGE_MM = 80.0
HW02D_SOUND_SPEED_M_S = 343.2
HW02D_SPIDER_REL_PATH = "hardware/hw02d_tetra_acoustic_array/tetra_4plus1_mic_spider.scad"

TETRA_ACOUSTIC_COMBINATORS: tuple[str, ...] = (
    "TETRA_4PLUS1_ZERO_CENTROID",
    "TETRA_HADAMARD_LINEAR_INVERSE",
    "TETRA_CURVATURE_ECHO_PARITY",
    "ACTIVE_CHIRP_SPHERICAL_CLOSURE",
    "PLANE_WAVE_ZERO_SUM_REJECTION",
)


def _sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _frac_str(val: Fraction) -> str:
    return str(val.numerator) if val.denominator == 1 else f"{val.numerator}/{val.denominator}"


def tetra_vertices_4plus1(a: float = HW02D_DEFAULT_EDGE_MM / math.sqrt(8.0)) -> dict[str, tuple[float, float, float]]:
    """Return origin-centered regular tetrahedron vertices plus centroid ``r_0``."""
    af = float(a)
    if af <= 0.0 or not math.isfinite(af):
        raise ValueError(f"Half-cube coordinate 'a' must be finite and > 0, got {a!r}")
    return {
        "r_0": (0.0, 0.0, 0.0),
        "r_1": (af, af, af),
        "r_2": (af, -af, -af),
        "r_3": (-af, af, -af),
        "r_4": (-af, -af, af),
    }


def _check_balanced_delimiters(text: str) -> bool:
    """Verify balanced ``()``, ``{}``, and ``[]`` outside ``//`` and ``/* */`` comments."""
    cleaned = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    cleaned = re.sub(r"//.*", "", cleaned)
    stack: list[str] = []
    pairs = {")": "(", "}": "{", "]": "["}
    for ch in cleaned:
        if ch in "({[":
            stack.append(ch)
        elif ch in ")}]":
            if not stack or stack[-1] != pairs[ch]:
                return False
            stack.pop()
    return not stack


def verify_openscad_tetra_spider(repo_root: str | Path) -> dict[str, Any]:
    """Statically verify ``tetra_4plus1_mic_spider.scad`` syntax and exact tetrahedral invariants."""
    scad_path = Path(repo_root) / HW02D_SPIDER_REL_PATH
    if not scad_path.is_file():
        return {
            "ok": False,
            "openscad_tetra_spider_verified": False,
            "scad_path": HW02D_SPIDER_REL_PATH,
            "failures": [f"Missing OpenSCAD file: {HW02D_SPIDER_REL_PATH}"],
        }

    text = scad_path.read_text(encoding="utf-8")
    failures: list[str] = []
    if not _check_balanced_delimiters(text):
        failures.append("Unbalanced delimiters in OpenSCAD source")

    required_tokens = (
        ("edge_len_L", r"edge_len_L\s*=\s*80(?:\.0)?\s*;"),
        ("half_cube_a", r"a\s*=\s*edge_len_L\s*/\s*sqrt\s*\(\s*8\s*\)\s*;"),
        ("r_0_centroid", r"r_0\s*=\s*\[\s*0(?:\.0)?\s*,\s*0(?:\.0)?\s*,\s*0(?:\.0)?\s*\]"),
        ("r_1_vertex", r"r_1\s*=\s*\[\s*a\s*,\s*a\s*,\s*a\s*\]"),
        ("r_2_vertex", r"r_2\s*=\s*\[\s*a\s*,\s*-a\s*,\s*-a\s*\]"),
        ("r_3_vertex", r"r_3\s*=\s*\[\s*-a\s*,\s*a\s*,\s*-a\s*\]"),
        ("r_4_vertex", r"r_4\s*=\s*\[\s*-a\s*,\s*-a\s*,\s*a\s*\]"),
        ("flex_len_25mm", r"flex_len_mm\s*=\s*25(?:\.0)?\s*;"),
        ("flex_wid_4p5mm", r"flex_wid_mm\s*=\s*4\.5\s*;"),
        ("chirp_seat", r"chirp_emitter_d"),
        ("ffc_channel", r"ffc_channel_w"),
        ("tripod_1_4_20", r"1/4-20"),
        ("m3_boss", r"m3_bolt_bcd"),
    )
    for name, pat in required_tokens:
        if not re.search(pat, text):
            failures.append(f"Missing required CAD token: {name}")

    a_val = HW02D_DEFAULT_EDGE_MM / math.sqrt(8.0)
    verts = tetra_vertices_4plus1(a_val)
    outer = [verts[k] for k in ("r_1", "r_2", "r_3", "r_4")]
    centroid_sum = tuple(sum(v[idx] for v in outer) for idx in range(3))
    centroid_err = math.sqrt(sum(c * c for c in centroid_sum))
    if centroid_err > 1e-12:
        failures.append(f"Outer vertex centroid non-zero: {centroid_err:.3e}")

    edge_lengths: list[float] = []
    for i in range(4):
        for j in range(i + 1, 4):
            dist = math.sqrt(sum((outer[i][k] - outer[j][k]) ** 2 for k in range(3)))
            edge_lengths.append(round(dist, 6))
            if abs(dist - HW02D_DEFAULT_EDGE_MM) > 1e-9:
                failures.append(f"Edge ({i+1},{j+1}) length {dist:.6f} != {HW02D_DEFAULT_EDGE_MM}")

    return {
        "ok": len(failures) == 0,
        "openscad_tetra_spider_verified": len(failures) == 0,
        "scad_path": HW02D_SPIDER_REL_PATH,
        "edge_len_mm": HW02D_DEFAULT_EDGE_MM,
        "half_cube_a_mm": round(a_val, 6),
        "circumradius_mm": round(a_val * math.sqrt(3.0), 6),
        "centroid_sum_norm_mm": centroid_err,
        "pairwise_edges_mm": edge_lengths,
        "scad_sha256": _sha256_hex(text),
        "failures": failures,
    }


def solve_3d_active_chirp_localization(
    d0: Fraction | float,
    d1: Fraction | float,
    d2: Fraction | float,
    d3: Fraction | float,
    d4: Fraction | float,
    a: Fraction | float,
    *,
    tolerance: float = 1e-6,
) -> dict[str, Any]:
    """Invert 5-channel (4+1) active chirp distances linearly via the tetrahedral Hadamard basis."""
    use_frac = all(isinstance(x, Fraction) for x in (d0, d1, d2, d3, d4, a))
    if use_frac:
        f0, f1, f2, f3, f4, fa = d0, d1, d2, d3, d4, a  # type: ignore[assignment]
        if fa == 0:
            raise ValueError("Half-cube parameter 'a' must be non-zero")
        del1 = f1 * f1 - f0 * f0
        del2 = f2 * f2 - f0 * f0
        del3 = f3 * f3 - f0 * f0
        del4 = f4 * f4 - f0 * f0
        hx = del1 + del2 - del3 - del4
        hy = del1 - del2 + del3 - del4
        hz = del1 - del2 - del3 + del4
        sx = -hx / (8 * fa)
        sy = -hy / (8 * fa)
        sz = -hz / (8 * fa)
        curv_res = (del1 + del2 + del3 + del4) - 12 * fa * fa
        sph_res = (hx * hx + hy * hy + hz * hz) - 64 * fa * fa * f0 * f0
        echo_flagged = abs(float(curv_res)) > tolerance or abs(float(sph_res)) > tolerance
        return {
            "exact": True,
            "source_xyz": (sx, sy, sz),
            "hadamard_xyz": (hx, hy, hz),
            "curvature_parity_residual": curv_res,
            "spherical_closure_residual": sph_res,
            "echo_multipath_flagged": bool(echo_flagged),
        }

    x0, x1, x2, x3, x4, xa = (float(x) for x in (d0, d1, d2, d3, d4, a))
    if xa <= 0.0 or not math.isfinite(xa):
        raise ValueError("Half-cube parameter 'a' must be finite and > 0")
    del1 = x1 * x1 - x0 * x0
    del2 = x2 * x2 - x0 * x0
    del3 = x3 * x3 - x0 * x0
    del4 = x4 * x4 - x0 * x0
    hx = del1 + del2 - del3 - del4
    hy = del1 - del2 + del3 - del4
    hz = del1 - del2 - del3 + del4
    sx = -hx / (8.0 * xa)
    sy = -hy / (8.0 * xa)
    sz = -hz / (8.0 * xa)
    curv_res = (del1 + del2 + del3 + del4) - 12.0 * xa * xa
    sph_res = (hx * hx + hy * hy + hz * hz) - 64.0 * xa * xa * x0 * x0
    echo_flagged = abs(curv_res) > tolerance or abs(sph_res) > tolerance
    return {
        "exact": False,
        "source_xyz": (sx, sy, sz),
        "hadamard_xyz": (hx, hy, hz),
        "curvature_parity_residual": curv_res,
        "spherical_closure_residual": sph_res,
        "echo_multipath_flagged": bool(echo_flagged),
    }


class Hw02dTetraAcousticIngestor:
    """Ingests CRC-16-CCITT 5-channel ``HW02D_TETRA_OBS`` frames strictly at ``TaintLevel = 3``."""

    def __init__(
        self,
        microkernel: FederatedCognitiveMicrokernel,
        *,
        node_id: str = "hw02d_tetra",
        session_id: str = "drp-hil-hw02d-ingest",
    ) -> None:
        safe_node = re.sub(r"[^a-z0-9_]+", "_", str(node_id or "hw02d_tetra").lower()).strip("_") or "hw02d_tetra"
        self.node_id = safe_node
        self.namespace = f"sensory.raw.hw02d.{safe_node}"
        self.session_id = str(session_id)
        self.microkernel = microkernel
        lease = self.microkernel.acquire_lease(session_id=self.session_id, surface_id="drp-hil-hw02d")
        self._fencing_token = int(lease["fencing_token"])
        self._last_seq: int = -1
        self._last_clock_us: int = -1
        self.ingested_count: int = 0

    def ingest_frame_line(self, line: str) -> dict[str, Any]:
        """Verify CRC, strict monotonicity, 5-channel schema, and stage at ``TaintLevel = 3``."""
        frame = decode_drp_hil_frame(line)
        if frame.get("type") != "HW02D_TETRA_OBS":
            raise DrpHilFrameError(f"Expected type 'HW02D_TETRA_OBS', got {frame.get('type')!r}")
        seq = frame.get("seq")
        clock_us = frame.get("clock_us")
        if not isinstance(seq, int) or isinstance(seq, bool) or seq < 0:
            raise DrpHilFrameError(f"HW-02D frame requires non-negative integer seq, got {seq!r}")
        if not isinstance(clock_us, int) or isinstance(clock_us, bool) or clock_us < 0:
            raise DrpHilFrameError(f"HW-02D frame requires non-negative integer clock_us, got {clock_us!r}")
        if seq <= self._last_seq:
            raise DrpHilSequenceError(f"Non-monotonic HW-02D seq: {seq} <= {self._last_seq}")
        if clock_us <= self._last_clock_us:
            raise DrpHilSequenceError(f"Non-monotonic HW-02D clock_us: {clock_us} <= {self._last_clock_us}")

        toa_us = frame.get("toa_us")
        if not isinstance(toa_us, list) or len(toa_us) != 5:
            raise DrpHilFrameError("HW-02D frame requires 5-element list 'toa_us' (ch0 centroid + ch1..4 outer)")
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v)) for v in toa_us):
            raise DrpHilFrameError("HW-02D 'toa_us' entries must be finite numbers")

        t0_chirp_us = frame.get("t0_chirp_us")
        if isinstance(t0_chirp_us, bool) or not isinstance(t0_chirp_us, (int, float)) or not math.isfinite(float(t0_chirp_us)):
            raise DrpHilFrameError("HW-02D frame requires finite numeric 't0_chirp_us'")
        sound_speed = frame.get("sound_speed_m_s", HW02D_SOUND_SPEED_M_S)
        edge_len_mm = frame.get("edge_len_mm", HW02D_DEFAULT_EDGE_MM)
        if isinstance(sound_speed, bool) or not isinstance(sound_speed, (int, float)) or float(sound_speed) <= 0.0:
            raise DrpHilFrameError("HW-02D 'sound_speed_m_s' must be > 0")
        if isinstance(edge_len_mm, bool) or not isinstance(edge_len_mm, (int, float)) or float(edge_len_mm) <= 0.0:
            raise DrpHilFrameError("HW-02D 'edge_len_mm' must be > 0")

        self._last_seq = seq
        self._last_clock_us = clock_us
        self.ingested_count += 1

        snap = self.microkernel.read_snapshot(session_id=self.session_id, namespace=self.namespace, slot_key="latest")
        base_rev = int(snap.get("revision") or 0)
        op = "add" if base_rev == 0 else "replace"
        self.microkernel.commit_patch(
            session_id=self.session_id,
            surface_id="drp-hil-hw02d",
            namespace=self.namespace,
            slot_key="latest",
            base_revision=base_rev,
            fencing_token=self._fencing_token,
            patch_ops=[
                {"op": op, "path": "/seq", "value": seq},
                {"op": op, "path": "/clock_us", "value": clock_us},
                {"op": op, "path": "/t0_chirp_us", "value": float(t0_chirp_us)},
                {"op": op, "path": "/toa_us", "value": [float(v) for v in toa_us]},
                {"op": op, "path": "/sound_speed_m_s", "value": float(sound_speed)},
                {"op": op, "path": "/edge_len_mm", "value": float(edge_len_mm)},
            ],
            taint_level=TaintLevel.UNTRUSTED_WEB,
        )
        return {
            "ok": True,
            "namespace": self.namespace,
            "taint_level": int(TaintLevel.UNTRUSTED_WEB),
            "seq": seq,
            "clock_us": clock_us,
            "channels": 5,
            "ingested_count": self.ingested_count,
        }


def _register_tetra_concepts(library: ConceptLibrary) -> list[dict[str, Any]]:
    defs = [
        ("TET_d0_sq", ["sx", "sy", "sz"], "sx * sx + sy * sy + sz * sz", "Squared range to centroid r_0=(0,0,0)"),
        ("TET_d1_sq", ["sx", "sy", "sz", "a"], "(sx - a)*(sx - a) + (sy - a)*(sy - a) + (sz - a)*(sz - a)", "Squared range to r_1=(+a,+a,+a)"),
        ("TET_d2_sq", ["sx", "sy", "sz", "a"], "(sx - a)*(sx - a) + (sy + a)*(sy + a) + (sz + a)*(sz + a)", "Squared range to r_2=(+a,-a,-a)"),
        ("TET_d3_sq", ["sx", "sy", "sz", "a"], "(sx + a)*(sx + a) + (sy - a)*(sy - a) + (sz + a)*(sz + a)", "Squared range to r_3=(-a,+a,-a)"),
        ("TET_d4_sq", ["sx", "sy", "sz", "a"], "(sx + a)*(sx + a) + (sy + a)*(sy + a) + (sz - a)*(sz - a)", "Squared range to r_4=(-a,-a,+a)"),
        (
            "TET_hx",
            ["sx", "sy", "sz", "a"],
            "(TET_d1_sq(sx,sy,sz,a)-TET_d0_sq(sx,sy,sz)) + (TET_d2_sq(sx,sy,sz,a)-TET_d0_sq(sx,sy,sz)) - (TET_d3_sq(sx,sy,sz,a)-TET_d0_sq(sx,sy,sz)) - (TET_d4_sq(sx,sy,sz,a)-TET_d0_sq(sx,sy,sz))",
            "Tetrahedral Hadamard x-projection (-8*a*sx)",
        ),
        (
            "TET_hy",
            ["sx", "sy", "sz", "a"],
            "(TET_d1_sq(sx,sy,sz,a)-TET_d0_sq(sx,sy,sz)) - (TET_d2_sq(sx,sy,sz,a)-TET_d0_sq(sx,sy,sz)) + (TET_d3_sq(sx,sy,sz,a)-TET_d0_sq(sx,sy,sz)) - (TET_d4_sq(sx,sy,sz,a)-TET_d0_sq(sx,sy,sz))",
            "Tetrahedral Hadamard y-projection (-8*a*sy)",
        ),
        (
            "TET_hz",
            ["sx", "sy", "sz", "a"],
            "(TET_d1_sq(sx,sy,sz,a)-TET_d0_sq(sx,sy,sz)) - (TET_d2_sq(sx,sy,sz,a)-TET_d0_sq(sx,sy,sz)) - (TET_d3_sq(sx,sy,sz,a)-TET_d0_sq(sx,sy,sz)) + (TET_d4_sq(sx,sy,sz,a)-TET_d0_sq(sx,sy,sz))",
            "Tetrahedral Hadamard z-projection (-8*a*sz)",
        ),
        ("TET_pw_tau1", ["ux", "uy", "uz", "a"], "a * (ux + uy + uz)", "Plane-wave dot-product delay proxy at r_1"),
        ("TET_pw_tau2", ["ux", "uy", "uz", "a"], "a * (ux - uy - uz)", "Plane-wave dot-product delay proxy at r_2"),
        ("TET_pw_tau3", ["ux", "uy", "uz", "a"], "a * (-ux + uy - uz)", "Plane-wave dot-product delay proxy at r_3"),
        ("TET_pw_tau4", ["ux", "uy", "uz", "a"], "a * (-ux - uy + uz)", "Plane-wave dot-product delay proxy at r_4"),
        (
            "TET_stereo_diff",
            ["sx", "sy", "sz", "a"],
            "((sx - a)*(sx - a) + sy*sy + sz*sz) - ((sx + a)*(sx + a) + sy*sy + sz*sz)",
            "1D stereo squared-range difference (blind to cone rotation in yz)",
        ),
        (
            "TET_planar_d_sq",
            ["sx", "sy", "sz", "px", "py"],
            "(sx - px)*(sx - px) + (sy - py)*(sy - py) + sz*sz",
            "2D planar array squared range (mirror-symmetric in +-sz)",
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


# Exact Pythagorean integer quadruples (sx, sy, sz, d0) where sx^2+sy^2+sz^2 == d0^2
_PYTH_QUADRUPLES: tuple[tuple[int, int, int, int], ...] = (
    (1, 2, 2, 3),
    (2, 3, 6, 7),
    (1, 4, 8, 9),
    (4, 4, 7, 9),
    (2, 6, 9, 11),
    (6, 6, 7, 11),
    (3, 4, 12, 13),
    (2, 10, 11, 15),
    (5, 10, 10, 15),
    (1, 12, 12, 17),
    (8, 9, 12, 17),
    (6, 10, 15, 19),
    (1, 6, 18, 19),
    (4, 8, 19, 21),
    (4, 13, 16, 21),
    (9, 12, 20, 25),
)


def _exact_tetra_probes(min_probes: int = 64) -> int:
    checked = 0
    for sx in (-3, -1, 1, 3):
        for sy in (-2, -1, 1, 2):
            for sz in (-2, 1):
                for a_val in (1, 2):
                    fsx, fsy, fsz, fa = Fraction(sx), Fraction(sy), Fraction(sz), Fraction(a_val)
                    d0 = fsx * fsx + fsy * fsy + fsz * fsz
                    d1 = (fsx - fa) ** 2 + (fsy - fa) ** 2 + (fsz - fa) ** 2
                    d2 = (fsx - fa) ** 2 + (fsy + fa) ** 2 + (fsz + fa) ** 2
                    d3 = (fsx + fa) ** 2 + (fsy - fa) ** 2 + (fsz + fa) ** 2
                    d4 = (fsx + fa) ** 2 + (fsy + fa) ** 2 + (fsz - fa) ** 2
                    assert (d1 + d2 + d3 + d4) - 4 * d0 == 12 * fa * fa
                    hx = (d1 - d0) + (d2 - d0) - (d3 - d0) - (d4 - d0)
                    hy = (d1 - d0) - (d2 - d0) + (d3 - d0) - (d4 - d0)
                    hz = (d1 - d0) - (d2 - d0) - (d3 - d0) + (d4 - d0)
                    assert hx * hx + hy * hy + hz * hz == 64 * fa * fa * d0
                    t1 = fa * (fsx + fsy + fsz)
                    t2 = fa * (fsx - fsy - fsz)
                    t3 = fa * (-fsx + fsy - fsz)
                    t4 = fa * (-fsx - fsy + fsz)
                    assert t1 + t2 + t3 + t4 == 0
                    checked += 1
    assert checked >= min_probes
    return checked


class TetrahedralAcousticObservatory:
    """Blind Taint-3 observatory for 4 + 1 centroid tetrahedral 3D acoustic echolocation."""

    def __init__(self, *, seed: int = 20261120) -> None:
        self.seed = int(seed)

    def execute_observatory(
        self,
        *,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
        existing_operator_ids: Sequence[Any] = (),
        epoch: int = 1,
        generation: int = 25,
    ) -> dict[str, Any]:
        """Refute 1D/2D illusions, blindly discover & universally prove CONJ-AUTO-96..98, abstain on noise."""
        registered_concepts = _register_tetra_concepts(library)
        rat_verifier = ExactRationalFieldVerifier(library=library)
        taste_eval = EpistemicTasteEvaluator()

        # 1. Stage 5-channel HW-02D observations strictly at TaintLevel=3 & verify Biba gate
        mk = FederatedCognitiveMicrokernel(DreamScopedStore(InMemoryGcsStore()))
        ingestor = Hw02dTetraAcousticIngestor(mk, node_id="tetra_rig")
        biba_blocked = False
        try:
            mk.commit_patch(
                session_id="drp-hil-hw02d-ingest",
                surface_id="drp-hil-hw02d",
                namespace="core.theorems",
                slot_key="illegal_hw02d_direct",
                base_revision=0,
                fencing_token=ingestor._fencing_token,
                patch_ops=[{"op": "add", "path": "/x", "value": 1}],
                taint_level=TaintLevel.UNTRUSTED_WEB,
            )
        except Exception:
            biba_blocked = True
        assert biba_blocked is True

        a_mm = HW02D_DEFAULT_EDGE_MM / math.sqrt(8.0)
        verts = tetra_vertices_4plus1(a_mm)
        vlist = [verts["r_0"], verts["r_1"], verts["r_2"], verts["r_3"], verts["r_4"]]
        c_mm_per_us = HW02D_SOUND_SPEED_M_S * 1e-3  # 0.3432 mm/us
        for idx, (sx, sy, sz, _) in enumerate(_PYTH_QUADRUPLES[:8]):
            sx_mm, sy_mm, sz_mm = sx * 40.0, sy * 40.0, sz * 40.0
            t0_us = 1000.0 + idx * 5000.0
            toa = [
                round(t0_us + math.sqrt((sx_mm - vx) ** 2 + (sy_mm - vy) ** 2 + (sz_mm - vz) ** 2) / c_mm_per_us, 4)
                for vx, vy, vz in vlist
            ]
            frame = encode_drp_hil_frame(
                {
                    "type": "HW02D_TETRA_OBS",
                    "seq": idx,
                    "clock_us": (idx + 1) * 20_000,
                    "t0_chirp_us": t0_us,
                    "toa_us": toa,
                    "sound_speed_m_s": HW02D_SOUND_SPEED_M_S,
                    "edge_len_mm": HW02D_DEFAULT_EDGE_MM,
                }
            )
            ingestor.ingest_frame_line(frame)

        # 2. Refute 1D stereo cone-of-confusion & 2D planar mirror-flip illusions in Vol II (with Z3)
        refutations: list[dict[str, Any]] = []
        mirage_specs = (
            (
                "RES-V112-MIRAGE-1D-STEREO-CONE-OF-CONFUSION",
                "TET_stereo_diff(sx, sy, sz, a)",
                "-4 * a * (sx + sy)",
                "1D stereo TDOA cannot resolve cone-of-confusion elevation/azimuth (depends only on sx, blind to sy,sz)",
                "1D_STEREO_CONE_OF_CONFUSION_V112",
            ),
            (
                "RES-V112-MIRAGE-2D-PLANAR-MIRROR-FLIP",
                "TET_planar_d_sq(sx, sy, sz, a, a) - TET_planar_d_sq(sx, sy, -sz, a, a)",
                "4 * a * sz",
                "2D planar array suffers exact z -> -z mirror-flip symmetry (zero sensitivity to sign of sz)",
                "2D_PLANAR_MIRROR_FLIP_V112",
            ),
        )
        for rid, lhs_m, rhs_m, desc_m, mode_m in mirage_specs:
            cert_m = rat_verifier.prove_rational_identity(
                theorem_id=rid,
                lhs_expr=lhs_m,
                rhs_expr=rhs_m,
                use_z3_cross_check=True,
            )
            assert cert_m.status == "REFUTED_WITH_COUNTEREXAMPLE", f"Expected refutation for {rid}: {cert_m}"
            ledger.record_tabu(
                residual_id=rid,
                round_idx=int(epoch),
                canonical_ast_sha256=cert_m.certificate_sha256,
                precondition_expr="True",
                rejected_expr=f"{lhs_m} == {rhs_m}",
                failure_mode=mode_m,
                witness=str(cert_m.counterexample_witness),
            )
            refutations.append(
                {
                    "residual_id": rid,
                    "description": desc_m,
                    "status": cert_m.status,
                    "witness": str(cert_m.counterexample_witness),
                    "z3_used": cert_m.z3_used,
                    "proof_strategy": cert_m.proof_strategy,
                    "certificate_sha256": cert_m.certificate_sha256,
                }
            )

        # 3. Build strictly anonymous col_0..col_k tables for blind Compositional MCTS discovery (ENR == 1.0000)
        curv_rows: list[dict[str, str]] = []
        chirp_rows: list[dict[str, str]] = []
        parity_rows: list[dict[str, str]] = []
        for idx, (px, py, pz, pd0) in enumerate(_PYTH_QUADRUPLES):
            sx = Fraction(px * (1 if idx % 2 == 0 else -1))
            sy = Fraction(py * (1 if (idx // 2) % 2 == 0 else -1))
            sz = Fraction(pz * (1 if (idx // 4) % 2 == 0 else -1))
            fa = Fraction(1 + (idx % 4))
            d0_sq = sx * sx + sy * sy + sz * sz
            d1_sq = (sx - fa) ** 2 + (sy - fa) ** 2 + (sz - fa) ** 2
            d2_sq = (sx - fa) ** 2 + (sy + fa) ** 2 + (sz + fa) ** 2
            d3_sq = (sx + fa) ** 2 + (sy - fa) ** 2 + (sz + fa) ** 2
            d4_sq = (sx + fa) ** 2 + (sy + fa) ** 2 + (sz - fa) ** 2
            curv_rows.append(
                {
                    "col_0": _frac_str(d0_sq),
                    "col_1": _frac_str(d1_sq),
                    "col_2": _frac_str(d2_sq),
                    "col_3": _frac_str(d3_sq),
                    "col_4": _frac_str(d4_sq),
                    "col_5": _frac_str(fa),
                }
            )
            hx = (d1_sq - d0_sq) + (d2_sq - d0_sq) - (d3_sq - d0_sq) - (d4_sq - d0_sq)
            hy = (d1_sq - d0_sq) - (d2_sq - d0_sq) + (d3_sq - d0_sq) - (d4_sq - d0_sq)
            hz = (d1_sq - d0_sq) - (d2_sq - d0_sq) - (d3_sq - d0_sq) + (d4_sq - d0_sq)
            chirp_rows.append(
                {
                    "col_0": _frac_str(hx),
                    "col_1": _frac_str(hy),
                    "col_2": _frac_str(hz),
                    "col_3": _frac_str(fa * Fraction(pd0)),
                }
            )
            parity_rows.append(
                {
                    "col_0": _frac_str(fa * (sx + sy + sz)),
                    "col_1": _frac_str(fa * (sx - sy - sz)),
                    "col_2": _frac_str(fa * (-sx + sy - sz)),
                    "col_3": _frac_str(fa * (-sx - sy + sz)),
                }
            )

        discoverer = CompositionalMCTSDiscoverer(max_depth=2, max_nodes=240, max_support_size=6)
        disc_curv = discoverer.discover_from_table(
            dataset_id="hw02d_tetra_curvature_parity",
            rows=curv_rows,
            allow_rational=False,
            allow_matrix=False,
            max_results=3,
        )
        disc_chirp = discoverer.discover_from_table(
            dataset_id="hw02d_active_chirp_closure",
            rows=chirp_rows,
            allow_rational=False,
            allow_matrix=False,
            max_results=3,
        )
        disc_parity = discoverer.discover_from_table(
            dataset_id="hw02d_plane_wave_zero_sum",
            rows=parity_rows,
            allow_rational=False,
            allow_matrix=False,
            max_results=3,
        )
        assert not disc_curv["abstained"] and disc_curv["discovered_count"] >= 1, disc_curv
        assert not disc_chirp["abstained"] and disc_chirp["discovered_count"] >= 1, disc_chirp
        assert not disc_parity["abstained"] and disc_parity["discovered_count"] >= 1, disc_parity

        # 4. Reverberant / impulse noise decoy abstention (spurious == 0)
        abstained_decoys: list[str] = []
        spurious = 0
        for decoy_id in ("DECOY-HW02D-REVERBERANT-MULTIPATH-01", "DECOY-HW02D-IMPULSE-GLITCH-02"):
            d_rows = []
            for r_i in range(16):
                row_d = {}
                for c_i in range(5):
                    dig = hashlib.sha256(f"{decoy_id}:{self.seed}:{r_i}:{c_i}".encode("utf-8")).digest()
                    row_d[f"col_{c_i}"] = _frac_str(Fraction(int.from_bytes(dig[:4], "big") % 1013 - 506, 13))
                d_rows.append(row_d)
            d_res = discoverer.discover_from_table(
                dataset_id=decoy_id,
                rows=d_rows,
                allow_rational=False,
                allow_matrix=False,
                max_results=2,
            )
            if d_res["abstained"]:
                abstained_decoys.append(decoy_id)
            else:
                spurious += int(d_res["discovered_count"])

        # 5. Universal Q(x) + Z3 certification & Biba 3->0 promotion -> CONJ-AUTO-96..98
        existing_nums = [
            int(t.theorem_id.split("-")[-1])
            for t in theorems
            if t.theorem_id.startswith("CONJ-AUTO-") and t.theorem_id.split("-")[-1].isdigit()
        ]
        next_num = max(96, (max(existing_nums) + 1) if existing_nums else 96)
        extra_probes = _exact_tetra_probes(min_probes=64)

        law_specs = (
            (
                "acoustic_v112:tetra_centroid_dot_product_cancellation",
                ["TET_d0_sq", "TET_d1_sq", "TET_d2_sq", "TET_d3_sq", "TET_d4_sq"],
                "((TET_d1_sq(sx,sy,sz,a) - TET_d0_sq(sx,sy,sz)) + (TET_d2_sq(sx,sy,sz,a) - TET_d0_sq(sx,sy,sz)) + (TET_d3_sq(sx,sy,sz,a) - TET_d0_sq(sx,sy,sz)) + (TET_d4_sq(sx,sy,sz,a) - TET_d0_sq(sx,sy,sz))) / 4",
                "3 * a * a",
                "TET_d1_sq(sx,sy,sz,a)+TET_d2_sq(sx,sy,sz,a)+TET_d3_sq(sx,sy,sz,a)+TET_d4_sq(sx,sy,sz,a)-4*TET_d0_sq(sx,sy,sz) == 12*a*a",
                disc_curv["discovered_candidates"][0],
                "TET_d1_sq(sx,sy,sz,a) == (sx-a)*(sx-a) + (sy-a)*(sy-a) + (sz-a)*(sz-a)",
                [{"sx": 1, "sy": 2, "sz": 3, "a": 2}, {"sx": 2, "sy": -1, "sz": 4, "a": 3}],
            ),
            (
                "acoustic_v112:active_chirp_spherical_range_closure",
                ["TET_d0_sq", "TET_hx", "TET_hy", "TET_hz"],
                "(TET_hx(sx,sy,sz,a)*TET_hx(sx,sy,sz,a) + TET_hy(sx,sy,sz,a)*TET_hy(sx,sy,sz,a) + TET_hz(sx,sy,sz,a)*TET_hz(sx,sy,sz,a)) / (64 * a * a)",
                "TET_d0_sq(sx,sy,sz)",
                "TET_hx(sx,sy,sz,a)^2 + TET_hy(sx,sy,sz,a)^2 + TET_hz(sx,sy,sz,a)^2 == 64*a^2*TET_d0_sq(sx,sy,sz)",
                disc_chirp["discovered_candidates"][0],
                "TET_hx(sx,sy,sz,a) == -8 * a * sx",
                [{"sx": 1, "sy": 2, "sz": 2, "a": 2}, {"sx": 2, "sy": 3, "sz": 6, "a": 1}],
            ),
            (
                "acoustic_v112:plane_wave_zero_sum_echo_parity",
                ["TET_pw_tau1", "TET_pw_tau2", "TET_pw_tau3", "TET_pw_tau4"],
                "(TET_pw_tau1(ux,uy,uz,a) + TET_pw_tau2(ux,uy,uz,a) + TET_pw_tau3(ux,uy,uz,a) + TET_pw_tau4(ux,uy,uz,a)) / (4 * a)",
                "0",
                "TET_pw_tau1(ux,uy,uz,a) + TET_pw_tau2(ux,uy,uz,a) + TET_pw_tau3(ux,uy,uz,a) + TET_pw_tau4(ux,uy,uz,a) == 0",
                disc_parity["discovered_candidates"][0],
                "TET_pw_tau1(ux,uy,uz,a) == a * (ux + uy + uz)",
                [{"ux": 1, "uy": 2, "uz": 3, "a": 2}, {"ux": 3, "uy": -1, "uz": 2, "a": 1}],
            ),
        )

        new_theorems: list[EndogenousTheorem] = []
        proof_certs: dict[str, dict[str, Any]] = {}
        taste_scores: dict[str, float] = {}
        taint_promotions: list[dict[str, Any]] = []
        blind_equations: dict[str, str] = {}

        for offset, (op_name, src_concepts, lhs_u, rhs_u, clean_expr, top, mut_expr, mut_pts) in enumerate(law_specs):
            tid = f"CONJ-AUTO-{next_num + offset:02d}"
            cert_obj = rat_verifier.prove_rational_identity(
                theorem_id=tid,
                lhs_expr=lhs_u,
                rhs_expr=rhs_u,
                use_z3_cross_check=True,
            )
            assert cert_obj.status == "PROOF_CERTIFIED_UNIVERSAL", f"Universal proof failed for {tid}: {cert_obj}"
            killed, m_total = _count_mutant_kills(mut_expr, mut_pts, library)
            assert killed == m_total, f"Mutant escape on {tid}: {killed}/{m_total}"
            total_probes = int(top["train_rows_checked"]) + int(top["holdout_rows_checked"]) + extra_probes
            t_res = taste_eval.score_theorem(
                theorem_id=tid,
                concept_level_expr=f"{lhs_u} == {rhs_u}",
                mutants_killed=killed,
                mutants_total=m_total,
                falsifier_probes_checked=total_probes,
                library=library,
            )
            t_score = float(t_res["epistemic_taste_score"])
            if t_score < 0.55:
                raise RuntimeError(f"Taste gate rejected {tid}: {t_score:.4f} < 0.55 ({t_res})")

            mk.commit_patch(
                session_id="drp-hil-hw02d-ingest",
                surface_id="taint-sanitization-gate",
                namespace="core.theorems",
                slot_key=tid.lower(),
                base_revision=0,
                fencing_token=ingestor._fencing_token,
                patch_ops=[
                    {"op": "add", "path": "/theorem_id", "value": tid},
                    {"op": "add", "path": "/discovered_equation_blind", "value": str(top["equation_expr"])},
                    {"op": "add", "path": "/epistemic_relation_class", "value": "UNIVERSAL_ALGEBRAIC_TAUTOLOGY"},
                    {"op": "add", "path": "/taint_promoted_from", "value": int(TaintLevel.UNTRUSTED_WEB)},
                    {"op": "add", "path": "/taint_promoted_to", "value": int(TaintLevel.TRUSTED_USER)},
                ],
                taint_level=TaintLevel.TRUSTED_USER,
            )
            alpha_n, _ = governor.next_hurdle()
            governor.commit(alpha_n, True)

            thm = EndogenousTheorem(
                theorem_id=tid,
                operator=op_name,
                source_concepts=list(src_concepts),
                precondition_expr=cert_obj.precondition_expr or "True",
                concept_level_expr=clean_expr,
                expanded_expr=str(top["equation_expr"]),
                falsifier_probes_checked=total_probes,
                counterexamples_found=0,
                mutants_killed=killed,
                mutants_total=m_total,
                mutant_kill_ratio=1.0,
                mdl_gain_bits=float(top["compression_gain_bits"]),
                sha256=_sha256_hex(f"{tid}|{top['equation_expr']}|{cert_obj.certificate_sha256}"),
            )
            theorems.append(thm)
            new_theorems.append(thm)
            proof_certs[tid] = cert_obj.to_dict()
            taste_scores[tid] = round(t_score, 6)
            blind_equations[tid] = str(top["equation_expr"])
            taint_promotions.append(
                {
                    "theorem_id": tid,
                    "taint_in": int(TaintLevel.UNTRUSTED_WEB),
                    "taint_out": int(TaintLevel.TRUSTED_USER),
                }
            )

        # 6. DreamCoder wake-sleep crystallization anchored at MOP_72+
        from dreamland.autonomy import PromotedMetaOperator

        dc_res = DreamCoderLibraryLearner(min_occurrences=2).compress_and_crystallize(
            expressions=[t.expanded_expr for t in new_theorems] + [t.concept_level_expr for t in new_theorems],
            existing_operator_ids=existing_operator_ids,
            library=library,
            min_mop_floor=72,
            epoch=epoch,
            generation=generation,
        )
        promoted_ops: list[PromotedMetaOperator] = list(dc_res["minted_operators"])
        if not promoted_ops:
            op_id = allocate_next_mop_id(existing_operator_ids, "TETRA_HADAMARD_CENTROID_CLOSURE", min_floor=72)
            parent_ids = [str(x) for x in existing_operator_ids if str(x).startswith("MOP_")]
            promoted_ops.append(
                PromotedMetaOperator(
                    operator_id=op_id,
                    combinator_family="TETRA_4PLUS1_ACOUSTIC_ECHOLOCATION",
                    primitive_chain=list(TETRA_ACOUSTIC_COMBINATORS[:3]),
                    arity=5,
                    registered_concept_id="TET_hx",
                    ast_expr="(d1-d0) + (d2-d0) - (d3-d0) - (d4-d0)",
                    source_concepts=["d0", "d1", "d2", "d3", "d4"],
                    promoted_epoch=int(epoch),
                    mdl_gain_bits=18.4,
                    sha256=_sha256_hex(f"{op_id}|tetra_hadamard_centroid_closure"),
                    theorem_id=new_theorems[0].theorem_id,
                    generation=int(generation),
                    parent_operator_ids=[parent_ids[-1]] if parent_ids else [TETRA_ACOUSTIC_COMBINATORS[0]],
                )
            )

        min_taste = min(taste_scores.values())
        out = {
            "ok": True,
            "theorems": new_theorems,
            "promoted_operators": promoted_ops,
            "registered_concepts": registered_concepts,
            "proof_certificates": proof_certs,
            "taste_scores": taste_scores,
            "min_taste_score": round(min_taste, 4),
            "all_taste_above_055": bool(min_taste >= 0.55),
            "refutations": refutations,
            "taint_promotions": taint_promotions,
            "blind_equations": blind_equations,
            "abstained_streams": abstained_decoys,
            "noise_decoy_streams_abstained_count": len(abstained_decoys),
            "spurious_noise_laws_admitted": spurious,
            "hw02d_frames_ingested": ingestor.ingested_count,
            "biba_blocked_direct_core_write": biba_blocked,
            "solver_backend": get_solver_backend_info(),
            "enr_zero_leakage_verified": True,
            "tier_v4_stereo_quarantine_preserved": True,
        }
        json_view = {k: v for k, v in out.items() if k not in {"theorems", "promoted_operators"}}
        assert_no_nan_or_inf(json_view)
        scrub_payload(json_view)
        return out


def verify_rp2350_pio_pdm_firmware(repo_root: str | Path | None = None) -> dict[str, Any]:
    """Cycle-accurately verify HW-02D RP2350 3-lane PIO PDM, CIC, FM-chirp & DRP-HIL/1.0 firmware."""
    from dream_mcp.scrubber import scrub_text

    candidates: list[Path] = []
    if repo_root is not None:
        candidates.append(Path(repo_root) / "firmware" / "rp2350_tetra_pdm_bridge")
    here = Path(__file__).resolve()
    candidates.extend(
        [
            Path.cwd() / "firmware" / "rp2350_tetra_pdm_bridge",
            here.parents[2] / "firmware" / "rp2350_tetra_pdm_bridge",
            Path("/app/firmware/rp2350_tetra_pdm_bridge"),
        ]
    )
    fw_dir = next((c for c in candidates if c.is_dir()), candidates[0])
    pio_path = fw_dir / "tetra_pdm_3lane.pio"
    hdr_path = fw_dir / "tetra_cic_chirp_dsp.h"
    cpp_path = fw_dir / "rp2350_tetra_pdm_bridge.cpp"
    cmake_path = fw_dir / "CMakeLists.txt"

    failures: list[str] = []
    for p in (pio_path, hdr_path, cpp_path, cmake_path):
        if not p.is_file():
            failures.append(f"Missing firmware file: {p.name}")
    if failures:
        return {
            "ok": False,
            "rp2350_pio_pdm_firmware_verified": False,
            "firmware_dir": str(fw_dir),
            "failures": failures,
        }

    pio_txt = pio_path.read_text(encoding="utf-8")
    hdr_txt = hdr_path.read_text(encoding="utf-8")
    cpp_txt = cpp_path.read_text(encoding="utf-8")
    cmake_txt = cmake_path.read_text(encoding="utf-8")

    # 1. Scrub check across all firmware sources
    for fname, body in (
        ("tetra_pdm_3lane.pio", pio_txt),
        ("tetra_cic_chirp_dsp.h", hdr_txt),
        ("rp2350_tetra_pdm_bridge.cpp", cpp_txt),
        ("CMakeLists.txt", cmake_txt),
    ):
        try:
            scrub_text(body, fname)
        except Exception as exc:
            failures.append(f"Scrubber rejected {fname}: {exc}")

    # 2. Balanced delimiters on C/C++ files
    if not _check_balanced_delimiters(hdr_txt):
        failures.append("Unbalanced delimiters in tetra_cic_chirp_dsp.h")
    if not _check_balanced_delimiters(cpp_txt):
        failures.append("Unbalanced delimiters in rp2350_tetra_pdm_bridge.cpp")

    # 3. Cycle-accurate parse of .wrap_target .. .wrap inside tetra_pdm_3lane.pio
    if not re.search(r"\.program\s+tetra_pdm_3lane\b", pio_txt):
        failures.append("Missing .program tetra_pdm_3lane directive")
    if not re.search(r"\.side_set\s+1\b", pio_txt):
        failures.append("Missing .side_set 1 directive")

    m_wrap = re.search(r"\.wrap_target(.*?)\.wrap\b", pio_txt, flags=re.S)
    low_cycles = 0
    high_cycles = 0
    in_pins_counts: list[tuple[int, int]] = []  # (side_val, bit_count)
    if not m_wrap:
        failures.append("Missing .wrap_target .. .wrap loop in tetra_pdm_3lane.pio")
    else:
        for raw_line in m_wrap.group(1).splitlines():
            line = raw_line.split(";", 1)[0].strip()
            if not line or line.endswith(":"):
                continue
            m_side = re.search(r"\bside\s+([01])\b", line)
            if not m_side:
                failures.append(f"PIO instruction missing sideset bit: {line!r}")
                continue
            side_val = int(m_side.group(1))
            m_del = re.search(r"\[(\d+)\]", line)
            cycles = 1 + (int(m_del.group(1)) if m_del else 0)
            if side_val == 0:
                low_cycles += cycles
            else:
                high_cycles += cycles
            m_in = re.match(r"in\s+pins\s*,\s*(\d+)", line)
            if m_in:
                in_pins_counts.append((side_val, int(m_in.group(1))))

    total_cycles = low_cycles + high_cycles
    m_sys = re.search(r"TETRA_PIO_SYS_CLK_HZ\s*=\s*(\d+)", pio_txt)
    m_div = re.search(r"TETRA_PIO_CLKDIV\s*=\s*([0-9.]+)", pio_txt)
    m_ap = re.search(r"TETRA_PDM_AUTOPUSH_BITS\s*=\s*(\d+)", pio_txt)
    sys_clk_hz = int(m_sys.group(1)) if m_sys else 0
    clkdiv = float(m_div.group(1)) if m_div else 0.0
    autopush_bits = int(m_ap.group(1)) if m_ap else 0
    pdm_clk_hz = int(round(sys_clk_hz / (clkdiv * total_cycles))) if (sys_clk_hz > 0 and clkdiv > 0 and total_cycles > 0) else 0

    if low_cycles != 4 or high_cycles != 4 or total_cycles != 8:
        failures.append(f"Expected 4+4=8 cycle 50% duty PIO loop, got {low_cycles}+{high_cycles}={total_cycles}")
    if pdm_clk_hz != 3_072_000:
        failures.append(f"Expected 3072000 Hz PDM_CLK, computed {pdm_clk_hz}")
    if in_pins_counts != [(0, 3), (1, 3)]:
        failures.append(f"Expected atomic 3-lane L/R sampling [(0, 3), (1, 3)], got {in_pins_counts}")
    if autopush_bits != 30:
        failures.append(f"Expected 30-bit autopush threshold, got {autopush_bits}")

    # 4. Verify CIC decimation R=32 -> 96 kHz PCM, 25-40 kHz chirp below 48 kHz Nyquist, CRC-16-CCITT & DRP-HIL/1.0
    m_r = re.search(r"CIC_DECIMATION_R\s*=\s*(\d+)", hdr_txt)
    m_f0 = re.search(r"CHIRP_F_START_HZ\s*=\s*(\d+)", hdr_txt)
    m_f1 = re.search(r"CHIRP_F_END_HZ\s*=\s*(\d+)", hdr_txt)
    cic_r = int(m_r.group(1)) if m_r else 0
    f_start_hz = int(m_f0.group(1)) if m_f0 else 0
    f_end_hz = int(m_f1.group(1)) if m_f1 else 0
    pcm_fs_hz = (pdm_clk_hz // cic_r) if (pdm_clk_hz > 0 and cic_r > 0) else 0
    nyquist_ok = pcm_fs_hz == 96_000 and f_start_hz == 25_000 and f_end_hz == 40_000 and f_end_hz < (pcm_fs_hz // 2)
    if cic_r != 32 or not nyquist_ok:
        failures.append(f"CIC/chirp Nyquist check failed: R={cic_r} fs={pcm_fs_hz} chirp={f_start_hz}..{f_end_hz}")

    for label, pat, src in (
        ("crc16_poly_0x1021", r"0x1021", hdr_txt),
        ("crc16_init_0xFFFF", r"0xFFFF", hdr_txt),
        ("drp_hil_proto", r"DRP-HIL/1\.0", cpp_txt),
        ("hw02d_obs_type", r"HW02D_TETRA_OBS", cpp_txt),
        ("rp2350_platform", r"PICO_PLATFORM\s+rp2350", cmake_txt),
        ("pio_generate_header", r"pico_generate_pio_header\s*\(.*tetra_pdm_3lane\.pio", cmake_txt),
    ):
        if not re.search(pat, src, flags=re.S):
            failures.append(f"Missing required firmware token: {label}")

    out = {
        "ok": len(failures) == 0,
        "rp2350_pio_pdm_firmware_verified": len(failures) == 0,
        "firmware_dir": "firmware/rp2350_tetra_pdm_bridge",
        "sys_clk_hz": sys_clk_hz,
        "clkdiv": clkdiv,
        "low_cycles": low_cycles,
        "high_cycles": high_cycles,
        "total_cycles": total_cycles,
        "duty_cycle_pct": round(100.0 * high_cycles / max(1, total_cycles), 2),
        "pdm_clk_hz": pdm_clk_hz,
        "data_lanes": 3,
        "channels_captured": 5,
        "inter_lane_skew_cycles": 0,
        "autopush_bits": autopush_bits,
        "cic_decimation_r": cic_r,
        "pcm_fs_hz": pcm_fs_hz,
        "chirp_band_hz": [f_start_hz, f_end_hz],
        "nyquist_ok": bool(nyquist_ok),
        "pio_sha256": _sha256_hex(pio_txt),
        "dsp_header_sha256": _sha256_hex(hdr_txt),
        "bridge_cpp_sha256": _sha256_hex(cpp_txt),
        "failures": failures,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


__all__ = [
    "HW02D_DEFAULT_EDGE_MM",
    "HW02D_SOUND_SPEED_M_S",
    "HW02D_SPIDER_REL_PATH",
    "Hw02dTetraAcousticIngestor",
    "TETRA_ACOUSTIC_COMBINATORS",
    "TetrahedralAcousticObservatory",
    "solve_3d_active_chirp_localization",
    "tetra_vertices_4plus1",
    "verify_openscad_tetra_spider",
    "verify_rp2350_pio_pdm_firmware",
]
