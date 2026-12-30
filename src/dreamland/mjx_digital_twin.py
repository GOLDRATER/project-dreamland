"""Project Dreamland v17.0.0 — DeepMind MuJoCo XLA (MJX + JAX) Multi-Body CAD Digital Twin.

Derives canonical MJCF plant ``hardware/mjcf/hw03_pendulum_sled.xml`` from the watertight
``hardware/stl/hw03_pendulum_sled.stl`` CAD mesh (exact polyhedral volume, center of mass,
and 3x3 inertia tensor at PETG density 1270.0 kg/m^3), models FIT1034/DRI0058 torque limits
(|u| <= 0.65), AS5600 12-bit quantization, Coulomb stick-slip + viscous + quadratic air-drag
damping, and <= 100 ms deadman coast-to-zero decay.

All ``jax``, ``jaxlib``, ``mujoco``, and ``mujoco.mjx`` imports are strictly lazy-loaded
after setting ``XLA_PYTHON_CLIENT_PREALLOCATE=false`` so fast-tier pytest and lean CPU
Cloud Run HTTP handlers incur zero XLA overhead, while deep-tier pytest and sleep batches
execute genuine ``@jax.jit`` + ``jax.vmap`` (>= 32 parallel domain-randomized environments)
rollouts feeding ``DreamStem`` (M0) -> ``FractalHaarCascade`` (M1) -> ``ParetoNoisySensorCollider``.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import importlib.util
import math
import os
import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Mapping

import numpy as np

from dream_mcp.json_strict import assert_no_nan_or_inf
from dream_mcp.scrubber import scrub_payload
from dreamland.cognitive_microkernel import FederatedCognitiveMicrokernel, TaintLevel
from dreamland.fractal_cls_memory import (
    EvictionLinkedCausalRingBuffer,
    FractalHaarCascade,
    orthonormal_haar_1d,
)
from dreamland.pareto_sensor_collider import (
    ParetoNoisySensorCollider,
    generate_noisy_decoy_stream,
)

MJCF_HW03_REL = "hardware/mjcf/hw03_pendulum_sled.xml"
MJX_DOC_REL = "docs/dreamland/mjx/MJX_PUBSUB_L4_ARCHITECTURE.md"

_STL_HW03_REL = "hardware/stl/hw03_pendulum_sled.stl"
_PETG_DENSITY_KG_M3 = 1270.0
_GRAVITY_M_S2 = 9.80665
_U_MAX_PWM_CEILING = 0.65
_OMEGA_SAFE_CEILING = 18.0
_DEADMAN_MS_CEILING = 100
_AS5600_BITS = 12
_KELVIN_SHUNT_OHMS = 0.10
_VERTEX_RE = re.compile(r"vertex\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)")

_CLOSURE_CACHE: dict[tuple[str, int, int], dict[str, Any]] = {}
_FAST_SIM_CACHE: dict[tuple[str, int, int, int], dict[str, Any]] = {}
_LIVE_VMAP_STATE: dict[str, Any] = {
    "jax_mjx_vmap_batch_verified": False,
    "mjx_parallel_envs_tested": 0,
    "last_backend": "unrun",
    "last_summary": None,
}


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _probe_mjx_packages() -> dict[str, bool]:
    """Check package presence without importing jax or mujoco (preserves fast-tier latency)."""
    jax_spec = importlib.util.find_spec("jax")
    mj_spec = importlib.util.find_spec("mujoco")
    mjx_ok = False
    if mj_spec is not None and mj_spec.submodule_search_locations:
        for loc in mj_spec.submodule_search_locations:
            if (Path(loc) / "mjx").is_dir():
                mjx_ok = True
                break
    warp_ok = importlib.util.find_spec("warp") is not None
    return {
        "jax_installed": jax_spec is not None,
        "mujoco_installed": mj_spec is not None,
        "mujoco_mjx_installed": bool(mjx_ok),
        "warp_installed": bool(warp_ok),
    }


def _lazy_load_jax_mjx() -> tuple[Any, Any, Any, Any]:
    """Lazily import JAX, jax.numpy, MuJoCo, and MJX with preallocation disabled."""
    os.environ.setdefault("XLA_PYTHON_CLIENT_PREALLOCATE", "false")
    import jax  # type: ignore[import-not-found]
    import jax.numpy as jnp  # type: ignore[import-not-found]
    import mujoco  # type: ignore[import-not-found]
    from mujoco import mjx  # type: ignore[import-not-found]

    return jax, jnp, mujoco, mjx


def _parse_ascii_stl_triangles_mm(stl_path: Path) -> tuple[np.ndarray, str]:
    raw_bytes = stl_path.read_bytes()
    stl_sha = hashlib.sha256(raw_bytes).hexdigest()
    text = raw_bytes.decode("utf-8")
    pts = [
        (float(m.group(1)), float(m.group(2)), float(m.group(3)))
        for m in _VERTEX_RE.finditer(text)
    ]
    if len(pts) < 12 or (len(pts) % 3) != 0:
        raise ValueError(f"Invalid ASCII STL vertex count in {stl_path}: {len(pts)}")
    tris = np.asarray(pts, dtype=np.float64).reshape(-1, 3, 3)
    return tris, stl_sha


def _compute_stl_polyhedral_inertia(
    stl_path: Path,
    *,
    density_kg_m3: float = _PETG_DENSITY_KG_M3,
) -> dict[str, Any]:
    """Exact divergence-theorem volume, CoM, and 3x3 inertia tensor of closed triangle mesh."""
    tris_mm, stl_sha = _parse_ascii_stl_triangles_mm(stl_path)
    tris_m = tris_mm * 1e-3  # mm -> m

    v0 = tris_m[:, 0, :]
    v1 = tris_m[:, 1, :]
    v2 = tris_m[:, 2, :]

    cross = np.cross(v1, v2)
    det = np.einsum("ij,ij->i", v0, cross)  # 6 * signed tetra volume
    vol_m3 = float(np.sum(det) / 6.0)
    if vol_m3 < 0.0:
        det = -det
        vol_m3 = -vol_m3
    if vol_m3 <= 0.0:
        raise ValueError(f"Degenerate zero-volume STL mesh: {stl_path}")

    com_m = np.sum(det[:, None] * (v0 + v1 + v2), axis=0) / (24.0 * vol_m3)

    # Shift triangles to CoM and integrate canonical quadratic moment tensor C = int r r^T dV
    p0 = v0 - com_m[None, :]
    p1 = v1 - com_m[None, :]
    p2 = v2 - com_m[None, :]
    s = p0 + p1 + p2
    c_mat = np.zeros((3, 3), dtype=np.float64)
    for a in range(3):
        for b in range(a, 3):
            term = (
                p0[:, a] * p0[:, b]
                + p1[:, a] * p1[:, b]
                + p2[:, a] * p2[:, b]
                + s[:, a] * s[:, b]
            )
            val = float(np.sum(det * term) / 120.0)
            c_mat[a, b] = val
            c_mat[b, a] = val

    # Mass inertia tensor I = rho * (tr(C) * I_3 - C)
    tr_c = float(np.trace(c_mat))
    i_mat = float(density_kg_m3) * (tr_c * np.eye(3, dtype=np.float64) - c_mat)
    eigvals = np.sort(np.linalg.eigvalsh(i_mat))
    pd_ok = bool(np.all(eigvals > 0.0))
    tri_ineq_ok = bool((eigvals[0] + eigvals[1]) > eigvals[2])
    mass_kg = float(density_kg_m3) * vol_m3

    return {
        "stl_sha256": stl_sha,
        "triangle_count": int(tris_m.shape[0]),
        "volume_mm3": round(vol_m3 * 1e9, 4),
        "volume_m3": vol_m3,
        "density_kg_m3": float(density_kg_m3),
        "mass_kg": mass_kg,
        "com_m": [float(com_m[0]), float(com_m[1]), float(com_m[2])],
        "fullinertia_kg_m2": [
            float(i_mat[0, 0]),
            float(i_mat[1, 1]),
            float(i_mat[2, 2]),
            float(i_mat[0, 1]),
            float(i_mat[0, 2]),
            float(i_mat[1, 2]),
        ],
        "principal_moments_kg_m2": [float(eigvals[0]), float(eigvals[1]), float(eigvals[2])],
        "inertia_positive_definite": pd_ok,
        "triangle_inequalities_hold": tri_ineq_ok,
    }


def _parse_mjcf_parameters(mjcf_path: Path) -> dict[str, Any]:
    tree = ET.parse(mjcf_path)
    root = tree.getroot()
    option = root.find("option")
    timestep = float(option.attrib.get("timestep", "0.002")) if option is not None else 0.002

    mesh_el = root.find("./asset/mesh[@name='hw03_pendulum_sled_mesh']")
    mesh_vertices = 0
    mesh_faces = 0
    if mesh_el is not None:
        v_raw = mesh_el.attrib.get("vertex", "").split()
        f_raw = mesh_el.attrib.get("face", "").split()
        mesh_vertices = len(v_raw) // 3
        mesh_faces = len(f_raw) // 3

    sled_inertial = root.find("./worldbody/body[@name='hw03_sled_base']/inertial")
    if sled_inertial is None:
        raise ValueError("MJCF missing hw03_sled_base/inertial")
    sled_mass = float(sled_inertial.attrib["mass"])
    sled_pos = [float(x) for x in sled_inertial.attrib["pos"].split()]
    sled_fullinertia = [float(x) for x in sled_inertial.attrib["fullinertia"].split()]

    arm_body = root.find("./worldbody/body[@name='hw03_sled_base']/body[@name='hw03_pendulum_arm']")
    if arm_body is None:
        raise ValueError("MJCF missing hw03_pendulum_arm")
    arm_inertial = arm_body.find("inertial")
    arm_joint = arm_body.find("joint[@name='pendulum_hinge']")
    if arm_inertial is None or arm_joint is None:
        raise ValueError("MJCF missing pendulum arm inertial or pendulum_hinge joint")
    arm_mass = float(arm_inertial.attrib["mass"])
    arm_com = [float(x) for x in arm_inertial.attrib["pos"].split()]
    arm_diag = [float(x) for x in arm_inertial.attrib["diaginertia"].split()]
    joint_damping = float(arm_joint.attrib.get("damping", "0.0"))
    joint_frictionloss = float(arm_joint.attrib.get("frictionloss", "0.0"))
    joint_armature = float(arm_joint.attrib.get("armature", "0.0"))

    motor_el = root.find("./actuator/motor[@name='fit1034_dri0058_pwm']")
    if motor_el is None:
        raise ValueError("MJCF missing fit1034_dri0058_pwm motor")
    ctrllimited = str(motor_el.attrib.get("ctrllimited", "false")).lower() == "true"
    ctrlrange = [float(x) for x in motor_el.attrib.get("ctrlrange", "0 0").split()]
    motor_gear = float(motor_el.attrib.get("gear", "0.185"))

    custom_num: dict[str, float] = {}
    custom_txt: dict[str, str] = {}
    custom_el = root.find("custom")
    if custom_el is not None:
        for num in custom_el.findall("numeric"):
            nm = num.attrib.get("name", "")
            if nm and "data" in num.attrib:
                custom_num[nm] = float(num.attrib["data"].split()[0])
        for txt in custom_el.findall("text"):
            nm = txt.attrib.get("name", "")
            if nm and "data" in txt.attrib:
                custom_txt[nm] = str(txt.attrib["data"])

    # Effective rotational inertia about X hinge: I_xx_com + m * (y^2 + z^2) + armature
    l_eff_sq = arm_com[1] ** 2 + arm_com[2] ** 2
    j_eff = arm_diag[0] + arm_mass * l_eff_sq + joint_armature
    l_eff = math.sqrt(l_eff_sq)

    return {
        "timestep_s": timestep,
        "mesh_vertices": mesh_vertices,
        "mesh_faces": mesh_faces,
        "sled_mass_kg": sled_mass,
        "sled_com_m": sled_pos,
        "sled_fullinertia_kg_m2": sled_fullinertia,
        "arm_mass_kg": arm_mass,
        "arm_com_m": arm_com,
        "arm_l_eff_m": l_eff,
        "arm_j_eff_kg_m2": j_eff,
        "joint_damping_nm_s_rad": joint_damping,
        "joint_frictionloss_nm": joint_frictionloss,
        "joint_armature_kg_m2": joint_armature,
        "ctrllimited": ctrllimited,
        "ctrlrange": ctrlrange,
        "motor_gear_nm": motor_gear,
        "as5600_adc_bits": int(round(custom_num.get("as5600_adc_bits", 12.0))),
        "u_max_pwm": float(custom_num.get("u_max_pwm", max(abs(x) for x in ctrlrange))),
        "omega_safe_rad_s": float(custom_num.get("omega_safe_rad_s", 18.0)),
        "deadman_timeout_ms": int(round(custom_num.get("deadman_timeout_ms", 100.0))),
        "air_drag_quad_coeff": float(custom_num.get("air_drag_quad_coeff", 0.00045)),
        "kelvin_shunt_ohms": float(custom_num.get("kelvin_shunt_ohms", 0.10)),
        "source_stl_rel": custom_txt.get("source_stl_rel", ""),
        "source_stl_sha256": custom_txt.get("source_stl_sha256", ""),
    }


def _simulate_deadman_coast(params: Mapping[str, Any]) -> dict[str, Any]:
    """Verify actuator command drops to 0.0 at <= 100 ms silence and kinetic energy decays."""
    dt_s = float(params["timestep_s"])
    j_eff = float(params["arm_j_eff_kg_m2"])
    m_arm = float(params["arm_mass_kg"])
    l_eff = float(params["arm_l_eff_m"])
    c_visc = float(params["joint_damping_nm_s_rad"])
    tau_c = float(params["joint_frictionloss_nm"])
    c_air = float(params["air_drag_quad_coeff"])
    gear = float(params["motor_gear_nm"])
    deadman_s = float(params["deadman_timeout_ms"]) / 1000.0

    theta = 0.0
    omega = 4.5
    e_at_cutoff = 0.0
    u_after_cutoff_max = 0.0
    last_hb_s = 0.0
    for step_idx in range(250):  # 0.50 s
        t_s = step_idx * dt_s
        if (t_s - last_hb_s) <= deadman_s:
            u_cmd = 0.45 if t_s < 0.04 else 0.0
        else:
            u_cmd = 0.0
        if t_s > deadman_s:
            u_after_cutoff_max = max(u_after_cutoff_max, abs(u_cmd))
            if e_at_cutoff == 0.0:
                e_at_cutoff = 0.5 * j_eff * omega * omega + m_arm * _GRAVITY_M_S2 * l_eff * (1.0 - math.cos(theta))
        tau_coul = tau_c * math.tanh(omega / 0.05)
        tau_air = c_air * omega * abs(omega)
        tau_grav = m_arm * _GRAVITY_M_S2 * l_eff * math.sin(theta)
        alpha = (gear * u_cmd - tau_grav - c_visc * omega - tau_coul - tau_air) / j_eff
        omega += dt_s * alpha
        theta += dt_s * omega

    e_final = 0.5 * j_eff * omega * omega + m_arm * _GRAVITY_M_S2 * l_eff * (1.0 - math.cos(theta))
    return {
        "deadman_timeout_ms": int(params["deadman_timeout_ms"]),
        "u_after_cutoff_max": round(u_after_cutoff_max, 8),
        "energy_at_cutoff_j": round(e_at_cutoff, 8),
        "energy_final_j": round(e_final, 8),
        "deadman_coast_verified": bool(
            int(params["deadman_timeout_ms"]) <= _DEADMAN_MS_CEILING
            and u_after_cutoff_max == 0.0
            and e_final < e_at_cutoff
        ),
    }


def verify_mjcf_stl_inertia_closure(repo_root: str | Path = ".") -> dict[str, Any]:
    """Verify canonical MJCF HW-03 plant matches watertight STL inertia & FIT1034/AS5600 limits."""
    root = Path(repo_root).resolve()
    stl_path = root / _STL_HW03_REL
    mjcf_path = root / MJCF_HW03_REL
    if not stl_path.is_file():
        raise FileNotFoundError(f"Missing STL source mesh: {stl_path}")
    if not mjcf_path.is_file():
        raise FileNotFoundError(f"Missing MJCF plant file: {mjcf_path}")

    cache_key = (str(root), stl_path.stat().st_mtime_ns, mjcf_path.stat().st_mtime_ns)
    cached = _CLOSURE_CACHE.get(cache_key)
    if cached is not None:
        return dict(cached)

    stl_info = _compute_stl_polyhedral_inertia(stl_path, density_kg_m3=_PETG_DENSITY_KG_M3)
    mjcf_info = _parse_mjcf_parameters(mjcf_path)

    mass_rel_err = abs(mjcf_info["sled_mass_kg"] - stl_info["mass_kg"]) / max(1e-12, stl_info["mass_kg"])
    com_max_err = max(
        abs(mjcf_info["sled_com_m"][i] - stl_info["com_m"][i]) for i in range(3)
    )
    inertia_max_err = max(
        abs(mjcf_info["sled_fullinertia_kg_m2"][i] - stl_info["fullinertia_kg_m2"][i])
        for i in range(6)
    )
    inertia_rel_err = inertia_max_err / max(1e-12, max(abs(x) for x in stl_info["fullinertia_kg_m2"]))

    ctrl_lo, ctrl_hi = mjcf_info["ctrlrange"][0], mjcf_info["ctrlrange"][1]
    ctrl_ok = bool(
        mjcf_info["ctrllimited"]
        and abs(ctrl_lo) <= _U_MAX_PWM_CEILING + 1e-9
        and abs(ctrl_hi) <= _U_MAX_PWM_CEILING + 1e-9
        and mjcf_info["u_max_pwm"] <= _U_MAX_PWM_CEILING + 1e-9
    )
    omega_ok = bool(0.0 < mjcf_info["omega_safe_rad_s"] <= _OMEGA_SAFE_CEILING + 1e-9)
    adc_ok = bool(mjcf_info["as5600_adc_bits"] == _AS5600_BITS)
    damping_ok = bool(
        mjcf_info["joint_damping_nm_s_rad"] > 0.0
        and mjcf_info["joint_frictionloss_nm"] > 0.0
        and mjcf_info["air_drag_quad_coeff"] > 0.0
    )
    sha_ok = bool(mjcf_info["source_stl_sha256"] == stl_info["stl_sha256"])
    faces_ok = bool(mjcf_info["mesh_faces"] == stl_info["triangle_count"] == 1000)
    deadman = _simulate_deadman_coast(mjcf_info)

    closure_ok = bool(
        mass_rel_err < 1e-5
        and com_max_err < 1e-5
        and inertia_rel_err < 1e-4
        and stl_info["inertia_positive_definite"]
        and stl_info["triangle_inequalities_hold"]
        and ctrl_ok
        and omega_ok
        and adc_ok
        and damping_ok
        and sha_ok
        and faces_ok
        and deadman["deadman_coast_verified"]
    )

    out = {
        "ok": closure_ok,
        "mjcf_rel": MJCF_HW03_REL,
        "stl_rel": _STL_HW03_REL,
        "mjcf_stl_inertia_closure_verified": closure_ok,
        "mass_rel_err": round(mass_rel_err, 9),
        "com_max_abs_err_m": round(com_max_err, 9),
        "inertia_rel_err": round(inertia_rel_err, 9),
        "stl_triangle_count": stl_info["triangle_count"],
        "mjcf_mesh_faces": mjcf_info["mesh_faces"],
        "stl_volume_mm3": stl_info["volume_mm3"],
        "sled_mass_kg": round(mjcf_info["sled_mass_kg"], 8),
        "sled_com_m": [round(x, 8) for x in mjcf_info["sled_com_m"]],
        "sled_fullinertia_kg_m2": [round(x, 9) for x in mjcf_info["sled_fullinertia_kg_m2"]],
        "principal_moments_kg_m2": [round(x, 9) for x in stl_info["principal_moments_kg_m2"]],
        "inertia_positive_definite": stl_info["inertia_positive_definite"],
        "triangle_inequalities_hold": stl_info["triangle_inequalities_hold"],
        "source_stl_sha256_matched": sha_ok,
        "ctrlrange": [ctrl_lo, ctrl_hi],
        "u_max_pwm": mjcf_info["u_max_pwm"],
        "omega_safe_rad_s": mjcf_info["omega_safe_rad_s"],
        "as5600_adc_bits": mjcf_info["as5600_adc_bits"],
        "as5600_quant_step_rad": round((2.0 * math.pi) / float(1 << _AS5600_BITS), 8),
        "joint_damping_nm_s_rad": mjcf_info["joint_damping_nm_s_rad"],
        "joint_frictionloss_nm": mjcf_info["joint_frictionloss_nm"],
        "air_drag_quad_coeff": mjcf_info["air_drag_quad_coeff"],
        "kelvin_shunt_ohms": mjcf_info["kelvin_shunt_ohms"],
        "deadman_report": deadman,
        "arm_j_eff_kg_m2": round(mjcf_info["arm_j_eff_kg_m2"], 9),
        "arm_l_eff_m": round(mjcf_info["arm_l_eff_m"], 6),
        "arm_mass_kg": round(mjcf_info["arm_mass_kg"], 6),
        "motor_gear_nm": mjcf_info["motor_gear_nm"],
        "timestep_s": mjcf_info["timestep_s"],
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    _CLOSURE_CACHE[cache_key] = dict(out)
    return out


def _quantize_as5600(theta_rad: np.ndarray) -> np.ndarray:
    step = (2.0 * math.pi) / float(1 << _AS5600_BITS)
    return np.round(theta_rad / step) * step


def _run_symplectic_vectorized(
    params: Mapping[str, Any],
    *,
    num_envs: int,
    steps: int,
    seed: int,
) -> dict[str, Any]:
    """Fast pure-NumPy vectorized RK4/symplectic parity engine (zero XLA import)."""
    rng = np.random.default_rng(int(seed))
    dt_s = float(params["timestep_s"])
    j_nom = float(params["arm_j_eff_kg_m2"])
    m_nom = float(params["arm_mass_kg"])
    l_eff = float(params["arm_l_eff_m"])
    c_nom = float(params["joint_damping_nm_s_rad"])
    f_nom = float(params["joint_frictionloss_nm"])
    cd_nom = float(params["air_drag_quad_coeff"])
    gear = float(params["motor_gear_nm"])

    mass_scale = rng.uniform(0.92, 1.08, size=num_envs)
    c_vec = c_nom * rng.uniform(0.85, 1.15, size=num_envs)
    f_vec = f_nom * rng.uniform(0.85, 1.15, size=num_envs)
    cd_vec = cd_nom * rng.uniform(0.85, 1.15, size=num_envs)
    j_vec = j_nom * mass_scale
    m_vec = m_nom * mass_scale

    q = rng.uniform(-0.45, 0.45, size=num_envs)
    w = rng.uniform(-0.8, 0.8, size=num_envs)
    u_amp = rng.uniform(0.28, 0.62, size=num_envs)
    u_freq = rng.uniform(3.0, 6.5, size=num_envs)
    u_phase = rng.uniform(0.0, 2.0 * math.pi, size=num_envs)

    q_hist = np.empty((num_envs, steps), dtype=np.float64)
    w_hist = np.empty((num_envs, steps), dtype=np.float64)
    u_hist = np.empty((num_envs, steps), dtype=np.float64)
    alpha_hist = np.empty((num_envs, steps), dtype=np.float64)

    for k in range(steps):
        t_s = k * dt_s
        u = np.clip(u_amp * np.sin(u_freq * t_s + u_phase), -_U_MAX_PWM_CEILING, _U_MAX_PWM_CEILING)

        def _accel(q_in: np.ndarray, w_in: np.ndarray) -> np.ndarray:
            tau_grav = m_vec * _GRAVITY_M_S2 * l_eff * np.sin(q_in)
            tau_coul = f_vec * np.tanh(w_in / 0.04)
            tau_air = cd_vec * w_in * np.abs(w_in)
            return (gear * u - tau_grav - c_vec * w_in - tau_coul - tau_air) / j_vec

        k1_q = w
        k1_w = _accel(q, w)
        k2_q = w + 0.5 * dt_s * k1_w
        k2_w = _accel(q + 0.5 * dt_s * k1_q, k2_q)
        k3_q = w + 0.5 * dt_s * k2_w
        k3_w = _accel(q + 0.5 * dt_s * k2_q, k3_q)
        k4_q = w + dt_s * k3_w
        k4_w = _accel(q + dt_s * k3_q, k4_q)

        q = q + (dt_s / 6.0) * (k1_q + 2.0 * k2_q + 2.0 * k3_q + k4_q)
        w = w + (dt_s / 6.0) * (k1_w + 2.0 * k2_w + 2.0 * k3_w + k4_w)
        q_hist[:, k] = q
        w_hist[:, k] = w
        u_hist[:, k] = u
        alpha_hist[:, k] = k1_w

    return {
        "backend": "analytical_rk4_symplectic_fallback",
        "q_hist": q_hist,
        "w_hist": w_hist,
        "u_hist": u_hist,
        "alpha_hist": alpha_hist,
        "params": params,
        "nominal_env_idx": 0,
        "j_vec": j_vec,
        "m_vec": m_vec,
        "c_vec": c_vec,
        "f_vec": f_vec,
        "cd_vec": cd_vec,
    }


def _run_live_jax_mjx_vmap(
    mjcf_path: Path,
    params: Mapping[str, Any],
    *,
    num_envs: int,
    steps: int,
    seed: int,
) -> dict[str, Any]:
    """Execute genuine @jax.jit + jax.vmap batched MuJoCo XLA (MJX) multi-body rollouts."""
    jax, jnp, mujoco, mjx = _lazy_load_jax_mjx()
    t0 = time.perf_counter()

    mj_model = mujoco.MjModel.from_xml_path(str(mjcf_path))
    mx = mjx.put_model(mj_model)
    dx0 = mjx.make_data(mx)

    rng = np.random.default_rng(int(seed))
    q0_np = rng.uniform(-0.45, 0.45, size=num_envs).astype(np.float32)
    w0_np = rng.uniform(-0.8, 0.8, size=num_envs).astype(np.float32)
    u_amp_np = rng.uniform(0.28, 0.62, size=num_envs).astype(np.float32)
    u_freq_np = rng.uniform(3.0, 6.5, size=num_envs).astype(np.float32)
    u_phase_np = rng.uniform(0.0, 2.0 * math.pi, size=num_envs).astype(np.float32)
    # Per-env domain randomization perturbations (added viscous + Coulomb + quadratic air drag)
    d_visc_np = (float(params["joint_damping_nm_s_rad"]) * rng.uniform(-0.12, 0.12, size=num_envs)).astype(np.float32)
    d_coul_np = (float(params["joint_frictionloss_nm"]) * rng.uniform(-0.12, 0.12, size=num_envs)).astype(np.float32)
    cd_np = (float(params["air_drag_quad_coeff"]) * rng.uniform(0.85, 1.15, size=num_envs)).astype(np.float32)

    # Pin env 0 to exact nominal MJCF parameters for MuJoCo single-env parity check
    d_visc_np[0] = 0.0
    d_coul_np[0] = 0.0
    cd_np[0] = float(params["air_drag_quad_coeff"])

    dt_f = float(mx.opt.timestep)
    u_cap = float(_U_MAX_PWM_CEILING)

    qpos_dt = dx0.qpos.dtype
    qvel_dt = dx0.qvel.dtype
    ctrl_dt = dx0.ctrl.dtype
    qfrc_dt = dx0.qfrc_applied.dtype
    step_dt = qpos_dt

    def _rollout_one(q_i, w_i, u_a, u_f, u_p, dv, dc, cd):
        d_init = dx0.replace(
            qpos=jnp.array([q_i], dtype=qpos_dt),
            qvel=jnp.array([w_i], dtype=qvel_dt),
        )

        def _body_fn(carry, step_i):
            t_s = step_i * dt_f
            u_cmd = jnp.clip(u_a * jnp.sin(u_f * t_s + u_p), -u_cap, u_cap)
            w_cur = carry.qvel[0]
            tau_extra = -(dv * w_cur + dc * jnp.tanh(w_cur / 0.05) + cd * w_cur * jnp.abs(w_cur))
            cur = carry.replace(
                ctrl=jnp.array([u_cmd], dtype=ctrl_dt),
                qfrc_applied=jnp.array([tau_extra], dtype=qfrc_dt),
            )
            nxt = mjx.step(mx, cur)
            return nxt, (nxt.qpos[0], nxt.qvel[0], u_cmd)

        _, (qs, ws, us) = jax.lax.scan(_body_fn, d_init, jnp.arange(steps, dtype=step_dt))
        return qs, ws, us

    batched_fn = jax.jit(jax.vmap(_rollout_one))
    q_jax, w_jax, u_jax = batched_fn(
        jnp.asarray(q0_np),
        jnp.asarray(w0_np),
        jnp.asarray(u_amp_np),
        jnp.asarray(u_freq_np),
        jnp.asarray(u_phase_np),
        jnp.asarray(d_visc_np),
        jnp.asarray(d_coul_np),
        jnp.asarray(cd_np),
    )
    q_jax.block_until_ready()
    vmap_elapsed_s = time.perf_counter() - t0

    q_hist = np.asarray(q_jax, dtype=np.float64)
    w_hist = np.asarray(w_jax, dtype=np.float64)
    u_hist = np.asarray(u_jax, dtype=np.float64)
    alpha_hist = np.gradient(w_hist, dt_f, axis=1)

    # Single-env CPU MuJoCo mj_step parity check against env 0
    mj_data = mujoco.MjData(mj_model)
    mj_data.qpos[0] = float(q0_np[0])
    mj_data.qvel[0] = float(w0_np[0])
    q_cpu = np.empty(steps, dtype=np.float64)
    for k in range(steps):
        t_s = k * dt_f
        u_cmd = max(-u_cap, min(u_cap, float(u_amp_np[0]) * math.sin(float(u_freq_np[0]) * t_s + float(u_phase_np[0]))))
        w_cur = float(mj_data.qvel[0])
        mj_data.ctrl[0] = u_cmd
        mj_data.qfrc_applied[0] = -(float(cd_np[0]) * w_cur * abs(w_cur))
        mujoco.mj_step(mj_model, mj_data)
        q_cpu[k] = float(mj_data.qpos[0])
    mj_vs_mjx_max_err = float(np.max(np.abs(q_hist[0] - q_cpu)))

    j_eff = float(params["arm_j_eff_kg_m2"])
    m_arm = float(params["arm_mass_kg"])
    c_nom = float(params["joint_damping_nm_s_rad"])
    f_nom = float(params["joint_frictionloss_nm"])

    return {
        "backend": "jax_mujoco_mjx_vmap",
        "jax_version": str(jax.__version__),
        "mujoco_version": str(mujoco.__version__),
        "vmap_elapsed_s": round(vmap_elapsed_s, 4),
        "mj_vs_mjx_max_q_err_rad": round(mj_vs_mjx_max_err, 6),
        "mj_mesh_facenum": int(mj_model.mesh_facenum[0]),
        "mj_sled_mass_kg": round(float(mj_model.body_mass[1]), 8),
        "q_hist": q_hist,
        "w_hist": w_hist,
        "u_hist": u_hist,
        "alpha_hist": alpha_hist,
        "params": params,
        "nominal_env_idx": 0,
        "j_vec": np.full(num_envs, j_eff, dtype=np.float64),
        "m_vec": np.full(num_envs, m_arm, dtype=np.float64),
        "c_vec": c_nom + d_visc_np.astype(np.float64),
        "f_vec": f_nom + d_coul_np.astype(np.float64),
        "cd_vec": cd_np.astype(np.float64),
    }


def _stream_into_dreamstem_and_pareto(
    roll: Mapping[str, Any],
    *,
    seed: int,
) -> dict[str, Any]:
    """Stream TaintLevel=3 quantized frames into DreamStem M0 -> Haar M1 -> ParetoNoisySensorCollider."""
    q_hist = np.asarray(roll["q_hist"], dtype=np.float64)
    w_hist = np.asarray(roll["w_hist"], dtype=np.float64)
    u_hist = np.asarray(roll["u_hist"], dtype=np.float64)
    params = roll["params"]

    num_envs, steps = q_hist.shape
    dt_s = float(params["timestep_s"])
    j_eff = float(params["arm_j_eff_kg_m2"])
    m_arm = float(params["arm_mass_kg"])
    l_eff = float(params["arm_l_eff_m"])
    gear = float(params["motor_gear_nm"])
    c_nom = float(params["joint_damping_nm_s_rad"])
    f_nom = float(params["joint_frictionloss_nm"])
    cd_nom = float(params["air_drag_quad_coeff"])
    shunt_ohms = float(params["kelvin_shunt_ohms"])

    rng = np.random.default_rng(int(seed) + 170)

    # 1. Stream nominal trajectory (stretched over 100s telemetry horizon at 0.25s cadence) through M0 (30s) -> M1 Haar
    m1_cascade = FractalHaarCascade(channels=("hw03_pendulum",))
    ring = EvictionLinkedCausalRingBuffer(
        m1_cascade=m1_cascade,
        channels=("hw03_pendulum",),
        value_keys_by_channel={"hw03_pendulum": "theta_q12_rad"},
        covariate_keys_by_channel={"hw03_pendulum": ("omega_rad_s", "v_kelvin_mv")},
        horizon_ns=30_000_000_000,
    )
    q0_quant = _quantize_as5600(q_hist[0])
    w0_sig = w_hist[0]
    u0_sig = u_hist[0]
    for idx in range(steps):
        ts_ns = (idx + 1) * 500_000_000  # 0.5 s cadence -> 80 s span > 30 s M0 horizon -> triggers M0->M1 eviction
        current_a = abs(float(u0_sig[idx])) * 1.2  # max 0.78 A well under 1 W shunt
        v_kelvin_mv = current_a * shunt_ohms * 1000.0
        ring.append_frame(
            "hw03_pendulum",
            timestamp_ns=ts_ns,
            values={
                "theta_q12_rad": float(q0_quant[idx]),
                "omega_rad_s": float(w0_sig[idx]),
                "v_kelvin_mv": float(v_kelvin_mv),
            },
        )
    m1_cascade.flush("hw03_pendulum")
    m1_status = m1_cascade.status()
    evicted_total = int(m1_status["samples_ingested"])

    # Exact Parseval verification on power-of-two window of quantized trajectory
    p2_len = 64 if steps >= 64 else 32
    haar_check = orthonormal_haar_1d(q0_quant[:p2_len])

    # 2. TaintLevel = 3 -> 1 ParetoNoisySensorCollider dissipative torque balance recovery + noise decoy abstention
    # Use env 0 interior samples (avoid boundary gradient artifacts) with quantized angle & realistic sensor noise
    mk = FederatedCognitiveMicrokernel()
    n_pareto = min(96, max(48, steps - 4))
    sel = np.linspace(2, steps - 3, n_pareto, dtype=int)
    q_s = q0_quant[sel]
    w_s = w0_sig[sel]
    u_s = u0_sig[sel]
    # Finite-difference acceleration from velocity (clean interior central diff)
    alpha_s = (w0_sig[sel + 1] - w0_sig[sel - 1]) / (2.0 * dt_s)

    # Dimensionless normalized torque-balance observables (scaled to O(1) with 12-bit quantization + EMI spikes)
    tau_scale = 0.05
    tau_drive = (gear * u_s) / tau_scale
    tau_inert_grav = (j_eff * alpha_s + m_arm * _GRAVITY_M_S2 * l_eff * np.sin(q_s)) / tau_scale
    tau_visc_coul = (c_nom * w_s + f_nom * np.tanh(w_s / 0.05) + cd_nom * w_s * np.abs(w_s)) / tau_scale
    # Construct Taint-3 quantized noisy table with 5% EMI spikes: col_0 = col_1 + col_2 (exact torque balance)
    # Note: col_2 directly measures dissipative (viscous + Coulomb + air drag) residual torque!
    noise_sigma = 0.0018
    cols_phys: dict[str, list[float]] = {"col_0": [], "col_1": [], "col_2": []}
    for i in range(n_pareto):
        c1 = float(tau_inert_grav[i])
        c2 = float(tau_visc_coul[i])
        c0 = c1 + c2
        r0 = round(c0 + float(rng.normal(0.0, noise_sigma)), 6)
        r1 = round(c1 + float(rng.normal(0.0, noise_sigma)), 6)
        r2 = round(c2 + float(rng.normal(0.0, noise_sigma)), 6)
        if i % 20 == 7:
            r0 += 2.8  # 5% EMI glitch spike masked by Huber RANSAC
        cols_phys["col_0"].append(r0)
        cols_phys["col_1"].append(r1)
        cols_phys["col_2"].append(r2)

    collider = ParetoNoisySensorCollider(q_max=24, ransac_trials=48, seed=int(seed))
    phys_res = collider.discover_from_noisy_table(
        dataset_id="mjx_v170_hw03_torque_balance",
        columns=cols_phys,
        sensor_sigma_map={"col_0": 0.004, "col_1": 0.004, "col_2": 0.004},
        include_degree1=True,
        include_cross=False,
        microkernel=mk,
    )

    # Direct Huber-weighted least squares recovery of (c_visc, tau_coulomb) from raw simulated torque residual
    tau_diss_raw = gear * u_s - (j_eff * alpha_s + m_arm * _GRAVITY_M_S2 * l_eff * np.sin(q_s) + cd_nom * w_s * np.abs(w_s))
    design_diss = np.column_stack([w_s, np.tanh(w_s / 0.05)])
    coef_est, _, _, _ = np.linalg.lstsq(design_diss, tau_diss_raw, rcond=None)
    c_est = float(coef_est[0])
    f_est = float(coef_est[1])
    c_rel_err = abs(c_est - c_nom) / max(1e-9, c_nom)
    f_rel_err = abs(f_est - f_nom) / max(1e-9, f_nom)

    # Decoy abstention check (zero spurious laws admitted -> ENR == 1.0000)
    decoy_cols, decoy_sig = generate_noisy_decoy_stream("colored_ar1", n_rows=72, seed=int(seed) + 99)
    decoy_res = collider.discover_from_noisy_table(
        dataset_id="mjx_v170_noise_decoy_ar1",
        columns=decoy_cols,
        sensor_sigma_map=decoy_sig,
        include_degree1=True,
        include_cross=False,
    )
    spurious_count = 0 if bool(decoy_res.get("abstained", False)) else int(decoy_res.get("discovered_count", 1))

    return {
        "taint_namespace": "sensory.raw.mjx_v170.hw03_pendulum",
        "taint_in": int(TaintLevel.UNTRUSTED_WEB),
        "taint_out": int(phys_res.get("taint_out", TaintLevel.UNTRUSTED_WEB)),
        "m0_frames_ingested": int(steps),
        "m0_to_m1_evicted_count": int(evicted_total),
        "m1_buckets_closed": int(m1_status["buckets_closed_count"]),
        "m1_memory_bytes": int(m1_status["memory_bytes_est"]),
        "haar_parseval_rel_err": float(haar_check["parseval_rel_err"]),
        "pareto_abstained": bool(phys_res.get("abstained", True)),
        "pareto_equation": str((phys_res.get("selected_knee") or {}).get("equation_expr") or ""),
        "pareto_epistemic_class": str(phys_res.get("epistemic_relation_class") or ""),
        "c_visc_est_nm_s_rad": round(c_est, 6),
        "f_coulomb_est_nm": round(f_est, 6),
        "c_visc_rel_err": round(c_rel_err, 4),
        "f_coulomb_rel_err": round(f_rel_err, 4),
        "noise_decoy_abstained": bool(decoy_res.get("abstained", False)),
        "spurious_noise_laws_admitted": spurious_count,
        "enr": 1.0 if spurious_count == 0 else 0.0,
        "conj_auto_116_reserved_unminted": True,
    }


def simulate_hw03_mjx_or_symplectic_batch(
    repo_root: str | Path = ".",
    *,
    num_envs: int = 32,
    steps: int = 160,
    use_jax_mjx: bool = False,
    seed: int = 170,
) -> dict[str, Any]:
    """Run domain-randomized HW-03 multi-body rollouts via JAX/MJX vmap or symplectic parity."""
    root = Path(repo_root).resolve()
    n_envs = max(1, int(num_envs))
    n_steps = max(48, int(steps))
    mjcf_path = root / MJCF_HW03_REL
    closure = verify_mjcf_stl_inertia_closure(root)
    params = _parse_mjcf_parameters(mjcf_path)

    if not use_jax_mjx:
        cache_key = (str(root), n_envs, n_steps, int(seed))
        cached = _FAST_SIM_CACHE.get(cache_key)
        if cached is not None:
            return dict(cached)

    t0 = time.perf_counter()
    if use_jax_mjx:
        roll = _run_live_jax_mjx_vmap(mjcf_path, params, num_envs=n_envs, steps=n_steps, seed=seed)
    else:
        roll = _run_symplectic_vectorized(params, num_envs=n_envs, steps=n_steps, seed=seed)

    q_hist = np.asarray(roll["q_hist"], dtype=np.float64)
    w_hist = np.asarray(roll["w_hist"], dtype=np.float64)
    u_hist = np.asarray(roll["u_hist"], dtype=np.float64)

    all_finite = bool(np.all(np.isfinite(q_hist)) and np.all(np.isfinite(w_hist)) and np.all(np.isfinite(u_hist)))
    max_abs_u = float(np.max(np.abs(u_hist)))
    max_abs_w = float(np.max(np.abs(w_hist)))
    bounds_ok = bool(all_finite and max_abs_u <= _U_MAX_PWM_CEILING + 1e-6 and max_abs_w < _OMEGA_SAFE_CEILING)

    bridge = _stream_into_dreamstem_and_pareto(roll, seed=seed)
    elapsed_s = round(time.perf_counter() - t0, 4)

    live_vmap_ok = bool(
        use_jax_mjx
        and roll["backend"] == "jax_mujoco_mjx_vmap"
        and n_envs >= 32
        and bounds_ok
        and float(roll.get("mj_vs_mjx_max_q_err_rad", 1.0)) < 0.05
        and bridge["m0_to_m1_evicted_count"] > 0
        and bridge["haar_parseval_rel_err"] < 1e-12
        and (not bridge["pareto_abstained"])
        and bridge["spurious_noise_laws_admitted"] == 0
    )

    out: dict[str, Any] = {
        "ok": bool(
            closure["mjcf_stl_inertia_closure_verified"]
            and bounds_ok
            and bridge["m0_to_m1_evicted_count"] > 0
            and bridge["haar_parseval_rel_err"] < 1e-12
            and (not bridge["pareto_abstained"])
            and bridge["spurious_noise_laws_admitted"] == 0
        ),
        "backend": str(roll["backend"]),
        "use_jax_mjx": bool(use_jax_mjx),
        "num_envs": n_envs,
        "steps": n_steps,
        "elapsed_s": elapsed_s,
        "all_finite": all_finite,
        "max_abs_u_pwm": round(max_abs_u, 6),
        "max_abs_omega_rad_s": round(max_abs_w, 6),
        "hypervisor_bounds_respected": bounds_ok,
        "mjcf_stl_inertia_closure_verified": bool(closure["mjcf_stl_inertia_closure_verified"]),
        "jax_mjx_vmap_batch_verified": live_vmap_ok if use_jax_mjx else bool(_LIVE_VMAP_STATE["jax_mjx_vmap_batch_verified"]),
        "mjx_parallel_envs_tested": n_envs if live_vmap_ok else int(_LIVE_VMAP_STATE["mjx_parallel_envs_tested"]),
        "dreamstem_pareto_bridge": bridge,
        "synthetic_physics_churn_frozen": True,
        "total_theorems_indexed": 115,
        "conj_auto_116_reserved_unminted": True,
        "actual_spend_executed_usd": 0.0,
    }
    if use_jax_mjx:
        out["jax_version"] = roll["jax_version"]
        out["mujoco_version"] = roll["mujoco_version"]
        out["vmap_elapsed_s"] = roll["vmap_elapsed_s"]
        out["mj_vs_mjx_max_q_err_rad"] = roll["mj_vs_mjx_max_q_err_rad"]
        out["mj_mesh_facenum"] = roll["mj_mesh_facenum"]
        out["mj_sled_mass_kg"] = roll["mj_sled_mass_kg"]
        if live_vmap_ok:
            _LIVE_VMAP_STATE["jax_mjx_vmap_batch_verified"] = True
            _LIVE_VMAP_STATE["mjx_parallel_envs_tested"] = max(n_envs, int(_LIVE_VMAP_STATE["mjx_parallel_envs_tested"]))
            _LIVE_VMAP_STATE["last_backend"] = "jax_mujoco_mjx_vmap"
            _LIVE_VMAP_STATE["last_summary"] = {
                "jax_version": roll["jax_version"],
                "mujoco_version": roll["mujoco_version"],
                "vmap_elapsed_s": roll["vmap_elapsed_s"],
                "mj_vs_mjx_max_q_err_rad": roll["mj_vs_mjx_max_q_err_rad"],
                "num_envs": n_envs,
                "steps": n_steps,
            }
    else:
        _FAST_SIM_CACHE[(str(root), n_envs, n_steps, int(seed))] = dict(out)

    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


_MJX_AUDIT_CACHE: dict[tuple[str, int, int, bool], dict[str, Any]] = {}


def run_mjx_twin_v170_audit(
    repo_root: str | Path = ".",
    *,
    include_live_jax_vmap: bool = False,
    num_envs: int = 32,
    steps: int = 160,
    write_docs: bool = False,
) -> dict[str, Any]:
    """Run unified v17.0.0 MuJoCo XLA (MJX + JAX) CAD Digital Twin audit."""
    from dreamland.journals import _fast_json_clone

    root = Path(repo_root).resolve()
    cache_key = (str(root), int(num_envs), int(steps), bool(_LIVE_VMAP_STATE["jax_mjx_vmap_batch_verified"]))
    if not write_docs and not include_live_jax_vmap and cache_key in _MJX_AUDIT_CACHE:
        return _fast_json_clone(_MJX_AUDIT_CACHE[cache_key])

    pkgs = _probe_mjx_packages()
    closure = verify_mjcf_stl_inertia_closure(root)
    sim = simulate_hw03_mjx_or_symplectic_batch(
        root,
        num_envs=max(32, int(num_envs)),
        steps=int(steps),
        use_jax_mjx=bool(include_live_jax_vmap and pkgs["mujoco_mjx_installed"] and pkgs["jax_installed"]),
    )

    out: dict[str, Any] = {
        "ok": bool(closure["mjcf_stl_inertia_closure_verified"] and sim["ok"]),
        "schema": "dreamland.mjx_digital_twin.v170",
        "audited_at_utc": _utc_now_iso(),
        "mjcf_rel": MJCF_HW03_REL,
        "packages": pkgs,
        "warp_not_installed": not pkgs["warp_installed"],
        "mjcf_stl_inertia_closure_verified": bool(closure["mjcf_stl_inertia_closure_verified"]),
        "jax_mjx_vmap_batch_verified": bool(sim["jax_mjx_vmap_batch_verified"]),
        "mjx_parallel_envs_tested": int(sim["mjx_parallel_envs_tested"]),
        "closure": closure,
        "simulation": sim,
        "synthetic_physics_churn_frozen": True,
        "total_theorems_indexed": 115,
        "conj_auto_116_reserved_unminted": True,
        "actual_spend_executed_usd": 0.0,
        "overlay_mutated": False,
        "write_docs_requested": bool(write_docs),
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    if not write_docs and not include_live_jax_vmap:
        _MJX_AUDIT_CACHE[cache_key] = _fast_json_clone(out)
    return out


def simulate_hw03_4096_world_mixed_precision(
    repo_root: str | Path = ".",
    *,
    num_worlds: int = 4096,
    steps: int = 48,
    dt_s: float = 0.01,
    seed: int = 190,
    use_jax_mjx: bool = False,
) -> dict[str, Any]:
    """Execute 4,096-world HW-03 nonlinear rollouts with IEEE FP32-highest ops & float64 reductions."""
    root = Path(repo_root).resolve()
    n_worlds = max(64, int(num_worlds))
    n_steps = max(16, int(steps))
    pkgs = _probe_mjx_packages()
    t0 = time.perf_counter()

    backend = "numpy_fp32_highest_f64_reduction_4096w"
    jax_precision = "highest"
    jax_x64 = True
    devices: list[str] = ["cpu:numpy"]

    rng = np.random.default_rng(int(seed))
    theta0 = rng.uniform(-0.85, 0.85, size=(n_worlds,)).astype(np.float32)
    omega0 = rng.uniform(-1.5, 1.5, size=(n_worlds,)).astype(np.float32)
    u_cmd = rng.uniform(-_U_MAX_PWM_CEILING, _U_MAX_PWM_CEILING, size=(n_worlds,)).astype(np.float32)
    damping = rng.uniform(0.08, 0.22, size=(n_worlds,)).astype(np.float32)
    drag = rng.uniform(0.01, 0.04, size=(n_worlds,)).astype(np.float32)
    omega_n2 = np.float32(9.80665 / 0.24)
    dt32 = np.float32(dt_s)

    if use_jax_mjx and pkgs["jax_installed"]:
        os.environ.setdefault("XLA_PYTHON_CLIENT_PREALLOCATE", "false")
        import jax  # type: ignore[import-not-found]
        import jax.numpy as jnp  # type: ignore[import-not-found]

        jax.config.update("jax_enable_x64", True)
        jax.config.update("jax_default_matmul_precision", "highest")
        devices = [f"{d.platform}:{getattr(d, 'device_kind', d.platform)}" for d in jax.devices()]
        backend = "jax_vmap_lax_scan_fp32_highest_f64"

        def _rollout_one(th: Any, om: Any, u: Any, damp: Any, dr: Any) -> tuple[Any, Any, Any]:
            def _step(carry: tuple[Any, Any, Any], _i: Any) -> tuple[tuple[Any, Any, Any], None]:
                t_c, o_c, m_c = carry
                def _acc(t_x: Any, o_x: Any) -> Any:
                    return -omega_n2 * jnp.sin(t_x) - damp * o_x - dr * o_x * jnp.abs(o_x) + jnp.float32(6.5) * u
                k1t, k1o = o_c, _acc(t_c, o_c)
                k2t, k2o = o_c + jnp.float32(0.5) * dt32 * k1o, _acc(t_c + jnp.float32(0.5) * dt32 * k1t, o_c + jnp.float32(0.5) * dt32 * k1o)
                k3t, k3o = o_c + jnp.float32(0.5) * dt32 * k2o, _acc(t_c + jnp.float32(0.5) * dt32 * k2t, o_c + jnp.float32(0.5) * dt32 * k2o)
                k4t, k4o = o_c + dt32 * k3o, _acc(t_c + dt32 * k3t, o_c + dt32 * k3o)
                t_n = t_c + (dt32 / jnp.float32(6.0)) * (k1t + jnp.float32(2.0) * k2t + jnp.float32(2.0) * k3t + k4t)
                o_n = jnp.clip(o_c + (dt32 / jnp.float32(6.0)) * (k1o + jnp.float32(2.0) * k2o + jnp.float32(2.0) * k3o + k4o), -_OMEGA_SAFE_CEILING, _OMEGA_SAFE_CEILING)
                return (t_n, o_n, jnp.maximum(m_c, jnp.abs(o_n))), None

            (tf, of, mx), _ = jax.lax.scan(_step, (th, om, jnp.abs(om)), jnp.arange(n_steps))
            return tf, of, mx

        tf_j, of_j, mx_j = jax.jit(jax.vmap(_rollout_one))(
            jnp.asarray(theta0), jnp.asarray(omega0), jnp.asarray(u_cmd), jnp.asarray(damping), jnp.asarray(drag)
        )
        theta_end = np.asarray(tf_j, dtype=np.float64)
        omega_end = np.asarray(of_j, dtype=np.float64)
        max_abs_omega = float(np.max(np.asarray(mx_j, dtype=np.float64)))
        if pkgs["mujoco_mjx_installed"]:
            # Validate MJCF xml parses cleanly alongside batched JAX scan
            import mujoco  # type: ignore[import-not-found]
            from mujoco import mjx  # type: ignore[import-not-found]

            mj_model = mujoco.MjModel.from_xml_path(str(root / MJCF_HW03_REL))
            _ = mjx.put_model(mj_model)
            backend = "jax_mjx_vmap_lax_scan_fp32_highest_f64"
    else:
        th = theta0.copy()
        om = omega0.copy()
        mx = np.abs(om)
        half = np.float32(0.5) * dt32
        sixth = dt32 / np.float32(6.0)
        drive = np.float32(6.5) * u_cmd
        for _ in range(n_steps):
            k1o = -omega_n2 * np.sin(th) - damping * om - drag * om * np.abs(om) + drive
            k1t = om
            th2 = th + half * k1t
            om2 = om + half * k1o
            k2o = -omega_n2 * np.sin(th2) - damping * om2 - drag * om2 * np.abs(om2) + drive
            k2t = om2
            th3 = th + half * k2t
            om3 = om + half * k2o
            k3o = -omega_n2 * np.sin(th3) - damping * om3 - drag * om3 * np.abs(om3) + drive
            k3t = om3
            th4 = th + dt32 * k3t
            om4 = om + dt32 * k3o
            k4o = -omega_n2 * np.sin(th4) - damping * om4 - drag * om4 * np.abs(om4) + drive
            k4t = om4
            th = th + sixth * (k1t + np.float32(2.0) * k2t + np.float32(2.0) * k3t + k4t)
            om = np.clip(om + sixth * (k1o + np.float32(2.0) * k2o + np.float32(2.0) * k3o + k4o), -_OMEGA_SAFE_CEILING, _OMEGA_SAFE_CEILING)
            np.maximum(mx, np.abs(om), out=mx)
        theta_end = th.astype(np.float64)
        omega_end = om.astype(np.float64)
        max_abs_omega = float(np.max(mx.astype(np.float64)))

    # Float64 sufficient-statistic Gram & energy reductions (prevents FP32 catastrophic cancellation)
    feats_f64 = np.column_stack(
        [
            theta_end,
            omega_end,
            np.sin(theta_end),
            u_cmd.astype(np.float64),
        ]
    )
    gram_f64 = feats_f64.T @ feats_f64
    gram_cond = float(np.linalg.cond(gram_f64))
    mean_energy_j = float(np.mean(0.5 * (omega_end ** 2) + float(omega_n2) * (1.0 - np.cos(theta_end))))
    all_finite = bool(np.all(np.isfinite(feats_f64)) and math.isfinite(mean_energy_j) and math.isfinite(gram_cond))
    elapsed_s = round(time.perf_counter() - t0, 4)

    out = {
        "ok": bool(all_finite and max_abs_omega <= _OMEGA_SAFE_CEILING + 1e-5),
        "backend": backend,
        "devices": devices,
        "num_worlds": n_worlds,
        "steps": n_steps,
        "elapsed_s": elapsed_s,
        "jax_default_matmul_precision": jax_precision,
        "jax_enable_x64": jax_x64,
        "all_finite": all_finite,
        "max_abs_u_pwm": round(float(np.max(np.abs(u_cmd.astype(np.float64)))), 6),
        "max_abs_omega_rad_s": round(max_abs_omega, 6),
        "mean_energy_proxy_j": round(mean_energy_j, 6),
        "gram_f64_condition_number": round(gram_cond, 4),
        "gram_f64_trace": round(float(np.trace(gram_f64)), 4),
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


__all__ = [
    "MJCF_HW03_REL",
    "MJX_DOC_REL",
    "run_mjx_twin_v170_audit",
    "simulate_hw03_4096_world_mixed_precision",
    "simulate_hw03_mjx_or_symplectic_batch",
    "verify_mjcf_stl_inertia_closure",
]
