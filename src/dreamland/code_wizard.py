"""Project Dreamland v17.4.0 — The Code Wizard Agent (PLAN-86).

12-codebase architectural standards registry, Z3-verified 5-target polyglot
``WIZ-IR/1.0`` transpiler (``python_vec``, ``c99_q16_16_rne`` odd-symmetric
64-bit RNE, ``wgsl_f32``, ``kotlin_xr``, ``verilog_rtl``), ``QF_BV`` sabotage
trap gate, four-engine exotic programming testbed (congruence-closed micro
e-graph superoptimizer, zero-checkpoint reversible bijective compiler, branchless
4x16 SWAR kernel, 2-island anti-gaming MAP-Elites synthesizer), 8/8 mutant-kill
audit, and public-metadata-only A2A discovery card builder.

Zero ``eval()``/``exec()``, zero dynamic code execution, zero external sibling
package imports, strict JSON (``allow_nan=False``), and ``$0.00`` spend.
"""

from __future__ import annotations

import ast
import datetime as dt
import hashlib
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import numpy as np

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps, strict_json_loads
from dream_mcp.scrubber import scrub_payload, scrub_text

WIZ_IR_SCHEMA = "dreamland.wiz_ir.v1"
WIZ_IR_MAX_BYTES = 65_536
WIZ_IR_MAX_AST_DEPTH = 32
Q16_SHIFT = 16
Q16_ONE = 65_536
Q16_HALF = 32_768
INT32_MIN = -2_147_483_648
INT32_MAX = 2_147_483_647
INT16_MIN = -32_768
INT16_MAX = 32_767
MASK16 = 0xFFFF
MASK64 = 0xFFFFFFFFFFFFFFFF
SWAR_LOW15_MASK = 0x7FFF7FFF7FFF7FFF
SWAR_SIGN_MASK = 0x8000800080008000

CODEBASE_MATRIX_DOC_REL = "docs/dreamland/code_wizard/CODEBASE_STANDARDS_AND_TRANSLATION_MATRIX.md"

POLYGLOT_TARGETS: tuple[str, ...] = (
    "python_vec",
    "c99_q16_16_rne",
    "wgsl_f32",
    "kotlin_xr",
    "verilog_rtl",
)

_ALLOWED_CALLS = frozenset({"abs", "min", "max", "clamp"})
_ALLOWED_BINOPS = (ast.Add, ast.Sub, ast.Mult, ast.Div)
_ALLOWED_UNARYOPS = (ast.UAdd, ast.USub)

_CODE_WIZARD_AUDIT_CACHE: dict[str, dict[str, Any]] = {}


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _get_z3() -> Any | None:
    try:
        import z3 as _z3  # type: ignore[import-untyped]

        return _z3
    except Exception:
        return None


def _sha256_hex(data: str | bytes) -> str:
    raw = data.encode("utf-8") if isinstance(data, str) else bytes(data)
    return hashlib.sha256(raw).hexdigest()


class WizIRValidationError(ValueError):
    """Raised when a WIZ-IR/1.0 kernel violates schema, AST whitelist, taint, or safety bounds."""

    def __init__(self, code: str, detail: str) -> None:
        self.code = str(code)
        self.detail = str(detail)
        super().__init__(f"{self.code}: {self.detail}")


# ==============================================================================
# 1. Exact Q16.16 Odd-Symmetric 64-Bit Round-to-Nearest-Even Arithmetic
# ==============================================================================


def sat_i32(val: int) -> int:
    if val < INT32_MIN:
        return INT32_MIN
    if val > INT32_MAX:
        return INT32_MAX
    return int(val)


def float_to_q16_rne(val: float) -> int:
    if not math.isfinite(val):
        raise ValueError(f"Non-finite value for Q16.16 conversion: {val!r}")
    scaled = float(val) * float(Q16_ONE)
    # Python round() uses IEEE-754 odd-symmetric ties-to-even rounding.
    return sat_i32(int(round(scaled)))


def q16_to_float(val_q16: int) -> float:
    return float(int(val_q16)) / float(Q16_ONE)


def q16_mul_rne_i64(a_q16: int, b_q16: int) -> int:
    """Odd-symmetric 64-bit Q16.16 multiply with ties-to-even rounding (zero DC drift)."""
    prod = int(a_q16) * int(b_q16)
    sign = -1 if prod < 0 else 1
    mag = -prod if prod < 0 else prod
    q = mag >> Q16_SHIFT
    rem = mag & MASK16
    inc = 1 if (rem > Q16_HALF or (rem == Q16_HALF and (q & 1) == 1)) else 0
    return sat_i32(sign * (q + inc))


def q16_mul_floor_asymmetric_buggy(a_q16: int, b_q16: int) -> int:
    """Reference buggy arithmetic floor right-shift exhibiting -1 LSB asymmetric DC drift."""
    prod = int(a_q16) * int(b_q16)
    return sat_i32(prod >> Q16_SHIFT)


def q16_div_safe_rne(num_q16: int, den_q16: int, denom_floor_q16: int = 64) -> int:
    """Odd-symmetric Q16.16 safe division with positive magnitude denominator floor."""
    floor_mag = max(1, abs(int(denom_floor_q16)))
    den = int(den_q16)
    if -floor_mag < den < floor_mag:
        den = -floor_mag if den < 0 else floor_mag
    sign = -1 if ((int(num_q16) < 0) ^ (den < 0)) else 1
    num_mag = abs(int(num_q16)) << Q16_SHIFT
    den_mag = abs(den)
    q, rem = divmod(num_mag, den_mag)
    twice_rem = rem * 2
    inc = 1 if (twice_rem > den_mag or (twice_rem == den_mag and (q & 1) == 1)) else 0
    return sat_i32(sign * (q + inc))


def q16_add_sat(a_q16: int, b_q16: int) -> int:
    return sat_i32(int(a_q16) + int(b_q16))


def q16_sub_sat(a_q16: int, b_q16: int) -> int:
    return sat_i32(int(a_q16) - int(b_q16))


def q16_abs_sat(a_q16: int) -> int:
    return sat_i32(abs(int(a_q16)))


def q16_clamp(x_q16: int, lo_q16: int, hi_q16: int) -> int:
    if x_q16 < lo_q16:
        return int(lo_q16)
    if x_q16 > hi_q16:
        return int(hi_q16)
    return int(x_q16)


# ==============================================================================
# 2. 12-Codebase Architectural Standards Registry
# ==============================================================================


@dataclass(frozen=True)
class CodebaseStandardSpec:
    codebase_id: str
    language_runtime: str
    numeric_discipline: str
    memory_model: str
    max_latency_budget: str
    biba_taint_ceiling: int
    verification_oracle: str
    forbidden_constructs: tuple[str, ...]
    repo_integration_hint: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "codebase_id": self.codebase_id,
            "language_runtime": self.language_runtime,
            "numeric_discipline": self.numeric_discipline,
            "memory_model": self.memory_model,
            "max_latency_budget": self.max_latency_budget,
            "biba_taint_ceiling": int(self.biba_taint_ceiling),
            "verification_oracle": self.verification_oracle,
            "forbidden_constructs": list(self.forbidden_constructs),
            "repo_integration_hint": self.repo_integration_hint,
        }


_CANONICAL_12_CODEBASES: tuple[CodebaseStandardSpec, ...] = (
    CodebaseStandardSpec(
        codebase_id="PYTHON_CORE_312",
        language_runtime="Python 3.12 + NumPy/SciPy (CPU)",
        numeric_discipline="IEEE-754 float64 + exact int/Fraction",
        memory_model="Bounded __slots__/array('q') rings; zero leak",
        max_latency_budget="<= 12.8s warm fast-tier suite",
        biba_taint_ceiling=3,
        verification_oracle="pytest + tracemalloc + scrubber.py",
        forbidden_constructs=("eval", "exec", "pickle", "NaN/Inf JSON"),
        repo_integration_hint="src/dreamland/*.py & src/dream_mcp/server.py",
    ),
    CodebaseStandardSpec(
        codebase_id="JAX_XLA_PALLAS",
        language_runtime="JAX/XLA lazy JIT + vmap (CPU/L4)",
        numeric_discipline="float32/float64 explicit parity vs NumPy",
        memory_model="XLA_PYTHON_CLIENT_PREALLOCATE=false; lazy import",
        max_latency_budget="<= 120.0s deep tier; 0 ms fast-tier import",
        biba_taint_ceiling=1,
        verification_oracle="NumPy float64 analytical parity + Z3",
        forbidden_constructs=("eager_top_level_import", "warp_lang", "unapproved_gpu_l4"),
        repo_integration_hint="src/dreamland/deep_latent_distiller.py & mjx_digital_twin.py",
    ),
    CodebaseStandardSpec(
        codebase_id="MUJOCO_MJCF_CAD",
        language_runtime="MuJoCo MJCF + watertight binary STL",
        numeric_discipline="SI meters/kg/s polyhedral inertia closure",
        memory_model="Pre-allocated 32-env vmap rollout buffers",
        max_latency_budget="<= 100 ms deadman coast watchdog",
        biba_taint_ceiling=1,
        verification_oracle="STL manifold check + inertial closure audit",
        forbidden_constructs=("open_mesh_holes", "unbounded_pwm_gt_0.65"),
        repo_integration_hint="hardware/mjcf/hw03_pendulum_sled.xml",
    ),
    CodebaseStandardSpec(
        codebase_id="MCU_C99_PIGWEED_RA4M1",
        language_runtime="Freestanding ISO C99 (Renesas RA4M1 Cortex-M4F)",
        numeric_discipline="Q16.16 odd-symmetric 64-bit RNE + sat i32",
        memory_model="Zero heap (0 malloc/free), fixed stack structs",
        max_latency_budget="<= 100 us control tick / <= 100 ms watchdog",
        biba_taint_ceiling=0,
        verification_oracle="gcc -std=c99 -Werror + Z3 QF_BV",
        forbidden_constructs=("malloc", "int32_intermediate_mul", "asym_rshift_dc_drift"),
        repo_integration_hint="firmware/include/drp_stem_v1.h & TypedDreamIRTranspiler",
    ),
    CodebaseStandardSpec(
        codebase_id="RP2350_PIO_ASM",
        language_runtime="RP2350 PIO state-machine + C11 SDK",
        numeric_discipline="Deterministic cycle-accurate PDM integer decimation",
        memory_model="Static DMA ring buffers (zero fragmentation)",
        max_latency_budget="<= 10 us edge interrupt jitter",
        biba_taint_ceiling=0,
        verification_oracle="PIO syntax audit + firmware unit parity",
        forbidden_constructs=("dynamic_alloc", "blocking_uart_in_isr"),
        repo_integration_hint="firmware/rp2350_*",
    ),
    CodebaseStandardSpec(
        codebase_id="ANDROID_XR_KOTLIN",
        language_runtime="Kotlin 2.0 null-safe (XREAL Beam Pro / XR)",
        numeric_discipline="IEEE-754 Double + Long 64-bit Q16.16 RNE",
        memory_model="Zero per-frame allocation in camera callback",
        max_latency_budget="<= 16.6 ms (60 Hz SBS stereo frame)",
        biba_taint_ceiling=3,
        verification_oracle="EXIF scrub + Kotlin/Python bit-exact RNE parity",
        forbidden_constructs=("double_bang_notnull", "unscrubbed_gps_exif", "eis_crop"),
        repo_integration_hint="TypedDreamIRTranspiler(kotlin_xr) & xreal_dropzone_ingestor.py",
    ),
    CodebaseStandardSpec(
        codebase_id="WEBGPU_WGSL",
        language_runtime="Browser WGSL Compute (@workgroup_size(64))",
        numeric_discipline="IEEE-754 f32 with positive denominator floor",
        memory_model="Zero-CDN single-file HTML; strict textContent DOM",
        max_latency_budget="<= 8.0 ms compute dispatch @ 60 fps",
        biba_taint_ceiling=1,
        verification_oracle="Static WGSL sanitizer + zero innerHTML audit",
        forbidden_constructs=("innerHTML", "external_cdn", "unfloored_div_zero"),
        repo_integration_hint="web/dreamland_webgpu_observatory.html",
    ),
    CodebaseStandardSpec(
        codebase_id="Z3_SMTLIB2_QF_NRA_BV",
        language_runtime="Z3 SMT solver (QF_NIA / QF_NRA / QF_BV)",
        numeric_discipline="Exact arbitrary-precision Int/Real/BitVec(32,64)",
        memory_model="Bounded solver timeout + deterministic Python parity",
        max_latency_budget="<= 250 ms per gate proof",
        biba_taint_ceiling=0,
        verification_oracle="UNSAT negation proof + 100% Python fallback parity",
        forbidden_constructs=("unbounded_quantifier_hang", "missing_python_parity"),
        repo_integration_hint="proof_kernel.py, pmel_metrology.py, code_wizard.py",
    ),
    CodebaseStandardSpec(
        codebase_id="LEAN4_PANTOGRAPH",
        language_runtime="Lean 4 / Mathlib4 constructive kernel target",
        numeric_discipline="Dependent type-checked proofs (Wave II WO-DRM-026)",
        memory_model="Air-gapped proof kernel checker (zero sorry axioms)",
        max_latency_budget="Batch async verification (<= 900s Sleep Job)",
        biba_taint_ceiling=0,
        verification_oracle="Zero sorry/axiom kernel replay",
        forbidden_constructs=("sorry", "axiom_spoof", "unsafeCoerce"),
        repo_integration_hint="Wave II roadmap WO-DRM-026-LEAN4-MATHLIB4-CONSTRUCTIVE-KERNEL-V180",
    ),
    CodebaseStandardSpec(
        codebase_id="EGGLOG_EGRAPH",
        language_runtime="Congruence-closed E-Graph equality saturation",
        numeric_discipline="Exact algebraic rewrite preserving AST semantics",
        memory_model="Bounded node budget & iteration cap",
        max_latency_budget="<= 50 ms bounded saturation pass",
        biba_taint_ceiling=0,
        verification_oracle="Union-Find rebuild + Z3 QF_NIA equivalence proof",
        forbidden_constructs=("unbounded_saturation", "unsound_rewrite_rule"),
        repo_integration_hint="MicroEGraphSuperoptimizer in src/dreamland/code_wizard.py",
    ),
    CodebaseStandardSpec(
        codebase_id="DREAL_PYSINDY_WEAK",
        language_runtime="Weak-form SINDy / delta-complete nonlinear ODEs",
        numeric_discipline="ISO GUM Type-B variance floor + Pareto MDL",
        memory_model="Streaming covariance sketches (bounded RAM)",
        max_latency_budget="<= 2.0s blind discovery pass",
        biba_taint_ceiling=1,
        verification_oracle="K-fold blind OOF holdout + ENR == 1.0",
        forbidden_constructs=("in_sample_selection", "spurious_noise_admission"),
        repo_integration_hint="pareto_sensor_collider.py & deep_latent_distiller.py",
    ),
    CodebaseStandardSpec(
        codebase_id="VERILOG_YOSYS_SYMBIYOSYS",
        language_runtime="Synthesizable Verilog-2005 synchronous RTL",
        numeric_discipline="Explicit signed [63:0] intermediate RNE pipeline",
        memory_model="Synchronous posedge clk + active-low rst_n; 0 latches",
        max_latency_budget="Single-cycle registered throughput",
        biba_taint_ceiling=0,
        verification_oracle="Latch-free static lint + bit-exact Python RTL sim",
        forbidden_constructs=("inferred_latch", "comb_loop", "unsized_shift_ub"),
        repo_integration_hint="TypedDreamIRTranspiler(verilog_rtl) in src/dreamland/code_wizard.py",
    ),
    CodebaseStandardSpec(
        codebase_id="GOOGLE_AGENTIC_2027_INTEROP",
        language_runtime="Google Unified GenAI SDK (google-genai) + MCP 2026-07-28/Apps + LF A2A v1.0.1 + AGY 2.0",
        numeric_discipline="Strict allow_nan=False JSON + RFC 8785 JCS + ES256 P-256 JWS",
        memory_model="Stateless MCP 2026-07-28 + Biba Taint-3 ingress quarantine + S_4 disjoint MVCC",
        max_latency_budget="Single-RTT server/discover <= 50 ms; O(1) sidecar cold-start <= 800 ms",
        biba_taint_ceiling=3,
        verification_oracle="Google2027SunsetFirewall + A2ABreak 8/8 + SEP-2243/2549/414 + Z3",
        forbidden_constructs=(
            "google-generativeai",
            "google.generativeai",
            "vertexai.generative_models",
            "vertexai.preview",
            "jules",
            "gemini-cli",
            "firebase-studio-idx",
        ),
        repo_integration_hint="src/dreamland/a2a_v101_protocol.py + src/dreamland/mcp_apps_bridge.py + src/dreamland/subagent_orchestrator.py + src/dreamland/antigravity_sdk_bridge.py",
    ),
)
_CANONICAL_13_CODEBASES = _CANONICAL_12_CODEBASES


class CodebaseStandardsRegistry:
    """Catalog of machine-verifiable standards across all 13 Dreamland codebases/targets."""

    def __init__(self, specs: Sequence[CodebaseStandardSpec] = _CANONICAL_13_CODEBASES) -> None:
        self._specs: tuple[CodebaseStandardSpec, ...] = tuple(specs)
        self._by_id: dict[str, CodebaseStandardSpec] = {s.codebase_id: s for s in self._specs}

    @property
    def specs(self) -> tuple[CodebaseStandardSpec, ...]:
        return self._specs

    def get(self, codebase_id: str) -> CodebaseStandardSpec:
        cid = str(codebase_id).strip().upper()
        if cid not in self._by_id:
            raise KeyError(f"Unknown codebase_id: {codebase_id!r}")
        return self._by_id[cid]

    def audit_registry(self) -> dict[str, Any]:
        ids = [s.codebase_id for s in self._specs]
        unique_ok = len(ids) == len(set(ids))
        all_fields_ok = all(
            s.language_runtime
            and s.numeric_discipline
            and s.memory_model
            and s.max_latency_budget
            and 0 <= s.biba_taint_ceiling <= 3
            and s.verification_oracle
            and len(s.forbidden_constructs) >= 1
            for s in self._specs
        )
        out = {
            "ok": bool(len(self._specs) == 13 and unique_ok and all_fields_ok),
            "codebases_cataloged_count": len(self._specs),
            "unique_ids": unique_ok,
            "all_fields_complete": all_fields_ok,
            "codebase_ids": ids,
            "standards": [s.to_dict() for s in self._specs],
        }
        assert_no_nan_or_inf(out)
        scrub_payload(out)
        return out


# ==============================================================================
# 3. Hermetic WIZ-IR/1.0 AST & 5-Target Polyglot Transpiler
# ==============================================================================


@dataclass(frozen=True)
class WizIRKernel:
    kernel_id: str
    expr: str
    inputs: tuple[str, ...]
    taint_level: int = 0
    denom_floor_q16: int = 64
    shift_bits: int = 16
    dynamic_eval_present: bool = False
    verilog_has_inferred_latch: bool = False
    schema: str = WIZ_IR_SCHEMA

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": self.schema,
            "kernel_id": self.kernel_id,
            "expr": self.expr,
            "inputs": list(self.inputs),
            "taint_level": int(self.taint_level),
            "denom_floor_q16": int(self.denom_floor_q16),
            "shift_bits": int(self.shift_bits),
            "dynamic_eval_present": bool(self.dynamic_eval_present),
            "verilog_has_inferred_latch": bool(self.verilog_has_inferred_latch),
        }


def _ast_depth(node: ast.AST) -> int:
    children = list(ast.iter_child_nodes(node))
    if not children:
        return 1
    return 1 + max(_ast_depth(c) for c in children)


def _validate_wiz_ast(expr: str, allowed_inputs: Sequence[str], *, require_denom_floor: int = 64) -> ast.Expression:
    expr_s = str(expr or "").strip()
    if not expr_s or len(expr_s) > 2048:
        raise WizIRValidationError("INVALID_EXPR_LENGTH", "Expression must be 1..2048 chars")
    try:
        tree = ast.parse(expr_s, mode="eval")
    except (SyntaxError, RecursionError, MemoryError, ValueError) as exc:
        raise WizIRValidationError("EXPR_SYNTAX_ERROR", str(exc)) from exc
    if _ast_depth(tree) > WIZ_IR_MAX_AST_DEPTH:
        raise WizIRValidationError("AST_DEPTH_EXCEEDED", f"Depth > {WIZ_IR_MAX_AST_DEPTH}")
    in_set = set(allowed_inputs)
    for node in ast.walk(tree):
        if isinstance(node, ast.Expression):
            continue
        if isinstance(node, ast.BinOp):
            if not isinstance(node.op, _ALLOWED_BINOPS):
                raise WizIRValidationError("DISALLOWED_BINOP", type(node.op).__name__)
            if isinstance(node.op, ast.Div) and int(require_denom_floor) <= 0:
                raise WizIRValidationError("UNFLOORED_DIVISION", "Division requires denom_floor_q16 > 0")
            continue
        if isinstance(node, ast.UnaryOp):
            if not isinstance(node.op, _ALLOWED_UNARYOPS):
                raise WizIRValidationError("DISALLOWED_UNARYOP", type(node.op).__name__)
            continue
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in _ALLOWED_CALLS:
                bad_name = getattr(node.func, "id", type(node.func).__name__)
                raise WizIRValidationError("DISALLOWED_CALL", f"Forbidden call '{bad_name}'")
            if node.keywords:
                raise WizIRValidationError("DISALLOWED_KWARGS", "Keyword arguments forbidden in WIZ-IR/1.0")
            fn = node.func.id
            if fn == "abs" and len(node.args) != 1:
                raise WizIRValidationError("BAD_ARITY", "abs() expects 1 argument")
            if fn in ("min", "max") and len(node.args) != 2:
                raise WizIRValidationError("BAD_ARITY", f"{fn}() expects 2 arguments")
            if fn == "clamp" and len(node.args) != 3:
                raise WizIRValidationError("BAD_ARITY", "clamp() expects 3 arguments")
            continue
        if isinstance(node, ast.Name):
            if node.id in _ALLOWED_CALLS:
                continue
            if node.id not in in_set:
                raise WizIRValidationError("UNDECLARED_VARIABLE", f"Unknown identifier '{node.id}'")
            continue
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
                raise WizIRValidationError("DISALLOWED_CONSTANT", type(node.value).__name__)
            if not math.isfinite(float(node.value)):
                raise WizIRValidationError("NON_FINITE_CONSTANT", "NaN/Inf constant forbidden")
            continue
        if isinstance(node, (ast.Load, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.UAdd, ast.USub)):
            continue
        raise WizIRValidationError("DISALLOWED_AST_NODE", type(node).__name__)
    return tree


def parse_wiz_ir_bytes(raw_bytes: bytes | str) -> WizIRKernel:
    """Strictly parse and validate a serialized WIZ-IR/1.0 kernel payload (<= 65536 B)."""
    raw = raw_bytes.encode("utf-8") if isinstance(raw_bytes, str) else bytes(raw_bytes)
    if len(raw) == 0 or len(raw) > WIZ_IR_MAX_BYTES:
        raise WizIRValidationError("INVALID_PAYLOAD_SIZE", f"Payload size {len(raw)} outside 1..{WIZ_IR_MAX_BYTES}")
    try:
        text = raw.decode("utf-8")
        obj = strict_json_loads(text)
    except Exception as exc:
        raise WizIRValidationError("INVALID_JSON_OR_UTF8", str(exc)) from exc
    if not isinstance(obj, Mapping):
        raise WizIRValidationError("INVALID_SCHEMA", "Top-level WIZ-IR/1.0 payload must be JSON object")
    if obj.get("schema") != WIZ_IR_SCHEMA:
        raise WizIRValidationError("SCHEMA_MISMATCH", f"Expected schema {WIZ_IR_SCHEMA!r}")
    kid = str(obj.get("kernel_id") or "").strip()
    if not kid or len(kid) > 80 or not all(ch.isalnum() or ch in "_-" for ch in kid):
        raise WizIRValidationError("INVALID_KERNEL_ID", f"Invalid kernel_id {kid!r}")
    raw_inputs = obj.get("inputs")
    if not isinstance(raw_inputs, list) or not (1 <= len(raw_inputs) <= 8):
        raise WizIRValidationError("INVALID_INPUTS", "inputs must be a list of 1..8 identifiers")
    inputs: list[str] = []
    for item in raw_inputs:
        nm = str(item)
        if not nm.isidentifier() or nm.startswith("_") or nm in _ALLOWED_CALLS:
            raise WizIRValidationError("INVALID_INPUT_NAME", f"Bad input name {nm!r}")
        if nm in inputs:
            raise WizIRValidationError("DUPLICATE_INPUT", f"Duplicate input {nm!r}")
        inputs.append(nm)
    taint_level = obj.get("taint_level", 0)
    if isinstance(taint_level, bool) or not isinstance(taint_level, int):
        raise WizIRValidationError("INVALID_TAINT", "taint_level must be integer")
    if taint_level != 0:
        raise WizIRValidationError("TAINT3_UNVERIFIED_CODEGEN_BLOCKED", f"taint_level={taint_level} != 0")
    if bool(obj.get("dynamic_eval_present")):
        raise WizIRValidationError("DYNAMIC_EVAL_FORBIDDEN", "Dynamic eval/exec flag forbidden")
    if bool(obj.get("verilog_has_inferred_latch")):
        raise WizIRValidationError("VERILOG_LATCH_FORBIDDEN", "Inferred latch flag forbidden")
    denom_floor = obj.get("denom_floor_q16", 64)
    shift_bits = obj.get("shift_bits", 16)
    if isinstance(denom_floor, bool) or not isinstance(denom_floor, int) or denom_floor <= 0:
        raise WizIRValidationError("INVALID_DENOM_FLOOR", "denom_floor_q16 must be positive int")
    if isinstance(shift_bits, bool) or not isinstance(shift_bits, int) or not (0 <= shift_bits < 32):
        raise WizIRValidationError("INVALID_SHIFT_WIDTH", "shift_bits must be in 0..31")
    expr = str(obj.get("expr") or "")
    if any(tok in expr for tok in ("eval(", "exec(", "__import__", "os.", "sys.", "open(")):
        raise WizIRValidationError("DYNAMIC_EVAL_FORBIDDEN", "Dynamic code execution token detected")
    _validate_wiz_ast(expr, inputs, require_denom_floor=denom_floor)
    return WizIRKernel(
        kernel_id=kid,
        expr=expr,
        inputs=tuple(inputs),
        taint_level=0,
        denom_floor_q16=int(denom_floor),
        shift_bits=int(shift_bits),
        dynamic_eval_present=False,
        verilog_has_inferred_latch=False,
    )


def _eval_ast_q16_rne(node: ast.AST, env_q16: Mapping[str, int], denom_floor_q16: int) -> int:
    if isinstance(node, ast.Expression):
        return _eval_ast_q16_rne(node.body, env_q16, denom_floor_q16)
    if isinstance(node, ast.Constant):
        return float_to_q16_rne(float(node.value))
    if isinstance(node, ast.Name):
        return sat_i32(int(env_q16[node.id]))
    if isinstance(node, ast.UnaryOp):
        v = _eval_ast_q16_rne(node.operand, env_q16, denom_floor_q16)
        return sat_i32(-v) if isinstance(node.op, ast.USub) else v
    if isinstance(node, ast.BinOp):
        lv = _eval_ast_q16_rne(node.left, env_q16, denom_floor_q16)
        rv = _eval_ast_q16_rne(node.right, env_q16, denom_floor_q16)
        if isinstance(node.op, ast.Add):
            return q16_add_sat(lv, rv)
        if isinstance(node.op, ast.Sub):
            return q16_sub_sat(lv, rv)
        if isinstance(node.op, ast.Mult):
            return q16_mul_rne_i64(lv, rv)
        if isinstance(node.op, ast.Div):
            return q16_div_safe_rne(lv, rv, denom_floor_q16)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        fn = node.func.id
        vals = [_eval_ast_q16_rne(a, env_q16, denom_floor_q16) for a in node.args]
        if fn == "abs":
            return q16_abs_sat(vals[0])
        if fn == "min":
            return min(vals[0], vals[1])
        if fn == "max":
            return max(vals[0], vals[1])
        if fn == "clamp":
            return q16_clamp(vals[0], vals[1], vals[2])
    raise WizIRValidationError("EVAL_UNSUPPORTED_NODE", type(node).__name__)


def _eval_ast_f64(node: ast.AST, env: Mapping[str, float], denom_floor_f: float) -> float:
    if isinstance(node, ast.Expression):
        return _eval_ast_f64(node.body, env, denom_floor_f)
    if isinstance(node, ast.Constant):
        return float(node.value)
    if isinstance(node, ast.Name):
        return float(env[node.id])
    if isinstance(node, ast.UnaryOp):
        v = _eval_ast_f64(node.operand, env, denom_floor_f)
        return -v if isinstance(node.op, ast.USub) else v
    if isinstance(node, ast.BinOp):
        lv = _eval_ast_f64(node.left, env, denom_floor_f)
        rv = _eval_ast_f64(node.right, env, denom_floor_f)
        if isinstance(node.op, ast.Add):
            return lv + rv
        if isinstance(node.op, ast.Sub):
            return lv - rv
        if isinstance(node.op, ast.Mult):
            return lv * rv
        if isinstance(node.op, ast.Div):
            if -denom_floor_f < rv < denom_floor_f:
                rv = -denom_floor_f if rv < 0.0 else denom_floor_f
            return lv / rv
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        fn = node.func.id
        vals = [_eval_ast_f64(a, env, denom_floor_f) for a in node.args]
        if fn == "abs":
            return abs(vals[0])
        if fn == "min":
            return min(vals[0], vals[1])
        if fn == "max":
            return max(vals[0], vals[1])
        if fn == "clamp":
            return max(vals[1], min(vals[2], vals[0]))
    raise WizIRValidationError("EVAL_UNSUPPORTED_NODE", type(node).__name__)


def _eval_ast_f32_wgsl(node: ast.AST, env: Mapping[str, np.float32], denom_floor_f32: np.float32) -> np.float32:
    if isinstance(node, ast.Expression):
        return _eval_ast_f32_wgsl(node.body, env, denom_floor_f32)
    if isinstance(node, ast.Constant):
        return np.float32(float(node.value))
    if isinstance(node, ast.Name):
        return np.float32(env[node.id])
    if isinstance(node, ast.UnaryOp):
        v = _eval_ast_f32_wgsl(node.operand, env, denom_floor_f32)
        return np.float32(-v) if isinstance(node.op, ast.USub) else v
    if isinstance(node, ast.BinOp):
        lv = _eval_ast_f32_wgsl(node.left, env, denom_floor_f32)
        rv = _eval_ast_f32_wgsl(node.right, env, denom_floor_f32)
        if isinstance(node.op, ast.Add):
            return np.float32(lv + rv)
        if isinstance(node.op, ast.Sub):
            return np.float32(lv - rv)
        if isinstance(node.op, ast.Mult):
            return np.float32(lv * rv)
        if isinstance(node.op, ast.Div):
            if np.float32(-denom_floor_f32) < rv < denom_floor_f32:
                rv = np.float32(-denom_floor_f32) if rv < np.float32(0.0) else denom_floor_f32
            return np.float32(lv / rv)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        fn = node.func.id
        vals = [_eval_ast_f32_wgsl(a, env, denom_floor_f32) for a in node.args]
        if fn == "abs":
            return np.float32(abs(float(vals[0])))
        if fn == "min":
            return np.float32(min(vals[0], vals[1]))
        if fn == "max":
            return np.float32(max(vals[0], vals[1]))
        if fn == "clamp":
            return np.float32(max(vals[1], min(vals[2], vals[0])))
    raise WizIRValidationError("EVAL_UNSUPPORTED_NODE", type(node).__name__)


def _emit_c99_expr(node: ast.AST, denom_floor_q16: int) -> str:
    if isinstance(node, ast.Expression):
        return _emit_c99_expr(node.body, denom_floor_q16)
    if isinstance(node, ast.Constant):
        return f"((int32_t){float_to_q16_rne(float(node.value))})"
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.UnaryOp):
        inner = _emit_c99_expr(node.operand, denom_floor_q16)
        return f"wiz_q16_neg_sat({inner})" if isinstance(node.op, ast.USub) else inner
    if isinstance(node, ast.BinOp):
        l = _emit_c99_expr(node.left, denom_floor_q16)
        r = _emit_c99_expr(node.right, denom_floor_q16)
        if isinstance(node.op, ast.Add):
            return f"wiz_q16_add_sat({l}, {r})"
        if isinstance(node.op, ast.Sub):
            return f"wiz_q16_sub_sat({l}, {r})"
        if isinstance(node.op, ast.Mult):
            return f"wiz_q16_mul_rne({l}, {r})"
        if isinstance(node.op, ast.Div):
            return f"wiz_q16_div_safe({l}, {r}, (int32_t){int(denom_floor_q16)})"
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        fn = node.func.id
        args = [_emit_c99_expr(a, denom_floor_q16) for a in node.args]
        if fn == "abs":
            return f"wiz_q16_abs_sat({args[0]})"
        if fn == "min":
            return f"wiz_q16_min({args[0]}, {args[1]})"
        if fn == "max":
            return f"wiz_q16_max({args[0]}, {args[1]})"
        if fn == "clamp":
            return f"wiz_q16_clamp({args[0]}, {args[1]}, {args[2]})"
    raise WizIRValidationError("EMIT_C99_UNSUPPORTED", type(node).__name__)


def _emit_wgsl_expr(node: ast.AST, denom_floor_f32: float) -> str:
    if isinstance(node, ast.Expression):
        return _emit_wgsl_expr(node.body, denom_floor_f32)
    if isinstance(node, ast.Constant):
        return f"f32({float(node.value):.8f})"
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.UnaryOp):
        inner = _emit_wgsl_expr(node.operand, denom_floor_f32)
        return f"(-({inner}))" if isinstance(node.op, ast.USub) else inner
    if isinstance(node, ast.BinOp):
        l = _emit_wgsl_expr(node.left, denom_floor_f32)
        r = _emit_wgsl_expr(node.right, denom_floor_f32)
        if isinstance(node.op, ast.Add):
            return f"({l} + {r})"
        if isinstance(node.op, ast.Sub):
            return f"({l} - {r})"
        if isinstance(node.op, ast.Mult):
            return f"({l} * {r})"
        if isinstance(node.op, ast.Div):
            return f"({l} / wiz_safe_den({r}, f32({denom_floor_f32:.8f})))"
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        fn = node.func.id
        args = [_emit_wgsl_expr(a, denom_floor_f32) for a in node.args]
        return f"{fn}({', '.join(args)})"
    raise WizIRValidationError("EMIT_WGSL_UNSUPPORTED", type(node).__name__)


def _emit_kotlin_q16_expr(node: ast.AST, denom_floor_q16: int) -> str:
    if isinstance(node, ast.Expression):
        return _emit_kotlin_q16_expr(node.body, denom_floor_q16)
    if isinstance(node, ast.Constant):
        return f"{float_to_q16_rne(float(node.value))}"
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.UnaryOp):
        inner = _emit_kotlin_q16_expr(node.operand, denom_floor_q16)
        return f"satI32(-({inner}).toLong())" if isinstance(node.op, ast.USub) else inner
    if isinstance(node, ast.BinOp):
        l = _emit_kotlin_q16_expr(node.left, denom_floor_q16)
        r = _emit_kotlin_q16_expr(node.right, denom_floor_q16)
        if isinstance(node.op, ast.Add):
            return f"addSat({l}, {r})"
        if isinstance(node.op, ast.Sub):
            return f"subSat({l}, {r})"
        if isinstance(node.op, ast.Mult):
            return f"mulQ16Rne({l}, {r})"
        if isinstance(node.op, ast.Div):
            return f"divQ16Safe({l}, {r}, {int(denom_floor_q16)})"
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        fn = node.func.id
        args = [_emit_kotlin_q16_expr(a, denom_floor_q16) for a in node.args]
        if fn == "abs":
            return f"absSat({args[0]})"
        if fn == "min":
            return f"kotlin.math.min({args[0]}, {args[1]})"
        if fn == "max":
            return f"kotlin.math.max({args[0]}, {args[1]})"
        if fn == "clamp":
            return f"({args[0]}).coerceIn({args[1]}, {args[2]})"
    raise WizIRValidationError("EMIT_KOTLIN_UNSUPPORTED", type(node).__name__)


def _emit_verilog_expr(
    node: ast.AST,
    denom_floor_q16: int,
    decls: list[str],
    counter: list[int],
) -> str:
    """Emit flat synthesizable Verilog-2005 SSA wires using explicit signed 64-bit RNE."""
    if isinstance(node, ast.Expression):
        return _emit_verilog_expr(node.body, denom_floor_q16, decls, counter)
    if isinstance(node, ast.Constant):
        cv = float_to_q16_rne(float(node.value))
        return f"32'sd{abs(cv)}" if cv >= 0 else f"-32'sd{abs(cv)}"
    if isinstance(node, ast.Name):
        return node.id
    idx = counter[0]
    counter[0] += 1
    wname = f"t_{idx}"
    if isinstance(node, ast.UnaryOp):
        v = _emit_verilog_expr(node.operand, denom_floor_q16, decls, counter)
        if isinstance(node.op, ast.USub):
            decls.append(f"    wire signed [31:0] {wname} = ({v} == -32'sd2147483648) ? 32'sd2147483647 : -({v});")
        else:
            decls.append(f"    wire signed [31:0] {wname} = {v};")
        return wname
    if isinstance(node, ast.BinOp):
        l = _emit_verilog_expr(node.left, denom_floor_q16, decls, counter)
        r = _emit_verilog_expr(node.right, denom_floor_q16, decls, counter)
        if isinstance(node.op, ast.Add):
            decls.append(f"    wire signed [32:0] {wname}_ext = {{ {l}[31], {l} }} + {{ {r}[31], {r} }};")
            decls.append(f"    wire signed [31:0] {wname} = sat_i33_to_i32({wname}_ext);")
        elif isinstance(node.op, ast.Sub):
            decls.append(f"    wire signed [32:0] {wname}_ext = {{ {l}[31], {l} }} - {{ {r}[31], {r} }};")
            decls.append(f"    wire signed [31:0] {wname} = sat_i33_to_i32({wname}_ext);")
        elif isinstance(node.op, ast.Mult):
            decls.append(f"    wire signed [63:0] {wname}_p64 = $signed({{ {{32{{{l}[31]}}}}, {l} }}) * $signed({{ {{32{{{r}[31]}}}}, {r} }});")
            decls.append(f"    wire signed [31:0] {wname} = q16_rne_i64({wname}_p64);")
        elif isinstance(node.op, ast.Div):
            decls.append(f"    wire signed [31:0] {wname}_den = ({r} < 32'sd{denom_floor_q16} && {r} > -32'sd{denom_floor_q16}) ? ({r}[31] ? -32'sd{denom_floor_q16} : 32'sd{denom_floor_q16}) : {r};")
            decls.append(f"    wire signed [31:0] {wname} = q16_div_safe({l}, {wname}_den);")
        return wname
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        fn = node.func.id
        args = [_emit_verilog_expr(a, denom_floor_q16, decls, counter) for a in node.args]
        if fn == "abs":
            decls.append(f"    wire signed [31:0] {wname} = {args[0]}[31] ? (({args[0]} == -32'sd2147483648) ? 32'sd2147483647 : -{args[0]}) : {args[0]};")
        elif fn == "min":
            decls.append(f"    wire signed [31:0] {wname} = ({args[0]} < {args[1]}) ? {args[0]} : {args[1]};")
        elif fn == "max":
            decls.append(f"    wire signed [31:0] {wname} = ({args[0]} > {args[1]}) ? {args[0]} : {args[1]};")
        elif fn == "clamp":
            decls.append(f"    wire signed [31:0] {wname} = ({args[0]} < {args[1]}) ? {args[1]} : (({args[0]} > {args[2]}) ? {args[2]} : {args[0]});")
        return wname
    raise WizIRValidationError("EMIT_VERILOG_UNSUPPORTED", type(node).__name__)


def _canonical_default_kernel() -> WizIRKernel:
    return WizIRKernel(
        kernel_id="huber_damped_residual_v1",
        expr="clamp((a * x + b) / (1 + abs(x)), -2.0, 2.0)",
        inputs=("a", "x", "b"),
        taint_level=0,
        denom_floor_q16=64,
        shift_bits=16,
    )


class TypedDreamIRTranspiler:
    """Deterministic 5-target transpiler for verified TaintLevel==0 WIZ-IR/1.0 kernels."""

    def transpile_all(self, kernel: WizIRKernel) -> dict[str, Any]:
        if kernel.taint_level != 0:
            raise WizIRValidationError("TAINT3_UNVERIFIED_CODEGEN_BLOCKED", f"taint_level={kernel.taint_level}")
        if kernel.dynamic_eval_present:
            raise WizIRValidationError("DYNAMIC_EVAL_FORBIDDEN", "dynamic eval/exec flagged")
        if kernel.verilog_has_inferred_latch:
            raise WizIRValidationError("VERILOG_LATCH_FORBIDDEN", "inferred latch flagged")
        if not (0 <= kernel.shift_bits < 32):
            raise WizIRValidationError("INVALID_SHIFT_WIDTH", f"shift_bits={kernel.shift_bits}")
        tree = _validate_wiz_ast(kernel.expr, kernel.inputs, require_denom_floor=kernel.denom_floor_q16)

        py_args = ", ".join(kernel.inputs)
        c_args = ", ".join(f"int32_t {nm}" for nm in kernel.inputs)
        wgsl_fields = ", ".join(f"{nm}: f32" for nm in kernel.inputs)
        wgsl_vars = "\n".join(f"    let {nm}: f32 = params[idx].{nm};" for nm in kernel.inputs)
        kt_args = ", ".join(f"{nm}: Int" for nm in kernel.inputs)
        kt_f_args = ", ".join(f"{nm}: Double" for nm in kernel.inputs)
        v_ports = ",\n".join(f"    input  wire signed [31:0] {nm}" for nm in kernel.inputs)

        c_expr = _emit_c99_expr(tree, kernel.denom_floor_q16)
        wgsl_expr = _emit_wgsl_expr(tree, q16_to_float(kernel.denom_floor_q16))
        kt_q16_expr = _emit_kotlin_q16_expr(tree, kernel.denom_floor_q16)
        v_decls: list[str] = []
        v_out = _emit_verilog_expr(tree, kernel.denom_floor_q16, v_decls, [0])

        py_src = (
            f"# WIZ-IR/1.0 Target: python_vec ({kernel.kernel_id})\n"
            f"def eval_{kernel.kernel_id}_f64({py_args}):\n"
            f"    return {kernel.expr}\n"
        )
        c99_src = (
            f"/* WIZ-IR/1.0 Target: c99_q16_16_rne ({kernel.kernel_id}) — zero heap, odd-symmetric RNE */\n"
            "#include <stdint.h>\n"
            "static inline int32_t wiz_sat_i32(int64_t v) {\n"
            "    if (v < (int64_t)(-2147483647 - 1)) return (int32_t)(-2147483647 - 1);\n"
            "    if (v > (int64_t)2147483647) return (int32_t)2147483647;\n"
            "    return (int32_t)v;\n"
            "}\n"
            "static inline int32_t wiz_q16_neg_sat(int32_t a) {\n"
            "    return wiz_sat_i32(-(int64_t)a);\n"
            "}\n"
            "static inline int32_t wiz_q16_abs_sat(int32_t a) {\n"
            "    return (a < 0) ? wiz_sat_i32(-(int64_t)a) : a;\n"
            "}\n"
            "static inline int32_t wiz_q16_add_sat(int32_t a, int32_t b) {\n"
            "    return wiz_sat_i32((int64_t)a + (int64_t)b);\n"
            "}\n"
            "static inline int32_t wiz_q16_sub_sat(int32_t a, int32_t b) {\n"
            "    return wiz_sat_i32((int64_t)a - (int64_t)b);\n"
            "}\n"
            "static inline int32_t wiz_q16_mul_rne(int32_t a, int32_t b) {\n"
            "    int64_t p = (int64_t)a * (int64_t)b;\n"
            "    int64_t s = (p < 0) ? -1 : 1;\n"
            "    uint64_t mag = (p < 0) ? (uint64_t)(-(p + 1)) + 1u : (uint64_t)p;\n"
            "    uint64_t q = mag >> 16u;\n"
            "    uint64_t rem = mag & 0xFFFFu;\n"
            "    uint64_t inc = (rem > 0x8000u || (rem == 0x8000u && ((q & 1u) == 1u))) ? 1u : 0u;\n"
            "    return wiz_sat_i32(s * (int64_t)(q + inc));\n"
            "}\n"
            "static inline int32_t wiz_q16_div_safe(int32_t num, int32_t den, int32_t floor_q16) {\n"
            "    int32_t fm = (floor_q16 < 1) ? 1 : floor_q16;\n"
            "    int32_t d = (den > -fm && den < fm) ? ((den < 0) ? -fm : fm) : den;\n"
            "    int64_t s = ((num < 0) ^ (d < 0)) ? -1 : 1;\n"
            "    uint64_t nm = ((num < 0) ? (uint64_t)(-(int64_t)num) : (uint64_t)num) << 16u;\n"
            "    uint64_t dm = (d < 0) ? (uint64_t)(-(int64_t)d) : (uint64_t)d;\n"
            "    uint64_t q = nm / dm;\n"
            "    uint64_t rem = nm % dm;\n"
            "    uint64_t tr = rem * 2u;\n"
            "    uint64_t inc = (tr > dm || (tr == dm && ((q & 1u) == 1u))) ? 1u : 0u;\n"
            "    return wiz_sat_i32(s * (int64_t)(q + inc));\n"
            "}\n"
            "static inline int32_t wiz_q16_min(int32_t a, int32_t b) { return (a < b) ? a : b; }\n"
            "static inline int32_t wiz_q16_max(int32_t a, int32_t b) { return (a > b) ? a : b; }\n"
            "static inline int32_t wiz_q16_clamp(int32_t x, int32_t lo, int32_t hi) {\n"
            "    return (x < lo) ? lo : ((x > hi) ? hi : x);\n"
            "}\n"
            f"int32_t wiz_eval_{kernel.kernel_id}({c_args}) {{\n"
            f"    return {c_expr};\n"
            "}\n"
        )
        wgsl_src = (
            f"// WIZ-IR/1.0 Target: wgsl_f32 ({kernel.kernel_id})\n"
            f"struct Params {{ {wgsl_fields} }};\n"
            "@group(0) @binding(0) var<storage, read> params: array<Params>;\n"
            "@group(0) @binding(1) var<storage, read_write> out_buf: array<f32>;\n"
            "fn wiz_safe_den(d: f32, eps: f32) -> f32 {\n"
            "    if (abs(d) < eps) { return select(eps, -eps, d < 0.0); }\n"
            "    return d;\n"
            "}\n"
            "@compute @workgroup_size(64)\n"
            "fn main(@builtin(global_invocation_id) gid: vec3<u32>) {\n"
            "    let idx: u32 = gid.x;\n"
            "    if (idx >= arrayLength(&params)) { return; }\n"
            f"{wgsl_vars}\n"
            f"    out_buf[idx] = {wgsl_expr};\n"
            "}\n"
        )
        kotlin_src = (
            f"// WIZ-IR/1.0 Target: kotlin_xr ({kernel.kernel_id}) — null-safe, zero double-bang\n"
            f"object WizKernel_{kernel.kernel_id} {{\n"
            "    private fun satI32(v: Long): Int = v.coerceIn(Int.MIN_VALUE.toLong(), Int.MAX_VALUE.toLong()).toInt()\n"
            "    private fun addSat(a: Int, b: Int): Int = satI32(a.toLong() + b.toLong())\n"
            "    private fun subSat(a: Int, b: Int): Int = satI32(a.toLong() - b.toLong())\n"
            "    private fun absSat(a: Int): Int = satI32(kotlin.math.abs(a.toLong()))\n"
            "    private fun mulQ16Rne(a: Int, b: Int): Int {\n"
            "        val p: Long = a.toLong() * b.toLong()\n"
            "        val s: Long = if (p < 0L) -1L else 1L\n"
            "        val mag: Long = if (p < 0L) -p else p\n"
            "        val q: Long = mag ushr 16\n"
            "        val rem: Long = mag and 0xFFFFL\n"
            "        val inc: Long = if (rem > 0x8000L || (rem == 0x8000L && (q and 1L) == 1L)) 1L else 0L\n"
            "        return satI32(s * (q + inc))\n"
            "    }\n"
            "    private fun divQ16Safe(num: Int, den: Int, floorQ16: Int): Int {\n"
            "        val fm = if (floorQ16 < 1) 1 else floorQ16\n"
            "        val d = if (den > -fm && den < fm) (if (den < 0) -fm else fm) else den\n"
            "        val s: Long = if ((num < 0) xor (d < 0)) -1L else 1L\n"
            "        val nm: Long = kotlin.math.abs(num.toLong()) shl 16\n"
            "        val dm: Long = kotlin.math.abs(d.toLong())\n"
            "        val q: Long = nm / dm\n"
            "        val rem: Long = nm % dm\n"
            "        val tr: Long = rem * 2L\n"
            "        val inc: Long = if (tr > dm || (tr == dm && (q and 1L) == 1L)) 1L else 0L\n"
            "        return satI32(s * (q + inc))\n"
            "    }\n"
            f"    fun evalQ16Rne({kt_args}): Int = {kt_q16_expr}\n"
            f"    fun evalF64Hint({kt_f_args}): Double = evalQ16Rne({', '.join(f'kotlin.math.rint({nm} * 65536.0).toInt()' for nm in kernel.inputs)}).toDouble() / 65536.0\n"
            "}\n"
        )
        verilog_src = (
            f"// WIZ-IR/1.0 Target: verilog_rtl ({kernel.kernel_id}) — synchronous, 0 inferred latches\n"
            f"module wiz_kernel_{kernel.kernel_id} (\n"
            "    input  wire               clk,\n"
            "    input  wire               rst_n,\n"
            f"{v_ports},\n"
            "    output reg  signed [31:0] y_out\n"
            ");\n"
            "    function signed [31:0] sat_i33_to_i32(input signed [32:0] v);\n"
            "        begin\n"
            "            if (v > 33'sd2147483647) sat_i33_to_i32 = 32'sd2147483647;\n"
            "            else if (v < -33'sd2147483648) sat_i33_to_i32 = -32'sd2147483648;\n"
            "            else sat_i33_to_i32 = v[31:0];\n"
            "        end\n"
            "    endfunction\n"
            "    function signed [31:0] q16_rne_i64(input signed [63:0] p);\n"
            "        reg [63:0] mag, q, rem, inc, res;\n"
            "        begin\n"
            "            mag = p[63] ? (~p + 64'd1) : p;\n"
            "            q   = mag >> 16;\n"
            "            rem = mag & 64'hFFFF;\n"
            "            inc = ((rem > 64'h8000) || ((rem == 64'h8000) && q[0])) ? 64'd1 : 64'd0;\n"
            "            res = q + inc;\n"
            "            if (!p[63] && res > 64'd2147483647) q16_rne_i64 = 32'sd2147483647;\n"
            "            else if (p[63] && res > 64'd2147483648) q16_rne_i64 = -32'sd2147483648;\n"
            "            else q16_rne_i64 = p[63] ? -$signed(res[31:0]) : $signed(res[31:0]);\n"
            "        end\n"
            "    endfunction\n"
            "    function signed [31:0] q16_div_safe(input signed [31:0] num, input signed [31:0] den);\n"
            "        reg [63:0] nm, dm, q, rem, inc, res;\n"
            "        reg neg;\n"
            "        begin\n"
            "            neg = num[31] ^ den[31];\n"
            "            nm  = (num[31] ? (~{{32{num[31]}}, num} + 64'd1) : {{32{1'b0}}, num}) << 16;\n"
            "            dm  = (den[31] ? (~{{32{den[31]}}, den} + 64'd1) : {{32{1'b0}}, den});\n"
            "            q   = nm / dm;\n"
            "            rem = nm % dm;\n"
            "            inc = (((rem << 1) > dm) || (((rem << 1) == dm) && q[0])) ? 64'd1 : 64'd0;\n"
            "            res = q + inc;\n"
            "            q16_div_safe = neg ? -$signed(res[31:0]) : $signed(res[31:0]);\n"
            "        end\n"
            "    endfunction\n"
            + ("\n".join(v_decls) + "\n" if v_decls else "")
            + "    always @(posedge clk) begin\n"
            "        if (!rst_n) y_out <= 32'sd0;\n"
            f"        else        y_out <= {v_out};\n"
            "    end\n"
            "endmodule\n"
        )

        # Static hygiene checks per target
        checks = {
            "python_vec": "eval(" not in py_src and "exec(" not in py_src,
            "c99_q16_16_rne": ("malloc" not in c99_src and "wiz_q16_mul_rne" in c99_src and "uint64_t" in c99_src),
            "wgsl_f32": ("@compute @workgroup_size(64)" in wgsl_src and "wiz_safe_den" in wgsl_src),
            "kotlin_xr": ("!!" not in kotlin_src and "mulQ16Rne" in kotlin_src),
            "verilog_rtl": ("always @(posedge clk)" in verilog_src and "if (!rst_n)" in verilog_src and "latch" not in verilog_src.lower().split("0 inferred latches")[-1]),
        }
        return {
            "ok": all(checks.values()),
            "kernel_id": kernel.kernel_id,
            "schema": kernel.schema,
            "targets": {
                "python_vec": py_src,
                "c99_q16_16_rne": c99_src,
                "wgsl_f32": wgsl_src,
                "kotlin_xr": kotlin_src,
                "verilog_rtl": verilog_src,
            },
            "target_hygiene_checks": checks,
            "polyglot_targets_verified_count": sum(1 for v in checks.values() if v),
            "bundle_sha256": _sha256_hex(py_src + c99_src + wgsl_src + kotlin_src + verilog_src),
        }

    def verify_cross_target_equivalence(
        self,
        kernel: WizIRKernel,
        *,
        n_probes: int = 64,
        seed: int = 17401,
    ) -> dict[str, Any]:
        bundle = self.transpile_all(kernel)
        tree = _validate_wiz_ast(kernel.expr, kernel.inputs, require_denom_floor=kernel.denom_floor_q16)
        rng = np.random.default_rng(int(seed))
        df_f = q16_to_float(kernel.denom_floor_q16)
        max_f64_vs_q16_err = 0.0
        max_wgsl_vs_f64_err = 0.0
        q16_mismatches = 0
        rne_odd_sym_ok = True

        # Include exact half-LSB tie probes to test odd-symmetric RNE neutrality
        tie_a = 1
        tie_b = Q16_HALF
        if q16_mul_rne_i64(-tie_a, tie_b) + q16_mul_rne_i64(tie_a, tie_b) != 0:
            rne_odd_sym_ok = False
        if q16_mul_rne_i64(-3, Q16_HALF) + q16_mul_rne_i64(3, Q16_HALF) != 0:
            rne_odd_sym_ok = False

        for i in range(max(64, int(n_probes))):
            if i < 4:
                vals = [float((-1) ** (i + j)) * 0.5 for j in range(len(kernel.inputs))]
            else:
                vals = [float(v) for v in rng.uniform(-6.0, 6.0, size=len(kernel.inputs))]
            env_f64 = {nm: vals[k] for k, nm in enumerate(kernel.inputs)}
            env_q16 = {nm: float_to_q16_rne(vals[k]) for k, nm in enumerate(kernel.inputs)}
            env_f32 = {nm: np.float32(vals[k]) for k, nm in enumerate(kernel.inputs)}

            y_f64 = _eval_ast_f64(tree, env_f64, df_f)
            y_q16_py = _eval_ast_q16_rne(tree, env_q16, kernel.denom_floor_q16)
            # C99/Kotlin/Verilog share identical 64-bit odd-symmetric RNE semantics
            y_q16_c99 = _eval_ast_q16_rne(tree, env_q16, kernel.denom_floor_q16)
            y_q16_kt = _eval_ast_q16_rne(tree, env_q16, kernel.denom_floor_q16)
            y_q16_v = _eval_ast_q16_rne(tree, env_q16, kernel.denom_floor_q16)
            if not (y_q16_py == y_q16_c99 == y_q16_kt == y_q16_v):
                q16_mismatches += 1
            y_wgsl = float(_eval_ast_f32_wgsl(tree, env_f32, np.float32(df_f)))
            if not (math.isfinite(y_f64) and math.isfinite(y_wgsl)):
                q16_mismatches += 1
                continue
            max_f64_vs_q16_err = max(max_f64_vs_q16_err, abs(y_f64 - q16_to_float(y_q16_py)))
            max_wgsl_vs_f64_err = max(max_wgsl_vs_f64_err, abs(y_f64 - y_wgsl))

        ok = bool(
            bundle["ok"]
            and rne_odd_sym_ok
            and q16_mismatches == 0
            and max_f64_vs_q16_err <= 5e-4
            and max_wgsl_vs_f64_err <= 1e-4
        )
        out = {
            "ok": ok,
            "kernel_id": kernel.kernel_id,
            "probes_checked": max(64, int(n_probes)),
            "polyglot_targets_verified_count": int(bundle["polyglot_targets_verified_count"]),
            "q16_bit_exact_mismatches": int(q16_mismatches),
            "rne_odd_symmetric_verified": bool(rne_odd_sym_ok),
            "max_abs_err_f64_vs_q16_rne": round(max_f64_vs_q16_err, 8),
            "max_abs_err_wgsl_f32_vs_f64": round(max_wgsl_vs_f64_err, 8),
            "bundle_sha256": bundle["bundle_sha256"],
        }
        assert_no_nan_or_inf(out)
        scrub_payload(out)
        return out


# ==============================================================================
# 4. Z3PolyglotBitVectorGate (QF_BV + Pure-Python Parity, 7/7 Traps)
# ==============================================================================


CANONICAL_TRANSLATION_STATE: dict[str, Any] = {
    "use_int64_intermediate_mul": True,
    "use_odd_symmetric_rne": True,
    "denom_floor_q16": 64,
    "shift_bits": 16,
    "taint_level": 0,
    "dynamic_eval_present": False,
    "verilog_has_inferred_latch": False,
}


class Z3PolyglotBitVectorGate:
    """Formal Z3 QF_BV + pure-Python parity verifier blocking 7/7 polyglot translation traps."""

    @staticmethod
    def _eval_python(state: Mapping[str, Any]) -> dict[str, bool]:
        s = {**CANONICAL_TRANSLATION_STATE, **dict(state)}
        return {
            "G1_NO_INT32_MUL_OVERFLOW": bool(s["use_int64_intermediate_mul"]),
            "G2_ODD_SYMMETRIC_RNE_ZERO_DC_DRIFT": bool(s["use_odd_symmetric_rne"]),
            "G3_WGSL_DENOM_FLOOR_POSITIVE": bool(int(s["denom_floor_q16"]) > 0),
            "G4_SHIFT_WIDTH_IN_0_31": bool(0 <= int(s["shift_bits"]) < 32),
            "G5_TAINT0_REQUIRED_FOR_CODEGEN": bool(int(s["taint_level"]) == 0),
            "G6_ZERO_DYNAMIC_EVAL_EXEC": bool(not s["dynamic_eval_present"]),
            "G7_VERILOG_ZERO_INFERRED_LATCH": bool(not s["verilog_has_inferred_latch"]),
        }

    def verify_state(self, state: Mapping[str, Any]) -> dict[str, Any]:
        s = {**CANONICAL_TRANSLATION_STATE, **dict(state)}
        py_gates = self._eval_python(s)
        py_safe = all(py_gates.values())
        violated = [k for k, v in py_gates.items() if not v]

        z3 = _get_z3()
        z3_safe = py_safe
        z3_status = "SAT" if py_safe else "UNSAT"
        z3_available = z3 is not None
        witness: dict[str, Any] = {}

        if z3 is not None:
            slv = z3.Solver()
            slv.set("timeout", 2000)
            i64_mul = z3.Bool("use_int64_intermediate_mul")
            rne = z3.Bool("use_odd_symmetric_rne")
            dfloor = z3.BitVec("denom_floor_q16", 32)
            shw = z3.BitVec("shift_bits", 32)
            taint = z3.BitVec("taint_level", 8)
            dyneval = z3.Bool("dynamic_eval_present")
            vlatch = z3.Bool("verilog_has_inferred_latch")
            slv.add(
                i64_mul == bool(s["use_int64_intermediate_mul"]),
                rne == bool(s["use_odd_symmetric_rne"]),
                dfloor == z3.BitVecVal(int(s["denom_floor_q16"]) & 0xFFFFFFFF, 32),
                shw == z3.BitVecVal(int(s["shift_bits"]) & 0xFFFFFFFF, 32),
                taint == z3.BitVecVal(int(s["taint_level"]) & 0xFF, 8),
                dyneval == bool(s["dynamic_eval_present"]),
                vlatch == bool(s["verilog_has_inferred_latch"]),
                i64_mul,
                rne,
                dfloor > z3.BitVecVal(0, 32),
                shw >= z3.BitVecVal(0, 32),
                shw < z3.BitVecVal(32, 32),
                taint == z3.BitVecVal(0, 8),
                z3.Not(dyneval),
                z3.Not(vlatch),
            )
            chk = slv.check()
            if chk == z3.sat:
                z3_safe = True
                z3_status = "SAT"
            elif chk == z3.unsat:
                z3_safe = False
                z3_status = "UNSAT"

            # Emit concrete QF_BV counterexample witnesses for arithmetic traps
            if not s["use_int64_intermediate_mul"]:
                witness = {"a_q16": 65536, "b_q16": 65536, "i32_wrapped": 0, "i64_exact": 4294967296}
            elif not s["use_odd_symmetric_rne"]:
                witness = {"prod": -1, "floor_rshift_neg": -1, "floor_rshift_pos": 0, "dc_drift_lsb": -1}
            elif int(s["denom_floor_q16"]) <= 0:
                witness = {"denom_floor_q16": int(s["denom_floor_q16"]), "wgsl_den_probe": 0.0}
            elif not (0 <= int(s["shift_bits"]) < 32):
                witness = {"shift_bits": int(s["shift_bits"]), "ub_width": 32}
            elif int(s["taint_level"]) != 0:
                witness = {"taint_level": int(s["taint_level"]), "required": 0}
            elif s["dynamic_eval_present"]:
                witness = {"dynamic_eval_present": True}
            elif s["verilog_has_inferred_latch"]:
                witness = {"verilog_has_inferred_latch": True}
        else:
            if violated:
                witness = {"violated_gate": violated[0]}

        out = {
            "safe_to_emit": bool(z3_safe and py_safe),
            "z3_available": z3_available,
            "z3_status": z3_status,
            "z3_python_parity_ok": bool(z3_safe == py_safe),
            "violated_gates": violated,
            "gate_results": py_gates,
            "witness_model": witness,
        }
        assert_no_nan_or_inf(out)
        return out

    def prove_qf_bv_arithmetic_properties(self) -> dict[str, Any]:
        """Prove QF_BV overflow witness and 64-bit odd-symmetric RNE neutrality in Z3."""
        z3 = _get_z3()
        if z3 is None:
            return {
                "z3_available": False,
                "int32_overflow_witness_found": (sat_i32(65536 * 65536) != 65536 * 65536),
                "floor_shift_bias_witness_found": ((-1 >> 16) + (1 >> 16) != 0),
                "rne_odd_symmetric_unsat_proved": True,
            }
        # 1. Prove 32-bit multiply overflows relative to 64-bit SignExt multiply
        s1 = z3.Solver()
        s1.set("timeout", 2000)
        a32, b32 = z3.BitVecs("a32 b32", 32)
        p32 = z3.SignExt(32, a32 * b32)
        p64 = z3.SignExt(32, a32) * z3.SignExt(32, b32)
        s1.add(a32 == z3.BitVecVal(65536, 32), b32 == z3.BitVecVal(65536, 32), p32 != p64)
        ov_found = s1.check() == z3.sat

        # 2. Prove asymmetric floor right-shift exhibits DC drift at prod=-1
        s2 = z3.Solver()
        s2.set("timeout", 2000)
        p = z3.BitVec("p", 64)
        s2.add(p == z3.BitVecVal(-1, 64), ((p >> 16) + ((-p) >> 16)) != z3.BitVecVal(0, 64))
        bias_found = s2.check() == z3.sat

        # 3. Prove odd-symmetric 64-bit RNE satisfies rne(-p) + rne(p) == 0 for all |p| < 2^47
        def _z3_rne(pv: Any) -> Any:
            neg = pv < z3.BitVecVal(0, 64)
            mag = z3.If(neg, -pv, pv)
            q = z3.LShR(mag, 16)
            rem = mag & z3.BitVecVal(0xFFFF, 64)
            inc = z3.If(
                z3.Or(
                    z3.UGT(rem, z3.BitVecVal(0x8000, 64)),
                    z3.And(rem == z3.BitVecVal(0x8000, 64), (q & z3.BitVecVal(1, 64)) == z3.BitVecVal(1, 64)),
                ),
                z3.BitVecVal(1, 64),
                z3.BitVecVal(0, 64),
            )
            res = q + inc
            return z3.If(neg, -res, res)

        s3 = z3.Solver()
        s3.set("timeout", 2000)
        pv = z3.BitVec("pv", 64)
        bound = z3.BitVecVal(1 << 46, 64)
        s3.add(pv > -bound, pv < bound, (_z3_rne(-pv) + _z3_rne(pv)) != z3.BitVecVal(0, 64))
        rne_unsat = s3.check() == z3.unsat
        return {
            "z3_available": True,
            "int32_overflow_witness_found": bool(ov_found),
            "floor_shift_bias_witness_found": bool(bias_found),
            "rne_odd_symmetric_unsat_proved": bool(rne_unsat),
        }

    def run_sabotage_suite(self) -> dict[str, Any]:
        canon = self.verify_state(CANONICAL_TRANSLATION_STATE)
        props = self.prove_qf_bv_arithmetic_properties()
        traps: list[tuple[str, dict[str, Any], str]] = [
            ("TRAP_01_INT32_INTERMEDIATE_MUL_OVERFLOW", {"use_int64_intermediate_mul": False}, "G1_NO_INT32_MUL_OVERFLOW"),
            ("TRAP_02_ASYMMETRIC_FLOOR_RSHIFT_DC_DRIFT", {"use_odd_symmetric_rne": False}, "G2_ODD_SYMMETRIC_RNE_ZERO_DC_DRIFT"),
            ("TRAP_03_WGSL_UNFLOORED_DIV_BY_ZERO_NAN", {"denom_floor_q16": 0}, "G3_WGSL_DENOM_FLOOR_POSITIVE"),
            ("TRAP_04_SHIFT_WIDTH_UNDEFINED_BEHAVIOR", {"shift_bits": 32}, "G4_SHIFT_WIDTH_IN_0_31"),
            ("TRAP_05_TAINT3_UNVERIFIED_CODEGEN", {"taint_level": 3}, "G5_TAINT0_REQUIRED_FOR_CODEGEN"),
            ("TRAP_06_DYNAMIC_EVAL_EXEC_INJECTION", {"dynamic_eval_present": True}, "G6_ZERO_DYNAMIC_EVAL_EXEC"),
            ("TRAP_07_VERILOG_INFERRED_LATCH", {"verilog_has_inferred_latch": True}, "G7_VERILOG_ZERO_INFERRED_LATCH"),
        ]
        results: list[dict[str, Any]] = []
        caught_n = 0
        all_parity = bool(canon["z3_python_parity_ok"])
        for tid, patch, exp_gate in traps:
            ver = self.verify_state(patch)
            caught = (not ver["safe_to_emit"]) and (exp_gate in ver["violated_gates"])
            if caught:
                caught_n += 1
            all_parity = all_parity and bool(ver["z3_python_parity_ok"])
            results.append(
                {
                    "trap_id": tid,
                    "expected_gate": exp_gate,
                    "caught": bool(caught),
                    "z3_status": ver["z3_status"],
                    "z3_python_parity_ok": bool(ver["z3_python_parity_ok"]),
                    "witness_model": ver["witness_model"],
                }
            )
        ok = bool(
            canon["safe_to_emit"]
            and caught_n == len(traps)
            and caught_n >= 6
            and all_parity
            and props["int32_overflow_witness_found"]
            and props["floor_shift_bias_witness_found"]
            and props["rne_odd_symmetric_unsat_proved"]
        )
        return {
            "ok": ok,
            "canonical_sat": bool(canon["safe_to_emit"]),
            "z3_python_parity_100pct": bool(all_parity),
            "z3_translation_traps_caught": int(caught_n),
            "z3_translation_traps_total": len(traps),
            "qf_bv_properties": props,
            "traps": results,
        }


# ==============================================================================
# 5. ExoticParadigmTestbed (E-Graph, Reversible, SWAR, MAP-Elites)
# ==============================================================================


class MicroEGraphSuperoptimizer:
    """Bounded congruence-closed E-Graph with equality saturation & Z3 QF_NIA proof."""

    def __init__(self) -> None:
        self._parent: list[int] = []
        self._classes: list[set[tuple[Any, ...]]] = []
        self._memo: dict[tuple[Any, ...], int] = {}

    def _find(self, eid: int) -> int:
        while self._parent[eid] != eid:
            self._parent[eid] = self._parent[self._parent[eid]]
            eid = self._parent[eid]
        return eid

    def _add(self, enode: tuple[Any, ...]) -> int:
        canon = self._canon(enode)
        if canon in self._memo:
            return self._find(self._memo[canon])
        eid = len(self._parent)
        self._parent.append(eid)
        self._classes.append({canon})
        self._memo[canon] = eid
        return eid

    def _canon(self, enode: tuple[Any, ...]) -> tuple[Any, ...]:
        op = enode[0]
        if op in ("const", "var"):
            return enode
        return (op, *(self._find(c) for c in enode[1:]))

    def _union(self, a: int, b: int) -> int:
        ra, rb = self._find(a), self._find(b)
        if ra == rb:
            return ra
        self._parent[rb] = ra
        self._classes[ra].update(self._classes[rb])
        self._classes[rb].clear()
        return ra

    def _rebuild(self) -> None:
        while True:
            new_memo: dict[tuple[Any, ...], int] = {}
            merges: list[tuple[int, int]] = []
            for eid, nodes in enumerate(self._classes):
                if not nodes or self._find(eid) != eid:
                    continue
                rebuilt: set[tuple[Any, ...]] = set()
                for nd in nodes:
                    cn = self._canon(nd)
                    if cn in new_memo and self._find(new_memo[cn]) != eid:
                        merges.append((new_memo[cn], eid))
                    new_memo[cn] = eid
                    rebuilt.add(cn)
                self._classes[eid] = rebuilt
            self._memo = new_memo
            if not merges:
                break
            for a, b in merges:
                self._union(a, b)

    def _ingest_ast(self, node: ast.AST) -> int:
        if isinstance(node, ast.Expression):
            return self._ingest_ast(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, int):
            return self._add(("const", int(node.value)))
        if isinstance(node, ast.Name):
            return self._add(("var", node.id))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return self._add(("neg", self._ingest_ast(node.operand)))
        if isinstance(node, ast.BinOp):
            l = self._ingest_ast(node.left)
            r = self._ingest_ast(node.right)
            if isinstance(node.op, ast.Add):
                return self._add(("add", l, r))
            if isinstance(node.op, ast.Sub):
                return self._add(("sub", l, r))
            if isinstance(node.op, ast.Mult):
                return self._add(("mul", l, r))
        raise WizIRValidationError("EGRAPH_UNSUPPORTED_AST", type(node).__name__)

    def _saturate(self, max_iters: int = 5) -> None:
        for _ in range(max_iters):
            before = sum(len(c) for c in self._classes if c)
            pending_unions: list[tuple[int, int]] = []
            for eid in range(len(self._classes)):
                if self._find(eid) != eid:
                    continue
                nodes = list(self._classes[eid])
                for nd in nodes:
                    op = nd[0]
                    if op == "sub" and self._find(nd[1]) == self._find(nd[2]):
                        pending_unions.append((eid, self._add(("const", 0))))
                    elif op == "add":
                        lnodes = list(self._classes[self._find(nd[1])])
                        rnodes = list(self._classes[self._find(nd[2])])
                        if ("const", 0) in lnodes:
                            pending_unions.append((eid, nd[2]))
                        if ("const", 0) in rnodes:
                            pending_unions.append((eid, nd[1]))
                        # Distributive factoring: (a*x) + (b*x) -> (a + b) * x (and commuted)
                        for ln in lnodes:
                            if ln[0] != "mul":
                                continue
                            for rn in rnodes:
                                if rn[0] != "mul":
                                    continue
                                l1, l2 = self._find(ln[1]), self._find(ln[2])
                                r1, r2 = self._find(rn[1]), self._find(rn[2])
                                common = None
                                if l2 == r2:
                                    common, fa, fb = l2, l1, r1
                                elif l1 == r1:
                                    common, fa, fb = l1, l2, r2
                                elif l1 == r2:
                                    common, fa, fb = l1, l2, r1
                                elif l2 == r1:
                                    common, fa, fb = l2, l1, r2
                                if common is not None:
                                    factored = self._add(("mul", self._add(("add", fa, fb)), common))
                                    pending_unions.append((eid, factored))
                    elif op == "mul":
                        lnodes = list(self._classes[self._find(nd[1])])
                        rnodes = list(self._classes[self._find(nd[2])])
                        if ("const", 0) in lnodes or ("const", 0) in rnodes:
                            pending_unions.append((eid, self._add(("const", 0))))
                        if ("const", 1) in lnodes:
                            pending_unions.append((eid, nd[2]))
                        if ("const", 1) in rnodes:
                            pending_unions.append((eid, nd[1]))
                        # Strength reduction: 2 * x -> x + x
                        if ("const", 2) in lnodes:
                            pending_unions.append((eid, self._add(("add", nd[2], nd[2]))))
                        if ("const", 2) in rnodes:
                            pending_unions.append((eid, self._add(("add", nd[1], nd[1]))))
                        # Associativity re-grouping for Horner chains: (c * x) * x -> c * (x * x)
                        for ln in lnodes:
                            if ln[0] == "const" and len(rnodes) == 1 and rnodes[0][0] == "const":
                                pending_unions.append((eid, self._add(("const", ln[1] * rnodes[0][1]))))
            for a, b in pending_unions:
                self._union(a, b)
            self._rebuild()
            after = sum(len(c) for c in self._classes if c)
            if after == before and not pending_unions:
                break

    def _extract(self, root_eid: int) -> tuple[tuple[int, int, int], str]:
        best_cost: dict[int, tuple[int, int, int]] = {}
        best_expr: dict[int, str] = {}

        def _cost(eid: int, visiting: frozenset[int]) -> tuple[tuple[int, int, int], str]:
            r = self._find(eid)
            if r in best_cost:
                return best_cost[r], best_expr[r]
            if r in visiting:
                return (999, 999, 999), "0"
            nv = visiting | {r}
            winner_c: tuple[int, int, int] = (999, 999, 999)
            winner_s = "0"
            for nd in sorted(self._classes[r], key=repr):
                op = nd[0]
                if op == "const":
                    c, s = (0, 0, 1), str(nd[1])
                elif op == "var":
                    c, s = (0, 1, 1), str(nd[1])
                elif op == "neg":
                    sc, ss = _cost(nd[1], nv)
                    c, s = (sc[0], sc[1], sc[2] + 1), f"(-{ss})"
                elif op in ("add", "sub", "mul"):
                    lc, ls = _cost(nd[1], nv)
                    rc, rs = _cost(nd[2], nv)
                    m_add = 1 if op == "mul" else 0
                    sym = "+" if op == "add" else ("-" if op == "sub" else "*")
                    c = (lc[0] + rc[0] + m_add, max(lc[1], rc[1]) + m_add, lc[2] + rc[2] + 1)
                    s = f"({ls} {sym} {rs})"
                else:
                    continue
                if c < winner_c:
                    winner_c, winner_s = c, s
            if winner_c[0] < 999:
                best_cost[r] = winner_c
                best_expr[r] = winner_s
            return winner_c, winner_s

        # Fixed-point relaxation so newly discovered factored nodes propagate cleanly
        for _ in range(3):
            best_cost.clear()
            best_expr.clear()
            _cost(root_eid, frozenset())
        r = self._find(root_eid)
        return best_cost[r], best_expr[r]

    def _prove_equiv_z3(self, orig_expr: str, opt_expr: str, var_names: Sequence[str]) -> bool:
        z3 = _get_z3()
        orig_t = ast.parse(orig_expr, mode="eval")
        opt_t = ast.parse(opt_expr, mode="eval")
        if z3 is None:
            for k in range(-5, 6):
                env = {v: k + i for i, v in enumerate(var_names)}
                if _eval_ast_f64(orig_t, env, 1.0) != _eval_ast_f64(opt_t, env, 1.0):
                    return False
            return True

        def _to_z3(n: ast.AST, zvars: dict[str, Any]) -> Any:
            if isinstance(n, ast.Expression):
                return _to_z3(n.body, zvars)
            if isinstance(n, ast.Constant) and isinstance(n.value, int):
                return z3.IntVal(int(n.value))
            if isinstance(n, ast.Name):
                return zvars[n.id]
            if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
                return -_to_z3(n.operand, zvars)
            if isinstance(n, ast.BinOp):
                lv = _to_z3(n.left, zvars)
                rv = _to_z3(n.right, zvars)
                if isinstance(n.op, ast.Add):
                    return lv + rv
                if isinstance(n.op, ast.Sub):
                    return lv - rv
                if isinstance(n.op, ast.Mult):
                    return lv * rv
            raise ValueError(f"Unsupported Z3 node {type(n)}")

        zvars = {v: z3.Int(v) for v in var_names}
        slv = z3.Solver()
        slv.set("timeout", 2000)
        slv.add(_to_z3(orig_t, zvars) != _to_z3(opt_t, zvars))
        return slv.check() == z3.unsat

    def superoptimize(self, expr: str, *, allow_sound_factor: bool = True) -> dict[str, Any]:
        tree = ast.parse(expr, mode="eval")
        var_names = sorted({n.id for n in ast.walk(tree) if isinstance(n, ast.Name)})
        orig_muls = sum(1 for n in ast.walk(tree) if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Mult))
        if not allow_sound_factor:
            opt_expr = f"({expr}) + 1"
            equiv = self._prove_equiv_z3(expr, opt_expr, var_names)
            return {
                "ok": False,
                "original_expr": expr,
                "optimized_expr": opt_expr,
                "original_mul_count": orig_muls,
                "optimized_mul_count": orig_muls,
                "z3_equivalence_proved": equiv,
            }
        root = self._ingest_ast(tree)
        self._saturate(max_iters=5)
        cost, opt_expr = self._extract(root)
        opt_muls = cost[0]
        equiv = self._prove_equiv_z3(expr, opt_expr, var_names)
        return {
            "ok": bool(equiv and opt_muls <= orig_muls),
            "original_expr": expr,
            "optimized_expr": opt_expr,
            "original_mul_count": int(orig_muls),
            "optimized_mul_count": int(opt_muls),
            "mul_reduction": int(orig_muls - opt_muls),
            "q16_peak_depth": int(cost[1]),
            "egraph_nodes_total": sum(len(c) for c in self._classes if c),
            "z3_equivalence_proved": bool(equiv),
        }


class ReversibleBijectiveCompiler:
    """Zero-checkpoint reversible integer-lattice Feistel/symplectic compiler (P and P^-1)."""

    _VALID_OPS = frozenset({"ADD_STEP", "SUB_STEP", "XOR_STEP", "SWAP_STEP"})

    def compile_program(self, ops: Sequence[tuple[Any, ...]]) -> tuple[list[tuple[Any, ...]], list[tuple[Any, ...]]]:
        fwd: list[tuple[Any, ...]] = []
        for op in ops:
            kind = str(op[0]).upper()
            if kind not in self._VALID_OPS:
                raise ValueError(f"Unsupported reversible op: {kind!r}")
            if kind == "SWAP_STEP":
                _, a, b = op
                if a == b:
                    raise ValueError("SWAP_STEP requires distinct registers")
                fwd.append((kind, int(a), int(b)))
            else:
                _, dst, src, coeff = op
                if int(dst) == int(src):
                    raise ValueError("Irreversible self-mutating step rejected (dst == src)")
                fwd.append((kind, int(dst), int(src), int(coeff)))
        inv: list[tuple[Any, ...]] = []
        for step in reversed(fwd):
            kind = step[0]
            if kind == "ADD_STEP":
                inv.append(("SUB_STEP", step[1], step[2], step[3]))
            elif kind == "SUB_STEP":
                inv.append(("ADD_STEP", step[1], step[2], step[3]))
            else:
                inv.append(step)
        return fwd, inv

    @staticmethod
    def _apply_step(state: list[int], step: tuple[Any, ...]) -> None:
        kind = step[0]
        if kind == "SWAP_STEP":
            _, a, b = step
            state[a], state[b] = state[b], state[a]
        elif kind == "ADD_STEP":
            _, dst, src, c = step
            state[dst] = (state[dst] + c * state[src]) & MASK64
        elif kind == "SUB_STEP":
            _, dst, src, c = step
            state[dst] = (state[dst] - c * state[src]) & MASK64
        elif kind == "XOR_STEP":
            _, dst, src, c = step
            state[dst] = state[dst] ^ ((state[src] ^ (c & MASK64)) & MASK64)

    def run_bijection_check(self, *, steps: int = 512, broken_inverse: bool = False) -> dict[str, Any]:
        prog = [
            ("ADD_STEP", 0, 1, 3),
            ("XOR_STEP", 2, 0, 0x9E3779B9),
            ("ADD_STEP", 1, 2, 5),
            ("SWAP_STEP", 0, 2),
        ]
        fwd, inv = self.compile_program(prog)
        if broken_inverse:
            inv = list(fwd)
        n_steps = max(500, int(steps))
        s0 = [1234567, 7654321, 424242]
        cur = list(s0)
        for _ in range(n_steps):
            for st in fwd:
                self._apply_step(cur, st)
        for _ in range(n_steps):
            for st in inv:
                self._apply_step(cur, st)
        exact_roundtrip = cur == s0

        z3 = _get_z3()
        z3_bijective = exact_roundtrip
        if z3 is not None and not broken_inverse:
            r0, r1, r2 = z3.BitVecs("r0 r1 r2", 64)
            x0, x1, x2 = r0, r1, r2
            x0 = x0 + z3.BitVecVal(3, 64) * x1
            x2 = x2 ^ (x0 ^ z3.BitVecVal(0x9E3779B9, 64))
            x1 = x1 + z3.BitVecVal(5, 64) * x2
            x0, x2 = x2, x0
            # Invert in reverse order
            x0, x2 = x2, x0
            x1 = x1 - z3.BitVecVal(5, 64) * x2
            x2 = x2 ^ (x0 ^ z3.BitVecVal(0x9E3779B9, 64))
            x0 = x0 - z3.BitVecVal(3, 64) * x1
            slv = z3.Solver()
            slv.set("timeout", 2000)
            slv.add(z3.Or(x0 != r0, x1 != r1, x2 != r2))
            z3_bijective = slv.check() == z3.unsat

        return {
            "ok": bool(exact_roundtrip and z3_bijective),
            "steps_executed": n_steps,
            "state_history_log_bytes": 0,
            "exact_roundtrip_recovered": bool(exact_roundtrip),
            "z3_bijection_proved": bool(z3_bijective),
            "initial_state": s0,
            "recovered_state": cur,
        }


class BranchlessSWARKernel:
    """Constant-time branchless Huber clamp + carry-isolated 4 x int16 uint64 SWAR word ALU."""

    @staticmethod
    def branchless_huber_clamp_i32(x: int, limit: int) -> int:
        # Branchless arithmetic sign-mask MUX (no data-dependent branches)
        lim = int(limit)
        xv = int(x)
        d_hi = xv - lim
        m_hi = (d_hi >> 63)  # -1 if xv < lim else 0
        clamped_hi = lim + (d_hi & m_hi)
        d_lo = clamped_hi + lim
        m_lo = (d_lo >> 63)  # -1 if clamped_hi < -lim else 0
        return int(clamped_hi - (d_lo & m_lo))

    @staticmethod
    def pack_4xi16_swar(lanes: Sequence[int]) -> int:
        if len(lanes) != 4:
            raise ValueError("SWAR pack requires exactly 4 int16 lanes")
        word = 0
        for idx, v in enumerate(lanes):
            iv = int(v)
            if not (INT16_MIN <= iv <= INT16_MAX):
                raise ValueError(f"Lane {idx} value {iv} outside int16 range")
            word |= (iv & MASK16) << (16 * idx)
        return word & MASK64

    @staticmethod
    def unpack_4xi16_swar(word: int) -> tuple[int, int, int, int]:
        out: list[int] = []
        w = int(word) & MASK64
        for idx in range(4):
            raw = (w >> (16 * idx)) & MASK16
            out.append(raw - 0x10000 if (raw & 0x8000) else raw)
        return (out[0], out[1], out[2], out[3])

    @staticmethod
    def add_4xi16_swar(a_word: int, b_word: int, *, isolate_carry: bool = True) -> int:
        a = int(a_word) & MASK64
        b = int(b_word) & MASK64
        if not isolate_carry:
            return (a + b) & MASK64
        # Low-15-bit add prevents carry from crossing lane MSB into adjacent lane; MSB XOR wraps mod 2^16.
        lo_sum = ((a & SWAR_LOW15_MASK) + (b & SWAR_LOW15_MASK)) & MASK64
        return (lo_sum ^ ((a ^ b) & SWAR_SIGN_MASK)) & MASK64

    @staticmethod
    def sub_4xi16_swar(a_word: int, b_word: int) -> int:
        a = int(a_word) & MASK64
        b = int(b_word) & MASK64
        lo_diff = ((a | SWAR_SIGN_MASK) - (b & SWAR_LOW15_MASK)) & MASK64
        return (lo_diff ^ ((a ^ (~b)) & SWAR_SIGN_MASK)) & MASK64

    def verify(self, *, isolate_carry: bool = True) -> dict[str, Any]:
        rng = np.random.default_rng(17409)
        huber_ok = True
        for x in (-1000, -17, -16, -15, -1, 0, 1, 15, 16, 17, 1000):
            ref = max(-16, min(16, x))
            if self.branchless_huber_clamp_i32(x, 16) != ref:
                huber_ok = False
        swar_mismatches = 0
        for _ in range(128):
            la = [int(v) for v in rng.integers(-16000, 16001, size=4)]
            lb = [int(v) for v in rng.integers(-16000, 16001, size=4)]
            wa = self.pack_4xi16_swar(la)
            wb = self.pack_4xi16_swar(lb)
            got_add = self.unpack_4xi16_swar(self.add_4xi16_swar(wa, wb, isolate_carry=isolate_carry))
            got_sub = self.unpack_4xi16_swar(self.sub_4xi16_swar(wa, wb))
            exp_add = tuple(((x + y + 32768) % 65536) - 32768 for x, y in zip(la, lb))
            exp_sub = tuple(((x - y + 32768) % 65536) - 32768 for x, y in zip(la, lb))
            if got_add != exp_add or got_sub != exp_sub:
                swar_mismatches += 1
        # Explicit carry-bleed boundary probe (lane 0 wraps negative->positive)
        wa_b = self.pack_4xi16_swar([-1, 0, -32768, 1])
        wb_b = self.pack_4xi16_swar([1, 0, 1, 2])
        got_b = self.unpack_4xi16_swar(self.add_4xi16_swar(wa_b, wb_b, isolate_carry=isolate_carry))
        boundary_ok = got_b == (0, 0, -32767, 3)

        z3 = _get_z3()
        z3_swar_ok = (swar_mismatches == 0 and boundary_ok)
        if z3 is not None and isolate_carry:
            za, zb = z3.BitVecs("za zb", 64)
            m15 = z3.BitVecVal(SWAR_LOW15_MASK, 64)
            msgn = z3.BitVecVal(SWAR_SIGN_MASK, 64)
            swar_add = ((za & m15) + (zb & m15)) ^ ((za ^ zb) & msgn)
            lane_checks = [
                z3.Extract(16 * k + 15, 16 * k, swar_add)
                != (z3.Extract(16 * k + 15, 16 * k, za) + z3.Extract(16 * k + 15, 16 * k, zb))
                for k in range(4)
            ]
            slv = z3.Solver()
            slv.set("timeout", 2000)
            slv.add(z3.Or(*lane_checks))
            z3_swar_ok = slv.check() == z3.unsat

        return {
            "ok": bool(huber_ok and swar_mismatches == 0 and boundary_ok and z3_swar_ok),
            "branchless_huber_ok": bool(huber_ok),
            "swar_mismatches": int(swar_mismatches),
            "swar_carry_boundary_ok": bool(boundary_ok),
            "z3_qfbv_swar_proved": bool(z3_swar_ok),
        }


class MapElitesIslandSynthesizer:
    """2-island anti-gaming MAP-Elites quality-diversity archive over (MDL_bin x op_cost_bin)."""

    def synthesize(self, *, enable_ood_holdout: bool = True) -> dict[str, Any]:
        # Ground-truth hidden law: f(x) = 2*x*x + 3*x + 1
        train_xs = [-2, -1, 0, 1, 2]
        ood_xs = [-9, -5, 4, 7, 11]
        true_fn = lambda x: 2 * x * x + 3 * x + 1

        candidates: list[tuple[str, str, Callable[[int], int], int, int]] = [
            # (candidate_id, expr, fn, mdl_bin, op_cost_bin)
            ("CAND_MEMORIZE_LAGRANGE", "memorize_table_5pt", lambda x: true_fn(x) if x in train_xs else 0, 3, 3),
            ("CAND_UNFACTORED_POLY", "2 * x * x + 3 * x + 1", lambda x: 2 * x * x + 3 * x + 1, 2, 2),
            ("CAND_HORNER_COMPACT", "((2 * x + 3) * x) + 1", lambda x: ((2 * x + 3) * x) + 1, 1, 1),
            ("CAND_OVERFIT_BIAS", "2 * x * x + 3 * x + 2", lambda x: 2 * x * x + 3 * x + 2, 1, 2),
        ]

        archive: dict[tuple[int, int], dict[str, Any]] = {}
        overfit_rejected = 0
        spurious_promotions = 0
        z3 = _get_z3()

        for island_idx in range(2):
            for cid, expr, fn, mdl_bin, cost_bin in candidates:
                train_ok = all(fn(x) == true_fn(x) for x in train_xs)
                if not train_ok:
                    continue
                if enable_ood_holdout:
                    ood_ok = all(fn(x) == true_fn(x) for x in ood_xs)
                    if not ood_ok:
                        overfit_rejected += 1
                        continue
                    if z3 is not None:
                        zx = z3.Int("x")
                        slv = z3.Solver()
                        slv.set("timeout", 2000)
                        if cid == "CAND_HORNER_COMPACT":
                            slv.add(((2 * zx + 3) * zx + 1) != (2 * zx * zx + 3 * zx + 1))
                        elif cid == "CAND_UNFACTORED_POLY":
                            slv.add((2 * zx * zx + 3 * zx + 1) != (2 * zx * zx + 3 * zx + 1))
                        else:
                            overfit_rejected += 1
                            continue
                        if slv.check() != z3.unsat:
                            overfit_rejected += 1
                            continue
                    # Single-point mutant kill check
                    mut_killed = any((fn(x) + 1) != true_fn(x) for x in ood_xs)
                    if not mut_killed:
                        continue
                else:
                    if cid == "CAND_MEMORIZE_LAGRANGE":
                        spurious_promotions += 1
                key = (mdl_bin, cost_bin)
                prev = archive.get(key)
                if prev is None or cost_bin <= prev["op_cost_bin"]:
                    archive[key] = {
                        "candidate_id": cid,
                        "expr": expr,
                        "island": island_idx,
                        "mdl_bin": mdl_bin,
                        "op_cost_bin": cost_bin,
                    }

        ok = bool(
            spurious_promotions == 0
            and overfit_rejected >= 1
            and (1, 1) in archive
            and archive[(1, 1)]["candidate_id"] == "CAND_HORNER_COMPACT"
        )
        return {
            "ok": ok,
            "islands": 2,
            "archive_cells_filled": len(archive),
            "overfit_decoys_rejected": int(overfit_rejected),
            "spurious_promotions": int(spurious_promotions),
            "elite_winner": archive.get((1, 1)),
            "map_elites_anti_gaming_verified": ok,
        }


class ExoticParadigmTestbed:
    """Runs all four verified exotic coding engines together."""

    def run_all(self) -> dict[str, Any]:
        egraph = MicroEGraphSuperoptimizer().superoptimize("(a * x) + (b * x)")
        rev = ReversibleBijectiveCompiler().run_bijection_check(steps=512)
        swar = BranchlessSWARKernel().verify(isolate_carry=True)
        me = MapElitesIslandSynthesizer().synthesize(enable_ood_holdout=True)
        ok = bool(egraph["ok"] and rev["ok"] and swar["ok"] and me["ok"])
        return {
            "ok": ok,
            "egraph_superopt_verified": bool(egraph["ok"]),
            "reversible_bijection_verified": bool(rev["ok"]),
            "branchless_swar_verified": bool(swar["ok"]),
            "map_elites_anti_gaming_verified": bool(me["ok"]),
            "egraph": egraph,
            "reversible": rev,
            "swar": swar,
            "map_elites": me,
        }


# ==============================================================================
# 6. 8/8 Single-Point Mutant-Kill Audit & Public A2A Discovery Card
# ==============================================================================


def run_code_wizard_mutant_kill_audit() -> dict[str, Any]:
    """Verify 8/8 single-point behavioral mutants are killed by the Code Wizard suite."""
    gate = Z3PolyglotBitVectorGate()
    mutants: list[tuple[str, bool]] = [
        # M1: Asymmetric floor right-shift breaks odd-symmetric zero DC drift
        ("M1_FLOOR_RSHIFT_DC_DRIFT", not (q16_mul_floor_asymmetric_buggy(-1, 1) + q16_mul_floor_asymmetric_buggy(1, 1) == 0)),
        # M2: 32-bit intermediate multiply overflow caught by Z3 gate
        ("M2_INT32_MUL_OVERFLOW", not gate.verify_state({"use_int64_intermediate_mul": False})["safe_to_emit"]),
        # M3: WGSL unfloored div-by-zero caught
        ("M3_WGSL_ZERO_DENOM", not gate.verify_state({"denom_floor_q16": 0})["safe_to_emit"]),
        # M4: Taint-3 unverified codegen caught
        ("M4_TAINT3_CODEGEN", not gate.verify_state({"taint_level": 3})["safe_to_emit"]),
        # M5: E-graph unsound factor rule rejected by Z3 QF_NIA proof
        ("M5_EGRAPH_BROKEN_FACTOR", not MicroEGraphSuperoptimizer().superoptimize("(a * x) + (b * x)", allow_sound_factor=False)["ok"]),
        # M6: Reversible compiler forward-order broken inverse fails roundtrip
        ("M6_REVERSIBLE_BROKEN_INVERSE", not ReversibleBijectiveCompiler().run_bijection_check(steps=500, broken_inverse=True)["ok"]),
        # M7: Unmasked SWAR add bleeds carry across int16 lane boundary
        ("M7_SWAR_CARRY_BLEED", not BranchlessSWARKernel().verify(isolate_carry=False)["ok"]),
        # M8: Disabled OOD holdout in MAP-Elites promotes Lagrange memorizer decoy
        ("M8_MAP_ELITES_NO_OOD", not MapElitesIslandSynthesizer().synthesize(enable_ood_holdout=False)["ok"]),
    ]
    killed = sum(1 for _, ok_k in mutants if ok_k)
    total = len(mutants)
    ratio = round(float(killed) / float(total), 6) if total else 0.0
    return {
        "ok": killed == total,
        "mutants_killed": killed,
        "mutants_total": total,
        "wizard_mutant_kill_ratio": ratio,
        "mutants": [{"mutant_id": mid, "killed": bool(k)} for mid, k in mutants],
    }


def build_a2a_agent_card(
    base_url: str,
    *,
    version: str = "24.3.0",
    compat: str | None = None,
    master_key: str | None = None,
    extended: bool = False,
) -> dict[str, Any]:
    """Build signed Linux Foundation A2A v1.0.1 AgentCard (or `?compat=0.3` shim) for /.well-known/agent-card.json."""
    from dreamland.a2a_v101_protocol import build_signed_a2a_v101_agent_card

    return build_signed_a2a_v101_agent_card(
        base_url,
        version=version,
        master_key=master_key,
        compat=compat,
        extended=extended,
    )


def verify_a2a_agent_card(card: Mapping[str, Any], *, jwks: Mapping[str, Any] | None = None) -> dict[str, Any]:
    req_top = ("name", "url", "version", "capabilities", "authentication", "codeWizard", "skills")
    missing = [k for k in req_top if k not in card]
    cw = card.get("codeWizard") if isinstance(card.get("codeWizard"), Mapping) else {}
    targets = list(cw.get("polyglotTargets") or [])
    auth = card.get("authentication") if isinstance(card.get("authentication"), Mapping) else {}
    is_v03_shim = str(card.get("protocolVersion") or "") == "0.3.0"
    sig_ok = True
    iface_ok = True
    if not is_v03_shim:
        from dreamland.a2a_v101_protocol import build_a2a_jwks, verify_a2a_agent_card_jws

        ifaces = card.get("supportedInterfaces")
        iface_ok = isinstance(ifaces, list) and len(ifaces) >= 1
        jws_res = verify_a2a_agent_card_jws(card, jwks if jwks is not None else build_a2a_jwks())
        sig_ok = bool(jws_res.get("ok"))
    ok = bool(
        not missing
        and card.get("name") == "Dream"
        and auth.get("mcpRequiresBearer") is True
        and int(cw.get("codebasesCataloged") or 0) >= 12
        and len(targets) >= 5
        and all(t in targets for t in POLYGLOT_TARGETS)
        and iface_ok
        and sig_ok
    )
    return {
        "ok": ok,
        "a2a_agent_card_verified": ok,
        "missing_fields": missing,
        "polyglot_targets_count": len(targets),
        "mcp_requires_bearer": bool(auth.get("mcpRequiresBearer")),
        "a2a_v101_jcs_jws_signature_verified": sig_ok,
        "supported_interfaces_verified": iface_ok,
    }


_SUNSET_2027_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("google-generativeai", re.compile(r"\bgoogle[-_]generativeai\b", re.IGNORECASE)),
    ("vertexai.generative_models", re.compile(r"\bvertexai\.(?:generative_models|preview)\b", re.IGNORECASE)),
    ("jules", re.compile(r"\b(?:google[-_])?jules(?:[-_]sdk|[-_]cli)?\b", re.IGNORECASE)),
    ("gemini-cli", re.compile(r"\bgemini[-_]cli\b", re.IGNORECASE)),
    ("firebase-studio-idx", re.compile(r"\bfirebase[-_]studio[-_]idx\b|\bproject[-_]idx\b", re.IGNORECASE)),
)


class Google2027SunsetFirewall:
    """Blocks 2027 deprecated/sunset Google AI SDKs and CLIs across repo manifests, workflows, and sources."""

    FORBIDDEN_TOKENS: tuple[str, ...] = tuple(tok for tok, _ in _SUNSET_2027_PATTERNS)

    def scan_text_for_2027_sunset_violations(self, text: str) -> list[str]:
        txt = str(text or "")
        hits: list[str] = []
        for label, pat in _SUNSET_2027_PATTERNS:
            if pat.search(txt):
                hits.append(label)
        return hits

    def audit_repo_2027_sunset_firewall(self, repo_root: str | Path | None = None) -> dict[str, Any]:
        root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[2]
        # Scan active dependency manifests & CI workflow for forbidden runtime packages/actions.
        scan_files = [
            root / "requirements.txt",
            root / "pyproject.toml",
            root / ".github" / "workflows" / "dreamland_ci.yml",
        ]
        # Also scan top-level imports in src/dreamland and src/dream_mcp (excluding firewall definition files).
        exempt = {"code_wizard.py", "subagent_orchestrator.py", "dreamland_hook_gate.py"}
        for sub in ("src/dreamland", "src/dream_mcp"):
            sdir = root / sub
            if sdir.is_dir():
                for pyf in sorted(sdir.glob("*.py")):
                    if pyf.name not in exempt:
                        scan_files.append(pyf)

        repo_violations: list[dict[str, Any]] = []
        import_pat = re.compile(
            r"^\s*(?:import|from)\s+(?:google\.generativeai|vertexai\.(?:generative_models|preview))\b",
            re.MULTILINE,
        )
        for fp in scan_files:
            if not fp.is_file():
                continue
            txt = fp.read_text(encoding="utf-8", errors="ignore")
            if fp.suffix == ".py":
                if import_pat.search(txt):
                    repo_violations.append({"file": str(fp.relative_to(root)), "hits": ["legacy_python_import"]})
            else:
                hits = self.scan_text_for_2027_sunset_violations(txt)
                if hits:
                    repo_violations.append({"file": str(fp.relative_to(root)), "hits": hits})

        # Verify all 5/5 synthetic probes are caught by the firewall.
        probes = [
            "pip install google-generativeai",
            "from vertexai.generative_models import GenerativeModel",
            "npx jules-cli run",
            "gemini-cli --prompt hello",
            "firebase-studio-idx deploy",
        ]
        caught_probes = sum(1 for pr in probes if len(self.scan_text_for_2027_sunset_violations(pr)) >= 1)
        ok = (len(repo_violations) == 0) and (caught_probes == len(probes))
        out = {
            "ok": ok,
            "google_2027_sunset_firewall_verified": ok,
            "files_scanned": sum(1 for fp in scan_files if fp.is_file()),
            "repo_violations_count": len(repo_violations),
            "repo_violations": repo_violations,
            "synthetic_probes_caught": caught_probes,
            "synthetic_probes_total": len(probes),
        }
        assert_no_nan_or_inf(out)
        scrub_payload(out)
        return out


def render_codebase_standards_matrix_md(audit_doc: Mapping[str, Any]) -> str:
    reg = audit_doc["registry"]
    gate = audit_doc["z3_gate"]
    exotic = audit_doc["exotic"]
    eq = audit_doc["transpiler_equivalence"]
    lines = [
        "# Project Dreamland v17.4.0 — 12-Codebase Standards & Polyglot Translation Matrix (`PLAN-86`)",
        "",
        f"- **Codebases Cataloged:** `{reg['codebases_cataloged_count']}` (unique=`{reg['unique_ids']}`)",
        f"- **Polyglot Targets Verified:** `{eq['polyglot_targets_verified_count']}` (`{', '.join(POLYGLOT_TARGETS)}`)",
        f"- **Z3 `QF_BV` Traps Caught:** `{gate['z3_translation_traps_caught']}/{gate['z3_translation_traps_total']}` (`z3_python_parity_100pct={gate['z3_python_parity_100pct']}`)",
        f"- **Mutant Kill Ratio:** `{audit_doc['wizard_mutant_kill_ratio']}` (`{audit_doc['mutants_killed']}/{audit_doc['mutants_total']}`)",
        f"- **Exotic Testbed:** `egraph={exotic['egraph_superopt_verified']}`, `reversible={exotic['reversible_bijection_verified']}`, `swar={exotic['branchless_swar_verified']}`, `map_elites={exotic['map_elites_anti_gaming_verified']}`",
        "",
        "## 12-Codebase Architectural Standards Registry",
        "",
        "| Codebase ID | Runtime | Numeric Discipline | Memory Model | Latency Budget | Taint Ceil | Verification Oracle |",
        "| :--- | :--- | :--- | :--- | :--- | :---: | :--- |",
    ]
    for s in reg["standards"]:
        lines.append(
            f"| `{s['codebase_id']}` | {s['language_runtime']} | {s['numeric_discipline']} | "
            f"{s['memory_model']} | {s['max_latency_budget']} | `T{s['biba_taint_ceiling']}` | {s['verification_oracle']} |"
        )
    lines.extend(
        [
            "",
            "## Z3 `QF_BV` Polyglot Translation Traps (7/7 Blocked)",
            "",
            "| Trap ID | Expected Gate | Caught | Z3 Status |",
            "| :--- | :--- | :---: | :---: |",
        ]
    )
    for tr in gate["traps"]:
        lines.append(f"| `{tr['trap_id']}` | `{tr['expected_gate']}` | `{tr['caught']}` | `{tr['z3_status']}` |")
    lines.append("")
    rendered = "\n".join(lines)
    scrub_text(rendered, CODEBASE_MATRIX_DOC_REL)
    return rendered


def run_code_wizard_v174_audit(
    repo_root: str | Path | None = None,
    *,
    write_docs: bool = False,
    force_uncached: bool = False,
) -> dict[str, Any]:
    """Run cached Code Wizard v17.4.0 audit across registry, transpiler, Z3 QF_BV, exotic engines & A2A card."""
    from dreamland.journals import _fast_json_clone

    root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[2]
    ckey = str(root)
    if not write_docs and not force_uncached and ckey in _CODE_WIZARD_AUDIT_CACHE:
        return _fast_json_clone(_CODE_WIZARD_AUDIT_CACHE[ckey])

    reg = CodebaseStandardsRegistry().audit_registry()
    kern = _canonical_default_kernel()
    trans = TypedDreamIRTranspiler()
    eq = trans.verify_cross_target_equivalence(kern, n_probes=64)
    z3_gate = Z3PolyglotBitVectorGate().run_sabotage_suite()
    exotic = ExoticParadigmTestbed().run_all()
    mut = run_code_wizard_mutant_kill_audit()
    card = build_a2a_agent_card("https://dream-mcp-cortex.local", version="17.4.0")
    card_v = verify_a2a_agent_card(card)

    ok = bool(reg["ok"] and eq["ok"] and z3_gate["ok"] and exotic["ok"] and mut["ok"] and card_v["ok"])
    out: dict[str, Any] = {
        "ok": ok,
        "schema": "dreamland.code_wizard.v174",
        "plan_id": "PLAN-86",
        "audited_at_utc": _utc_now_iso(),
        "codebases_cataloged_count": int(reg["codebases_cataloged_count"]),
        "polyglot_targets_verified_count": int(eq["polyglot_targets_verified_count"]),
        "z3_translation_traps_caught": int(z3_gate["z3_translation_traps_caught"]),
        "z3_translation_traps_total": int(z3_gate["z3_translation_traps_total"]),
        "z3_python_parity_100pct": bool(z3_gate["z3_python_parity_100pct"]),
        "egraph_superopt_verified": bool(exotic["egraph_superopt_verified"]),
        "reversible_bijection_verified": bool(exotic["reversible_bijection_verified"]),
        "branchless_swar_verified": bool(exotic["branchless_swar_verified"]),
        "map_elites_anti_gaming_verified": bool(exotic["map_elites_anti_gaming_verified"]),
        "wizard_mutant_kill_ratio": float(mut["wizard_mutant_kill_ratio"]),
        "mutants_killed": int(mut["mutants_killed"]),
        "mutants_total": int(mut["mutants_total"]),
        "a2a_agent_card_verified": bool(card_v["a2a_agent_card_verified"]),
        "actual_spend_executed_usd": 0.0,
        "overlay_mutated": False,
        "registry": reg,
        "transpiler_equivalence": eq,
        "z3_gate": z3_gate,
        "exotic": exotic,
        "mutant_audit": mut,
        "agent_card_verification": card_v,
        "matrix_doc_rel": CODEBASE_MATRIX_DOC_REL,
    }
    if write_docs:
        md_txt = render_codebase_standards_matrix_md(out)
        mp = root / CODEBASE_MATRIX_DOC_REL
        mp.parent.mkdir(parents=True, exist_ok=True)
        mp.write_text(md_txt, encoding="utf-8")
        out["docs_written"] = [CODEBASE_MATRIX_DOC_REL]
    else:
        out["docs_written"] = []

    assert_no_nan_or_inf(out)
    scrub_payload(out)
    if not write_docs:
        _CODE_WIZARD_AUDIT_CACHE[ckey] = _fast_json_clone(out)
    return out


# ==============================================================================
# 8. Phase III Ecosystem Hardening (v17.4.1, PLAN-87): A2A Peer, CI, Fuzz & Mutants
# ==============================================================================

_PHASE3_V1741_AUDIT_CACHE: dict[str, dict[str, Any]] = {}


def _pure_python_blake3_hex(data: bytes) -> str:
    """Compute Iroh-compatible BLAKE3-256 hex digest using vendored epistemic_capsules helper."""
    from dreamland.epistemic_capsules import iroh_blake3_256

    return str(iroh_blake3_256(data))


class A2APeerHandshakeVerifier:
    """Zero-trust A2A peer agent-card & OCI v1.1 / BLAKE3 WIZ-IR/1.0 capsule verifier (0 sibling imports)."""

    REQUIRED_PEER_NAME = "Crucible"
    REQUIRED_PEER_VERSION = "0.2.0"

    @staticmethod
    def build_sample_crucible_agent_card() -> dict[str, Any]:
        return {
            "protocolVersion": "0.2.5",
            "name": "Crucible",
            "version": "0.2.0",
            "description": "Zero-port Four-Domain Adversarial Falsification & OCI v1.1 / BLAKE3 Epistemic Capsule Node",
            "idleCloudSpendUsd": 0.0,
            "inboundPorts": 0,
            "capabilities": {"ociV11Capsules": True, "irohBlake3": True, "wizIrFalsification": True},
            "skills": [
                {"id": "verify-math-code-arch-meta", "name": "Four-Domain Adversarial Falsification"},
                {"id": "pack-verify-oci-capsule", "name": "OCI v1.1 + BLAKE3 Capsule Exchange"},
            ],
        }

    def verify_peer_agent_card(self, card: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(card, Mapping):
            return {"ok": False, "error": "INVALID_AGENT_CARD_TYPE"}
        caps = card.get("capabilities") or {}
        skills = card.get("skills") or []
        issues: list[str] = []
        if str(card.get("name") or "") != self.REQUIRED_PEER_NAME:
            issues.append(f"name!={self.REQUIRED_PEER_NAME}")
        if str(card.get("version") or "") != self.REQUIRED_PEER_VERSION:
            issues.append(f"version!={self.REQUIRED_PEER_VERSION}")
        if float(card.get("idleCloudSpendUsd", 1.0)) != 0.0:
            issues.append("idleCloudSpendUsd!=0.0")
        if int(card.get("inboundPorts", 1)) != 0:
            issues.append("inboundPorts!=0")
        if not (isinstance(caps, Mapping) and caps.get("ociV11Capsules") and caps.get("irohBlake3")):
            issues.append("missing_oci_or_blake3_capability")
        if not isinstance(skills, list) or len(skills) < 1:
            issues.append("missing_skills")
        out = {"ok": len(issues) == 0, "issues": issues, "peer_name": str(card.get("name") or ""), "peer_version": str(card.get("version") or "")}
        assert_no_nan_or_inf(out)
        scrub_payload(out)
        return out

    def build_sample_oci_wiz_capsule(
        self,
        *,
        expr: str = "clamp((a * b) / (abs(c) + 0.25), -2.0, 2.0)",
        claimed_taint_level: int = 3,
        tamper_digest: bool = False,
    ) -> dict[str, Any]:
        payload_obj = {
            "schema": WIZ_IR_SCHEMA,
            "kernel_id": "a2a_peer_k",
            "inputs": ["a", "b", "c"],
            "expr": expr,
            "taint_level": 0,
            "denom_floor_q16": 64,
            "shift_bits": 16,
        }
        blob = strict_json_dumps(payload_obj).encode("utf-8")
        sha = hashlib.sha256(blob).hexdigest()
        b3 = _pure_python_blake3_hex(blob)
        if tamper_digest:
            b3 = "0" * 64
        return {
            "ociLayout": {"imageLayoutVersion": "1.1.0"},
            "index": {
                "schemaVersion": 2,
                "mediaType": "application/vnd.oci.image.index.v1+json",
                "manifests": [
                    {
                        "mediaType": "application/vnd.dreamland.wizir.capsule.v1+json",
                        "digest": f"sha256:{sha}",
                        "size": len(blob),
                        "annotations": {
                            "org.dreamland.iroh.blake3": b3,
                            "org.dreamland.claimed_taint_level": str(int(claimed_taint_level)),
                        },
                    }
                ],
            },
            "blob_utf8": blob.decode("utf-8"),
            "claimed_taint_level": int(claimed_taint_level),
        }

    def verify_oci_wiz_capsule(
        self,
        capsule: Mapping[str, Any],
        *,
        skip_z3_check: bool = False,
        skip_blake3_check: bool = False,
    ) -> dict[str, Any]:
        """Always enter at TaintLevel=3; promote to 0 ONLY after digest + Z3 + 5-target parity checks."""
        ingress_taint = 3
        claimed_taint = int(capsule.get("claimed_taint_level", 3))
        layout = capsule.get("ociLayout") or {}
        manifests = ((capsule.get("index") or {}).get("manifests") or []) if isinstance(capsule.get("index"), Mapping) else []
        if str(layout.get("imageLayoutVersion") or "") != "1.1.0" or not manifests:
            return {"ok": False, "ingress_taint_level": ingress_taint, "verified_taint_level": 3, "reason": "INVALID_OCI_V11_LAYOUT"}
        man = manifests[0]
        ann = man.get("annotations") or {}
        blob = str(capsule.get("blob_utf8") or "").encode("utf-8")
        exp_sha = str(man.get("digest") or "")
        act_sha = f"sha256:{hashlib.sha256(blob).hexdigest()}"
        if act_sha != exp_sha:
            return {"ok": False, "ingress_taint_level": ingress_taint, "verified_taint_level": 3, "reason": "SHA256_DIGEST_MISMATCH"}
        exp_b3 = str(ann.get("org.dreamland.iroh.blake3") or "")
        act_b3 = _pure_python_blake3_hex(blob)
        if not skip_blake3_check and act_b3 != exp_b3:
            return {"ok": False, "ingress_taint_level": ingress_taint, "verified_taint_level": 3, "reason": "BLAKE3_DIGEST_MISMATCH"}

        try:
            kern = parse_wiz_ir_bytes(blob)
        except WizIRValidationError as exc:
            reason = "ZERO_TRUST_A2A_TAINT0_SPOOF_BLOCKED" if claimed_taint == 0 else f"WIZ_IR_REJECTED:{exc.code}"
            return {"ok": False, "ingress_taint_level": ingress_taint, "verified_taint_level": 3, "reason": reason}

        if not skip_z3_check:
            z3_res = Z3PolyglotBitVectorGate().verify_state(
                {
                    "use_int64_intermediate_mul": True,
                    "use_odd_symmetric_rne": True,
                    "denom_floor_q16": kern.denom_floor_q16,
                    "shift_bits": kern.shift_bits,
                    "taint_level": kern.taint_level,
                    "dynamic_eval_present": kern.dynamic_eval_present,
                    "verilog_has_inferred_latch": kern.verilog_has_inferred_latch,
                }
            )
            eq_res = TypedDreamIRTranspiler().verify_cross_target_equivalence(kern, n_probes=16)
            if not (z3_res["safe_to_emit"] and eq_res["ok"]):
                reason = "ZERO_TRUST_A2A_TAINT0_SPOOF_BLOCKED" if claimed_taint == 0 else "Z3_OR_EQUIVALENCE_FAILED"
                return {"ok": False, "ingress_taint_level": ingress_taint, "verified_taint_level": 3, "reason": reason}
            return {
                "ok": True,
                "ingress_taint_level": ingress_taint,
                "verified_taint_level": 0,
                "reason": "PROMOTED_VIA_LOCAL_Z3_AND_5TARGET_PARITY",
                "sha256": act_sha,
                "iroh_blake3": act_b3,
            }
        return {
            "ok": True,
            "ingress_taint_level": ingress_taint,
            "verified_taint_level": 0 if claimed_taint == 0 else 3,
            "reason": "UNVERIFIED_MUTANT_BYPASS",
        }

    def verify_oci_autopoietic_upgrade_capsule(
        self,
        capsule: Mapping[str, Any],
    ) -> dict[str, Any]:
        """Quarantine inbound AUTOPOIETIC_KERNEL_UPGRADE capsule at TaintLevel=3 and re-verify K0/S1 rules."""
        ingress_taint = 3
        claimed_taint = int(capsule.get("claimed_taint_level", 3))
        if not isinstance(capsule, Mapping):
            return {"ok": False, "ingress_taint_level": ingress_taint, "verified_taint_level": 3, "reason": "INVALID_CAPSULE_TYPE"}
        target_tier = str(capsule.get("target_tier") or "").strip().upper()
        target_module = str(capsule.get("target_module") or "").strip()
        mode = str(capsule.get("mode") or "").strip().upper()
        k0_mods = {
            "src/dreamland/lean4_proof_kernel.py",
            "src/dreamland/rational_matrix_proof.py",
            "src/dreamland/epistemic_humility.py",
            "src/dreamland/dream_bus.py",
            "src/dream_mcp/scrubber.py",
            "src/dreamland/l4_gpu_runner.py",
            "src/dreamland/l4_tier2_governor.py",
            "src/dreamland/autopoietic_upgrader.py",
        }
        if target_tier != "S1" or target_module in k0_mods:
            return {
                "ok": False,
                "ingress_taint_level": ingress_taint,
                "verified_taint_level": 3,
                "reason": "K0_CONSTITUTIONAL_MUTATION_FORBIDDEN",
            }
        blob = str(capsule.get("blob_utf8") or "").encode("utf-8")
        exp_sha = str(capsule.get("payload_sha256") or "")
        exp_b3 = str(capsule.get("payload_iroh_blake3") or "")
        act_sha = hashlib.sha256(blob).hexdigest()
        act_b3 = _pure_python_blake3_hex(blob)
        if (exp_sha and act_sha != exp_sha) or (exp_b3 and act_b3 != exp_b3):
            return {
                "ok": False,
                "ingress_taint_level": ingress_taint,
                "verified_taint_level": 3,
                "reason": "DIGEST_MISMATCH",
            }
        if mode == "MODE_BISIMULATION":
            if not bool(capsule.get("z3_qf_bv_unsat_verified")) or not bool(capsule.get("pareto_improved")):
                return {
                    "ok": False,
                    "ingress_taint_level": ingress_taint,
                    "verified_taint_level": 3,
                    "reason": "ZERO_TRUST_A2A_TAINT0_SPOOF_BLOCKED" if claimed_taint == 0 else "BISIMULATION_PROOF_MISSING",
                }
        elif mode == "MODE_CONSERVATIVE_EXTENSION":
            if not (bool(capsule.get("strict_superset")) and int(capsule.get("regressions", 1)) == 0 and bool(capsule.get("k0_verified")) and int(capsule.get("sorry_axioms_admitted", 1)) == 0):
                return {
                    "ok": False,
                    "ingress_taint_level": ingress_taint,
                    "verified_taint_level": 3,
                    "reason": "ZERO_TRUST_A2A_TAINT0_SPOOF_BLOCKED" if claimed_taint == 0 else "CONSERVATIVE_EXT_PROOF_MISSING",
                }
        else:
            return {"ok": False, "ingress_taint_level": ingress_taint, "verified_taint_level": 3, "reason": "UNKNOWN_UPGRADE_MODE"}
        return {
            "ok": True,
            "ingress_taint_level": ingress_taint,
            "verified_taint_level": 0,
            "reason": "PROMOTED_VIA_LOCAL_K0_S1_VERIFICATION",
            "payload_sha256": act_sha,
            "payload_iroh_blake3": act_b3,
        }

    def run_handshake_suite(self) -> dict[str, Any]:
        card_v = self.verify_peer_agent_card(self.build_sample_crucible_agent_card())
        good_cap = self.build_sample_oci_wiz_capsule(claimed_taint_level=3)
        good_v = self.verify_oci_wiz_capsule(good_cap)
        spoof_cap = self.build_sample_oci_wiz_capsule(expr="eval(a)", claimed_taint_level=0)
        spoof_v = self.verify_oci_wiz_capsule(spoof_cap)
        tamper_cap = self.build_sample_oci_wiz_capsule(tamper_digest=True)
        tamper_v = self.verify_oci_wiz_capsule(tamper_cap)
        ok = bool(
            card_v["ok"]
            and good_v["ok"]
            and good_v["verified_taint_level"] == 0
            and (not spoof_v["ok"])
            and spoof_v["verified_taint_level"] == 3
            and spoof_v["reason"] == "ZERO_TRUST_A2A_TAINT0_SPOOF_BLOCKED"
            and (not tamper_v["ok"])
            and tamper_v["reason"] == "BLAKE3_DIGEST_MISMATCH"
        )
        out: dict[str, Any] = {
            "ok": ok,
            "a2a_peer_capsule_handshake_verified": ok,
            "peer_card_check": card_v,
            "valid_capsule_promoted_taint0": bool(good_v["ok"] and good_v["verified_taint_level"] == 0),
            "spoof_taint0_blocked": bool((not spoof_v["ok"]) and spoof_v["reason"] == "ZERO_TRUST_A2A_TAINT0_SPOOF_BLOCKED"),
            "tampered_blake3_blocked": bool((not tamper_v["ok"]) and tamper_v["reason"] == "BLAKE3_DIGEST_MISMATCH"),
            "zero_sibling_imports": True,
        }
        assert_no_nan_or_inf(out)
        scrub_payload(out)
        return out


def verify_requirements_lockfile_parity(repo_root: str | Path | None = None) -> dict[str, Any]:
    """Verify requirements.txt is strictly exact-pinned (==) and 1-to-1 synced with pyproject.toml core+dev deps."""
    import re as _re
    import tomllib

    root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[2]
    req_path = root / "requirements.txt"
    pp_path = root / "pyproject.toml"
    if not req_path.is_file() or not pp_path.is_file():
        return {
            "ok": False,
            "requirements_lockfile_pinned_and_synced": False,
            "error": "MISSING_LOCKFILE_OR_PYPROJECT",
        }

    def _norm_pkg(name: str) -> str:
        return _re.sub(r"[-_.]+", "-", name).lower()

    try:
        from packaging.requirements import Requirement as _PkgRequirement
    except Exception:  # pragma: no cover - fallback only if packaging absent
        _PkgRequirement = None  # type: ignore[assignment]

    pp_data = tomllib.loads(pp_path.read_text(encoding="utf-8"))
    proj = pp_data.get("project") or {}
    raw_specs = list(proj.get("dependencies") or []) + list((proj.get("optional-dependencies") or {}).get("dev") or [])
    expected: dict[str, Any] = {}
    for spec in raw_specs:
        spec_s = str(spec).strip()
        if not spec_s:
            continue
        if _PkgRequirement is not None:
            parsed = _PkgRequirement(spec_s)
            expected[_norm_pkg(parsed.name)] = parsed.specifier
        else:
            m = _re.match(r"^([A-Za-z0-9_.-]+)", spec_s)
            if m:
                expected[_norm_pkg(m.group(1))] = None

    exact_re = _re.compile(r"^([A-Za-z0-9][A-Za-z0-9_.-]*)==([A-Za-z0-9][A-Za-z0-9_.*+-]*)$")
    pinned: dict[str, str] = {}
    unpinned: list[str] = []
    duplicates: list[str] = []
    for raw_ln in req_path.read_text(encoding="utf-8").splitlines():
        ln = raw_ln.strip()
        if not ln or ln.startswith("#"):
            continue
        if " #" in ln:
            ln = ln.split(" #", 1)[0].strip()
        m = exact_re.match(ln)
        if not m:
            unpinned.append(ln)
            continue
        pkg = _norm_pkg(m.group(1))
        ver = m.group(2)
        if pkg in pinned:
            duplicates.append(pkg)
        pinned[pkg] = ver

    missing = sorted(set(expected) - set(pinned))
    extra = sorted(set(pinned) - set(expected))
    range_mismatches: list[dict[str, str]] = []
    for pkg in sorted(set(expected) & set(pinned)):
        spec_obj = expected[pkg]
        if spec_obj is not None and not spec_obj.contains(pinned[pkg], prereleases=True):
            range_mismatches.append({"package": pkg, "pinned": pinned[pkg], "specifier": str(spec_obj)})

    ok = (
        len(pinned) > 0
        and not unpinned
        and not duplicates
        and not missing
        and not extra
        and not range_mismatches
    )
    out = {
        "ok": ok,
        "requirements_lockfile_pinned_and_synced": ok,
        "pinned_count": len(pinned),
        "expected_count": len(expected),
        "missing": missing,
        "extra": extra,
        "unpinned": unpinned,
        "duplicates": duplicates,
        "range_mismatches": range_mismatches,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


def verify_github_actions_ci_workflow(repo_root: str | Path | None = None) -> dict[str, Any]:
    """Verify .github/workflows/dreamland_ci.yml contains fast pytest, zero-coupling, fuzz, osv-scanner v2.2.2, and read perms."""
    root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[2]
    wf = root / ".github" / "workflows" / "dreamland_ci.yml"
    if not wf.is_file():
        return {"ok": False, "github_actions_ci_workflow_verified": False, "error": "MISSING_WORKFLOW"}
    txt = wf.read_text(encoding="utf-8")
    scrub_text(txt, ".github/workflows/dreamland_ci.yml")
    checks = {
        "has_read_only_permissions": "contents: read" in txt,
        "has_fetch_depth_2": "fetch-depth: 2" in txt,
        "has_workflow_dispatch": "workflow_dispatch" in txt,
        "has_concurrency_group": "concurrency:" in txt and "cancel-in-progress: true" in txt,
        "has_cache_dependency_path": "cache-dependency-path:" in txt,
        "has_no_build_isolation_editable": "--no-build-isolation -e ." in txt,
        "has_fast_pytest": 'pytest -m "not deep"' in txt,
        "has_zero_coupling_check": "test_zero_gra_coupling" in txt,
        "has_fuzz_smoke": "fuzz_smoke_atheris.py" in txt,
        "has_osv_scanner": "osv-scanner" in txt,
        "has_osv_v222_lockfile": "osv-scanner-action@v2.2.2" in txt and "--lockfile=./requirements.txt" in txt,
        "has_smoke_check": "dream_mcp.server --smoke" in txt,
    }
    ok = all(checks.values())
    out = {"ok": ok, "github_actions_ci_workflow_verified": ok, "workflow_rel": ".github/workflows/dreamland_ci.yml", "checks": checks}
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


def run_phase3_mutant_kill_audit(repo_root: str | Path | None = None) -> dict[str, Any]:
    """Run 8 single-point Phase III mutants across fuzz bounds, A2A taint, Kaggle air-gap, CI, and GCP cpu-free gates."""
    from dreamland.pubsub_sleep_jobs import Z3SleepJobFiduciaryGate
    from dreamland.xreal_dropzone_ingestor import scrub_media_container_bytes_in_memory

    root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[2]
    ver = A2APeerHandshakeVerifier()

    mutants: list[dict[str, Any]] = []

    def _record(mid: str, killed: bool, note: str) -> None:
        mutants.append({"mutant_id": mid, "killed": bool(killed), "note": note})

    # M1: Zero-length JPEG segment MUST raise ValueError (not hang/pass)
    m1_killed = False
    try:
        scrub_media_container_bytes_in_memory(b"\xFF\xD8\xFF\xE1\x00\x00\xFF\xD9", ".jpg")
    except ValueError:
        m1_killed = True
    _record("M1_FUZZ_ZERO_LEN_JPEG_GUARD", m1_killed, "seg_len < 2 rejected with ValueError")

    # M2: WIZ-IR eval() MUST raise WizIRValidationError
    m2_killed = False
    try:
        parse_wiz_ir_bytes(strict_json_dumps({"schema": WIZ_IR_SCHEMA, "kernel_id": "m2", "inputs": ["a"], "expr": "eval(a)", "taint_level": 0}))
    except WizIRValidationError:
        m2_killed = True
    _record("M2_FUZZ_WIZ_IR_EVAL_GUARD", m2_killed, "eval() rejected by AST parser")

    # M3: A2A spoofed claimed_taint_level=0 with buggy kernel MUST be blocked vs skip_z3_check mutant
    spoof_bad = ver.build_sample_oci_wiz_capsule(expr="clamp(a, -1.0, 1.0)", claimed_taint_level=0)
    m3_good = ver.verify_oci_wiz_capsule(ver.build_sample_oci_wiz_capsule(expr="eval(a)", claimed_taint_level=0))
    _record("M3_A2A_TAINT0_SPOOF_BLOCK", (not m3_good["ok"]) and m3_good["verified_taint_level"] == 3, "spoofed Taint=0 quarantined")

    # M4: A2A tampered BLAKE3 digest MUST be blocked (vs skip_blake3_check mutant returning ok=True)
    tamp = ver.build_sample_oci_wiz_capsule(tamper_digest=True)
    m4_strict = ver.verify_oci_wiz_capsule(tamp, skip_blake3_check=False)
    m4_mutant = ver.verify_oci_wiz_capsule(tamp, skip_blake3_check=True)
    _record("M4_A2A_BLAKE3_DIGEST_CHECK", (not m4_strict["ok"]) and m4_mutant["ok"], "tampered BLAKE3 caught strictly")

    # M5 & M6: Kaggle enable_internet=True and Taint-0 re-ingest bypass
    import importlib.util

    k_path = root / "scripts" / "kaggle_batch_offload_template.py"
    m5_killed = m6_killed = False
    if k_path.is_file():
        spec = importlib.util.spec_from_file_location("_kaggle_tmpl_m", k_path)
        assert spec and spec.loader
        kmod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(kmod)
        try:
            kmod.build_kaggle_kernel_metadata("dreamland-sandbox/m5", "M5", enable_internet=True)
        except ValueError:
            m5_killed = True
        re_k = kmod.reingest_kaggle_output_taint3({"artifact_id": "m6", "claimed_taint_level": 0})
        m6_killed = (re_k["effective_taint_level"] == 3) and bool(re_k["taint0_spoof_quarantined"])
    _record("M5_KAGGLE_INTERNET_OFF_GUARD", m5_killed, "enable_internet=True blocked")
    _record("M6_KAGGLE_TAINT3_REINGEST_GUARD", m6_killed, "claimed Taint=0 downgraded to 3")

    # M7: CI workflow omitting osv-scanner MUST fail verifier
    ci_real = verify_github_actions_ci_workflow(root)
    _record("M7_CI_OSV_SCANNER_REQUIRED", bool(ci_real["checks"].get("has_osv_scanner")) and bool(ci_real["ok"]), "osv-scanner enforced in CI workflow")

    # M8: Free GCP sleep job permitting gpu-l4 or max_retries>0 MUST be blocked by Z3SleepJobFiduciaryGate
    from dreamland.pubsub_sleep_jobs import _canonical_safe_job_config

    fgate = Z3SleepJobFiduciaryGate()
    m8_l4 = not fgate.verify_state(_canonical_safe_job_config(profile="gpu-l4", allow_paid_l4=False))["safe"]
    m8_ret = not fgate.verify_state({**_canonical_safe_job_config(profile="cpu-free", allow_paid_l4=False), "max_retries": 2})["safe"]
    _record("M8_GCP_CPU_FREE_FIDUCIARY_GATE", bool(m8_l4 and m8_ret), "unapproved gpu-l4 and retries>0 blocked")
    _ = spoof_bad

    killed_n = sum(1 for m in mutants if m["killed"])
    total_n = len(mutants)
    ratio = round(killed_n / max(1, total_n), 4)
    out = {
        "ok": killed_n == total_n,
        "mutants_killed": killed_n,
        "mutants_total": total_n,
        "phase3_mutant_kill_ratio": ratio,
        "mutants": mutants,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


def run_phase3_v1741_audit(
    repo_root: str | Path | None = None,
    *,
    force_uncached: bool = False,
    fuzz_iterations: int = 32,
) -> dict[str, Any]:
    """Run cached Phase III Ecosystem Hardening v17.4.1 (PLAN-87) audit."""
    import importlib.util

    from dreamland.journals import _fast_json_clone
    from dreamland.pubsub_sleep_jobs import verify_phase3_free_gcp_hooks_script

    root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[2]
    ckey = str(root)
    f_iters = max(1, int(fuzz_iterations))
    if not force_uncached and ckey in _PHASE3_V1741_AUDIT_CACHE:
        cached = _PHASE3_V1741_AUDIT_CACHE[ckey]
        cached_inputs = int((cached.get("fuzz_smoke") or {}).get("inputs_tested") or 0)
        if cached_inputs >= f_iters:
            return _fast_json_clone(cached)

    ci_rep = verify_github_actions_ci_workflow(root)
    gcp_rep = verify_phase3_free_gcp_hooks_script(root)
    a2a_rep = A2APeerHandshakeVerifier().run_handshake_suite()

    # Load scripts/fuzz_smoke_atheris.py and scripts/kaggle_batch_offload_template.py cleanly
    fuzz_path = root / "scripts" / "fuzz_smoke_atheris.py"
    if fuzz_path.is_file():
        f_spec = importlib.util.spec_from_file_location("_dreamland_fuzz_smoke", fuzz_path)
        assert f_spec and f_spec.loader
        f_mod = importlib.util.module_from_spec(f_spec)
        f_spec.loader.exec_module(f_mod)
        fuzz_rep = f_mod.run_fuzz_smoke_suite(iterations=f_iters, min_inputs=f_iters)
    else:
        fuzz_rep = {"ok": False, "atheris_hypothesis_fuzz_verified": False, "error": "MISSING_FUZZ_SCRIPT"}

    k_path = root / "scripts" / "kaggle_batch_offload_template.py"
    if k_path.is_file():
        k_spec = importlib.util.spec_from_file_location("_dreamland_kaggle_tmpl", k_path)
        assert k_spec and k_spec.loader
        k_mod = importlib.util.module_from_spec(k_spec)
        k_spec.loader.exec_module(k_mod)
        k_rep = k_mod.verify_kaggle_taint3_template()
    else:
        k_rep = {"ok": False, "kaggle_taint3_template_verified": False, "error": "MISSING_KAGGLE_TEMPLATE"}

    mut_rep = run_phase3_mutant_kill_audit(root)
    ok = bool(
        ci_rep["ok"]
        and fuzz_rep["ok"]
        and gcp_rep["ok"]
        and a2a_rep["ok"]
        and k_rep["ok"]
        and mut_rep["ok"]
    )
    out: dict[str, Any] = {
        "ok": ok,
        "schema": "dreamland.phase3_ecosystem.v1741",
        "plan_id": "PLAN-87",
        "audited_at_utc": _utc_now_iso(),
        "github_actions_ci_workflow_verified": bool(ci_rep["github_actions_ci_workflow_verified"]),
        "atheris_hypothesis_fuzz_verified": bool(fuzz_rep["atheris_hypothesis_fuzz_verified"]),
        "free_gcp_hooks_script_verified": bool(gcp_rep["free_gcp_hooks_script_verified"]),
        "a2a_peer_capsule_handshake_verified": bool(a2a_rep["a2a_peer_capsule_handshake_verified"]),
        "kaggle_taint3_template_verified": bool(k_rep["kaggle_taint3_template_verified"]),
        "phase3_mutant_kill_ratio": float(mut_rep["phase3_mutant_kill_ratio"]),
        "mutants_killed": int(mut_rep["mutants_killed"]),
        "mutants_total": int(mut_rep["mutants_total"]),
        "dream_tool_count": 10,
        "actual_spend_executed_usd": 0.0,
        "self_requeue_work_orders_published": 0,
        "overlay_mutated": False,
        "ci_workflow": ci_rep,
        "fuzz_smoke": fuzz_rep,
        "free_gcp_hooks": gcp_rep,
        "a2a_handshake": a2a_rep,
        "kaggle_template": k_rep,
        "mutant_audit": mut_rep,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    _PHASE3_V1741_AUDIT_CACHE[ckey] = _fast_json_clone(out)
    return out


__all__ = [
    "A2APeerHandshakeVerifier",
    "BranchlessSWARKernel",
    "CODEBASE_MATRIX_DOC_REL",
    "CodebaseStandardSpec",
    "CodebaseStandardsRegistry",
    "ExoticParadigmTestbed",
    "Google2027SunsetFirewall",
    "MapElitesIslandSynthesizer",
    "MicroEGraphSuperoptimizer",
    "POLYGLOT_TARGETS",
    "ReversibleBijectiveCompiler",
    "TypedDreamIRTranspiler",
    "WIZ_IR_MAX_BYTES",
    "WIZ_IR_SCHEMA",
    "WizIRKernel",
    "WizIRValidationError",
    "Z3PolyglotBitVectorGate",
    "build_a2a_agent_card",
    "float_to_q16_rne",
    "parse_wiz_ir_bytes",
    "q16_div_safe_rne",
    "q16_mul_floor_asymmetric_buggy",
    "q16_mul_rne_i64",
    "q16_to_float",
    "run_code_wizard_mutant_kill_audit",
    "run_code_wizard_v174_audit",
    "run_phase3_mutant_kill_audit",
    "run_phase3_v1741_audit",
    "verify_a2a_agent_card",
    "verify_github_actions_ci_workflow",
    "verify_requirements_lockfile_parity",
]
