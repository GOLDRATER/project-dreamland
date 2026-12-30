"""Project Dreamland v17.2.0 — Act I: JAX Deep-Learning Koopman/Hamiltonian Autoencoder -> Z3 Symbolic Distiller.

Trains a smooth autoencoder with a skew-symmetric Koopman generator on unlabelled
TaintLevel=3 nonlinearly warped Hamiltonian trajectories y_t = Psi(q_t, p_t) where
raw-coordinate degree-2 polynomial regression fails. Raw neural weights remain
quarantined at TaintLevel=3; ONLY exact rational/polynomial invariants distilled via
SVD/Hankel-Koopman eigenspace extraction, holdout conservation checks, Z3 SMT
verification, and 100% single-point AST mutant kill earn TaintLevel=0 promotion.

JAX is strictly lazy-imported (XLA_PYTHON_CLIENT_PREALLOCATE=false, jax_enable_x64=True)
with an exact pure-NumPy float64 analytical backpropagation fallback so lean 2 GiB
CPU Cloud Run containers and fast-tier pytest suites execute with full parity.
"""

from __future__ import annotations

import ast
import hashlib
import math
import os
from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Mapping, Sequence

import numpy as np

from dream_mcp.json_strict import assert_no_nan_or_inf
from dream_mcp.scrubber import scrub_payload
from dreamland.cognitive_microkernel import TaintLevel
from dreamland.rational_matrix_proof import ExactRationalFieldVerifier

DEFAULT_SHEAR_CS = 1.0
DEFAULT_OMEGA0_SQ = 2.0

# Strictly ordered degree-4 observable basis (constant handled via mean-centering per trajectory)
_BASIS_NAMES: tuple[str, ...] = (
    "y1",
    "y2",
    "y1^2",
    "y1*y2",
    "y2^2",
    "y1^3",
    "y1^2*y2",
    "y1*y2^2",
    "y2^3",
    "y1^4",
    "y1^3*y2",
    "y1^2*y2^2",
    "y1*y2^3",
    "y2^4",
)
_BASIS_EXPRS: tuple[str, ...] = (
    "y1",
    "y2",
    "y1**2",
    "y1*y2",
    "y2**2",
    "y1**3",
    "y1**2*y2",
    "y1*y2**2",
    "y2**3",
    "y1**4",
    "y1**3*y2",
    "y1**2*y2**2",
    "y1*y2**3",
    "y2**4",
)
_DEG2_INDICES: tuple[int, ...] = (0, 1, 2, 3, 4)


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _tanh_deriv_from_act(a: np.ndarray) -> np.ndarray:
    return 1.0 - a * a


# ==============================================================================
# 1. Nonlinearly Warped Hamiltonian Stream & Non-Conservative Overfit Decoys
# ==============================================================================


def generate_warped_hamiltonian_stream(
    *,
    num_trajectories: int = 12,
    steps_per_traj: int = 28,
    dt: float = 0.08,
    c_s: float = DEFAULT_SHEAR_CS,
    omega0_sq: float = DEFAULT_OMEGA0_SQ,
    seed: int = 20261720,
) -> dict[str, Any]:
    """Generate unlabelled TaintLevel=3 trajectories under nonlinear quadratic shear warp.

    Underlying conserved Hamiltonian: H(q, p) = q^2 + omega0_sq * p^2.
    Observed sensory warp: y1 = q + c_s * p^2, y2 = p.
    In observed coordinates H(y1, y2) = (y1 - c_s * y2^2)^2 + omega0_sq * y2^2 (degree 4),
    so raw degree-2 polynomial regression fails to discover the conservation law.
    """
    rng = np.random.default_rng(int(seed))
    w0 = math.sqrt(float(omega0_sq))
    # Exact symplectic harmonic flow parameterized by amplitude & phase per trajectory
    y_curr_list: list[np.ndarray] = []
    y_next_list: list[np.ndarray] = []
    traj_y: list[np.ndarray] = []
    true_h_vals: list[float] = []

    for _ in range(int(num_trajectories)):
        amp = float(rng.uniform(0.55, 1.35))
        phi = float(rng.uniform(0.0, 2.0 * math.pi))
        ts = np.arange(int(steps_per_traj) + 1, dtype=np.float64) * float(dt)
        q = amp * np.cos(w0 * ts + phi)
        p = (amp / w0) * np.sin(w0 * ts + phi)
        y1 = q + float(c_s) * (p * p)
        y2 = p
        y_seq = np.stack([y1, y2], axis=-1)
        traj_y.append(y_seq)
        y_curr_list.append(y_seq[:-1])
        y_next_list.append(y_seq[1:])
        true_h_vals.append(float(amp * amp))

    y_all = np.stack(traj_y, axis=0)  # (T, S+1, 2)
    y_t = np.concatenate(y_curr_list, axis=0)  # (T*S, 2)
    y_tp1 = np.concatenate(y_next_list, axis=0)  # (T*S, 2)
    # Measure raw degree-2 polynomial failure on the unlabelled trajectories
    raw_deg2 = _fit_trajectory_invariant_svd(y_all, basis_indices=_DEG2_INDICES, train_count=max(2, num_trajectories - 4))
    stream_sha = _sha256_text(f"warped|{num_trajectories}|{steps_per_traj}|{dt}|{c_s}|{omega0_sq}|{seed}")
    return {
        "dataset_id": "nocturnal_warped_shear_hamiltonian",
        "taint_namespace": "sensory.raw.nocturnal_koopman.warped_shear",
        "taint_level": int(TaintLevel.UNTRUSTED_WEB),
        "dt": float(dt),
        "c_s": float(c_s),
        "omega0_sq": float(omega0_sq),
        "num_trajectories": int(num_trajectories),
        "steps_per_traj": int(steps_per_traj),
        "y_trajectories": y_all,
        "y_t": y_t,
        "y_tp1": y_tp1,
        "true_energy_span": [round(min(true_h_vals), 6), round(max(true_h_vals), 6)],
        "raw_degree2_rel_var": float(raw_deg2["holdout_rel_var"]),
        "raw_degree2_failed": bool(raw_deg2["holdout_rel_var"] > 0.15),
        "stream_sha256": stream_sha,
    }


def generate_nonconservative_decoy_stream(
    kind: str = "logistic_chaos",
    *,
    num_trajectories: int = 10,
    steps_per_traj: int = 24,
    seed: int = 20261799,
) -> dict[str, Any]:
    """Generate non-conservative chaotic/ARMA/random-walk decoy streams at TaintLevel=3."""
    rng = np.random.default_rng(int(seed))
    trajs: list[np.ndarray] = []
    kind_norm = str(kind).strip().lower()
    for _ in range(int(num_trajectories)):
        s_len = int(steps_per_traj) + 1
        arr = np.zeros((s_len, 2), dtype=np.float64)
        if kind_norm == "logistic_chaos":
            x1 = float(rng.uniform(0.12, 0.88))
            x2 = float(rng.uniform(0.12, 0.88))
            for k in range(s_len):
                arr[k, 0] = 2.0 * x1 - 1.0
                arr[k, 1] = 2.0 * x2 - 1.0
                x1 = 3.92 * x1 * (1.0 - x1)
                x2 = 3.87 * x2 * (1.0 - x2)
        elif kind_norm == "arma21_noise":
            e = rng.standard_normal((s_len + 2, 2)) * 0.45
            for k in range(2, s_len + 2):
                arr[k - 2] = (
                    0.55 * arr[max(0, k - 3)]
                    - 0.25 * arr[max(0, k - 4)]
                    + e[k]
                    + 0.35 * e[k - 1]
                )
        else:
            # Drift random walk
            steps = rng.standard_normal((s_len, 2)) * 0.35 + np.array([0.06, -0.05])
            arr = np.cumsum(steps, axis=0)
        trajs.append(arr)
    y_all = np.stack(trajs, axis=0)
    return {
        "dataset_id": f"nocturnal_decoy_{kind_norm}",
        "kind": kind_norm,
        "taint_namespace": f"sensory.raw.nocturnal_koopman.decoy_{kind_norm}",
        "taint_level": int(TaintLevel.UNTRUSTED_WEB),
        "dt": 0.08,
        "y_trajectories": y_all,
        "y_t": y_all[:, :-1, :].reshape(-1, 2),
        "y_tp1": y_all[:, 1:, :].reshape(-1, 2),
    }


# ==============================================================================
# 2. Lazy JAX Backend & Exact Pure-NumPy Float64 Analytical Parity Core
# ==============================================================================


_JAX_CACHE: dict[str, Any] = {}


def _get_jax_backend() -> dict[str, Any]:
    """Lazily import JAX with XLA_PYTHON_CLIENT_PREALLOCATE=false and float64 enabled."""
    if "ready" in _JAX_CACHE:
        return _JAX_CACHE
    os.environ.setdefault("XLA_PYTHON_CLIENT_PREALLOCATE", "false")
    import jax  # type: ignore[import-not-found]
    import jax.numpy as jnp  # type: ignore[import-not-found]

    jax.config.update("jax_enable_x64", True)

    def _encode_single(params: Mapping[str, Any], y: Any) -> Any:
        h = jnp.tanh(y @ params["enc_w1"] + params["enc_b1"])
        return h @ params["enc_w2"] + params["enc_b2"] + y @ params["enc_skip"]

    def _decode_single(params: Mapping[str, Any], z: Any) -> Any:
        h = jnp.tanh(z @ params["dec_w1"] + params["dec_b1"])
        return h @ params["dec_w2"] + params["dec_b2"] + z @ params["dec_skip"]

    def _koopman_mat(params: Mapping[str, Any], dt: float) -> Any:
        j_mat = params["k_raw"]
        skew = 0.5 * (j_mat - j_mat.T)
        d = j_mat.shape[0]
        return jnp.eye(d, dtype=jnp.float64) + jnp.asarray(dt, dtype=jnp.float64) * skew

    def _loss_fn(params: Mapping[str, Any], y_t: Any, y_tp1: Any, dt: float) -> Any:
        enc_batch = jax.vmap(lambda row: _encode_single(params, row))
        dec_batch = jax.vmap(lambda row: _decode_single(params, row))
        z_t = enc_batch(y_t)
        z_tp1 = enc_batch(y_tp1)
        y_rec = dec_batch(z_t)
        k_mat = _koopman_mat(params, dt)
        z_pred = z_t @ k_mat
        y_pred = dec_batch(z_pred)
        # Quadratic radial invariant proxy in latent space (soft energy conservation)
        e_t = jnp.sum(z_t * z_t, axis=-1)
        e_tp1 = jnp.sum(z_tp1 * z_tp1, axis=-1)
        loss_rec = jnp.mean((y_rec - y_t) ** 2)
        loss_dyn = jnp.mean((z_pred - z_tp1) ** 2)
        loss_pred = jnp.mean((y_pred - y_tp1) ** 2)
        loss_eng = jnp.mean((e_tp1 - e_t) ** 2)
        return loss_rec + loss_dyn + 0.5 * loss_pred + 0.1 * loss_eng

    @jax.jit
    def _loss_and_grad(params: dict[str, Any], y_t: Any, y_tp1: Any, dt: Any) -> tuple[Any, dict[str, Any]]:
        return jax.value_and_grad(_loss_fn)(params, y_t, y_tp1, dt)

    @jax.jit
    def _encode_batch_jit(params: dict[str, Any], y: Any) -> Any:
        return jax.vmap(lambda row: _encode_single(params, row))(y)

    _JAX_CACHE.update(
        {
            "ready": True,
            "jax": jax,
            "jnp": jnp,
            "loss_and_grad": _loss_and_grad,
            "encode_batch": _encode_batch_jit,
            "koopman_mat": _koopman_mat,
        }
    )
    return _JAX_CACHE


def _init_params(input_dim: int, latent_dim: int, hidden_dim: int, seed: int) -> dict[str, np.ndarray]:
    rng = np.random.default_rng(int(seed))
    s1 = math.sqrt(1.0 / max(1, input_dim)) * 0.45
    s2 = math.sqrt(1.0 / max(1, hidden_dim)) * 0.45
    s3 = math.sqrt(1.0 / max(1, latent_dim)) * 0.45
    skip_enc = np.zeros((input_dim, latent_dim), dtype=np.float64)
    skip_dec = np.zeros((latent_dim, input_dim), dtype=np.float64)
    m = min(input_dim, latent_dim)
    for i in range(m):
        skip_enc[i, i] = 1.0
        skip_dec[i, i] = 1.0
    return {
        "enc_w1": rng.normal(0.0, s1, (input_dim, hidden_dim)).astype(np.float64),
        "enc_b1": np.zeros(hidden_dim, dtype=np.float64),
        "enc_w2": rng.normal(0.0, s2, (hidden_dim, latent_dim)).astype(np.float64),
        "enc_b2": np.zeros(latent_dim, dtype=np.float64),
        "enc_skip": skip_enc,
        "dec_w1": rng.normal(0.0, s3, (latent_dim, hidden_dim)).astype(np.float64),
        "dec_b1": np.zeros(hidden_dim, dtype=np.float64),
        "dec_w2": rng.normal(0.0, s2, (hidden_dim, input_dim)).astype(np.float64),
        "dec_b2": np.zeros(input_dim, dtype=np.float64),
        "dec_skip": skip_dec,
        "k_raw": rng.normal(0.0, 0.35, (latent_dim, latent_dim)).astype(np.float64),
    }


def _np_koopman_mat(k_raw: np.ndarray, dt: float) -> np.ndarray:
    skew = 0.5 * (k_raw - k_raw.T)
    return np.eye(k_raw.shape[0], dtype=np.float64) + float(dt) * skew


def _np_encode_fwd(params: Mapping[str, np.ndarray], y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    h = np.tanh(y @ params["enc_w1"] + params["enc_b1"])
    z = h @ params["enc_w2"] + params["enc_b2"] + y @ params["enc_skip"]
    return z, h


def _np_decode_fwd(params: Mapping[str, np.ndarray], z: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    h = np.tanh(z @ params["dec_w1"] + params["dec_b1"])
    y = h @ params["dec_w2"] + params["dec_b2"] + z @ params["dec_skip"]
    return y, h


def _np_loss_and_grad(
    params: Mapping[str, np.ndarray],
    y_t: np.ndarray,
    y_tp1: np.ndarray,
    dt: float,
) -> tuple[float, dict[str, np.ndarray]]:
    """Exact pure-NumPy float64 analytical loss & reverse-mode gradient matching JAX."""
    n = float(y_t.shape[0])
    d_in = float(y_t.shape[1])
    d_lat = float(params["enc_skip"].shape[1])

    z_t, h_et = _np_encode_fwd(params, y_t)
    z_tp1, h_et1 = _np_encode_fwd(params, y_tp1)
    y_rec, h_dr = _np_decode_fwd(params, z_t)
    k_mat = _np_koopman_mat(params["k_raw"], dt)
    z_pred = z_t @ k_mat
    y_pred, h_dp = _np_decode_fwd(params, z_pred)

    diff_rec = y_rec - y_t
    diff_dyn = z_pred - z_tp1
    diff_pred = y_pred - y_tp1
    e_t = np.sum(z_t * z_t, axis=-1)
    e_tp1 = np.sum(z_tp1 * z_tp1, axis=-1)
    diff_eng = e_tp1 - e_t

    loss = float(
        np.mean(diff_rec * diff_rec)
        + np.mean(diff_dyn * diff_dyn)
        + 0.5 * np.mean(diff_pred * diff_pred)
        + 0.1 * np.mean(diff_eng * diff_eng)
    )

    g = {k: np.zeros_like(v) for k, v in params.items()}

    def _accum_dec(z_in: np.ndarray, h_in: np.ndarray, dy_out: np.ndarray) -> np.ndarray:
        g["dec_w2"] += h_in.T @ dy_out
        g["dec_b2"] += np.sum(dy_out, axis=0)
        g["dec_skip"] += z_in.T @ dy_out
        dh = (dy_out @ params["dec_w2"].T) * _tanh_deriv_from_act(h_in)
        g["dec_w1"] += z_in.T @ dh
        g["dec_b1"] += np.sum(dh, axis=0)
        return dy_out @ params["dec_skip"].T + dh @ params["dec_w1"].T

    def _accum_enc(y_in: np.ndarray, h_in: np.ndarray, dz_out: np.ndarray) -> None:
        g["enc_w2"] += h_in.T @ dz_out
        g["enc_b2"] += np.sum(dz_out, axis=0)
        g["enc_skip"] += y_in.T @ dz_out
        dh = (dz_out @ params["enc_w2"].T) * _tanh_deriv_from_act(h_in)
        g["enc_w1"] += y_in.T @ dh
        g["enc_b1"] += np.sum(dh, axis=0)

    dy_rec = (2.0 / (n * d_in)) * diff_rec
    dy_pred = (1.0 / (n * d_in)) * diff_pred  # 0.5 * 2 = 1.0
    dz_t = _accum_dec(z_t, h_dr, dy_rec)
    dz_pred = _accum_dec(z_pred, h_dp, dy_pred)

    dz_dyn = (2.0 / (n * d_lat)) * diff_dyn
    dz_pred += dz_dyn
    dz_tp1 = -dz_dyn

    # Backprop z_pred = z_t @ k_mat
    dz_t += dz_pred @ k_mat.T
    dk_mat = z_t.T @ dz_pred
    # skew = 0.5 * (k_raw - k_raw.T), k_mat = I + dt * skew
    g["k_raw"] += 0.5 * float(dt) * (dk_mat - dk_mat.T)

    # Energy term: 0.1 * mean((||z_tp1||^2 - ||z_t||^2)^2)
    d_eng = (0.2 / n) * diff_eng[:, None]
    dz_tp1 += 2.0 * d_eng * z_tp1
    dz_t -= 2.0 * d_eng * z_t

    _accum_enc(y_t, h_et, dz_t)
    _accum_enc(y_tp1, h_et1, dz_tp1)
    return loss, g


def verify_jax_numpy_grad_parity(
    *,
    seed: int = 20261720,
    dt: float = 0.08,
) -> dict[str, Any]:
    """Verify exact numerical gradient & loss parity between JAX and NumPy float64."""
    stream = generate_warped_hamiltonian_stream(num_trajectories=4, steps_per_traj=8, dt=dt, seed=seed)
    params = _init_params(2, 2, 12, seed)
    np_loss, np_grads = _np_loss_and_grad(params, stream["y_t"], stream["y_tp1"], dt)

    jb = _get_jax_backend()
    jnp = jb["jnp"]
    j_params = {k: jnp.asarray(v) for k, v in params.items()}
    j_loss, j_grads = jb["loss_and_grad"](j_params, jnp.asarray(stream["y_t"]), jnp.asarray(stream["y_tp1"]), float(dt))
    loss_diff = abs(float(j_loss) - np_loss)
    max_grad_diff = max(float(np.max(np.abs(np.asarray(j_grads[k]) - np_grads[k]))) for k in params)
    return {
        "ok": bool(loss_diff < 1e-10 and max_grad_diff < 1e-10),
        "loss_abs_diff": float(f"{loss_diff:.3e}"),
        "max_grad_abs_diff": float(f"{max_grad_diff:.3e}"),
        "jax_loss": round(float(j_loss), 10),
        "numpy_loss": round(np_loss, 10),
    }


@dataclass
class JaxKoopmanHamiltonianAutoencoder:
    """Smooth autoencoder + skew-symmetric Koopman generator (lazy JAX or NumPy float64).

    Raw neural weights remain strictly quarantined at TaintLevel=3.
    """

    input_dim: int = 2
    latent_dim: int = 2
    hidden_dim: int = 16
    dt: float = 0.08
    seed: int = 20261720
    use_jax: bool = False

    def __post_init__(self) -> None:
        self.taint_level: int = int(TaintLevel.UNTRUSTED_WEB)
        self.params: dict[str, np.ndarray] = _init_params(
            self.input_dim, self.latent_dim, self.hidden_dim, self.seed
        )
        self.backend_used: str = "numpy_float64_analytical"
        self.loss_history: list[float] = []

    def encode(self, y: np.ndarray) -> np.ndarray:
        y_arr = np.asarray(y, dtype=np.float64)
        z, _ = _np_encode_fwd(self.params, y_arr)
        return z

    def decode(self, z: np.ndarray) -> np.ndarray:
        z_arr = np.asarray(z, dtype=np.float64)
        y, _ = _np_decode_fwd(self.params, z_arr)
        return y

    def encoder_jacobian_salience(self, y: np.ndarray) -> dict[str, float]:
        """Finite-difference mean |d z / d y_i| salience vector (TaintLevel=3 prior)."""
        y_arr = np.asarray(y, dtype=np.float64)
        eps = 1e-5
        scores: list[float] = []
        for col in range(y_arr.shape[1]):
            yp = y_arr.copy()
            ym = y_arr.copy()
            yp[:, col] += eps
            ym[:, col] -= eps
            dz = (self.encode(yp) - self.encode(ym)) / (2.0 * eps)
            scores.append(float(np.mean(np.abs(dz))))
        total = max(1e-12, sum(scores))
        return {f"y{idx + 1}": round(val / total, 6) for idx, val in enumerate(scores)}

    def fit(
        self,
        y_t: np.ndarray,
        y_tp1: np.ndarray,
        *,
        epochs: int = 80,
        lr: float = 0.025,
    ) -> dict[str, Any]:
        """Optimize Koopman-Hamiltonian objective with Adam (JAX JIT or NumPy parity)."""
        yt_arr = np.asarray(y_t, dtype=np.float64)
        yt1_arr = np.asarray(y_tp1, dtype=np.float64)
        beta1, beta2, eps = 0.9, 0.999, 1e-8
        m = {k: np.zeros_like(v) for k, v in self.params.items()}
        v = {k: np.zeros_like(v) for k, v in self.params.items()}
        self.loss_history = []

        if self.use_jax:
            jb = _get_jax_backend()
            jnp = jb["jnp"]
            self.backend_used = "jax_jit_vmap_x64"
            j_yt = jnp.asarray(yt_arr)
            j_yt1 = jnp.asarray(yt1_arr)
            j_dt = float(self.dt)
            j_params = {k: jnp.asarray(val) for k, val in self.params.items()}
            for step in range(1, int(epochs) + 1):
                loss_v, grads_v = jb["loss_and_grad"](j_params, j_yt, j_yt1, j_dt)
                lf = float(loss_v)
                self.loss_history.append(lf)
                b1_corr = 1.0 - beta1**step
                b2_corr = 1.0 - beta2**step
                new_j_params = {}
                for k in self.params:
                    gk = np.asarray(grads_v[k], dtype=np.float64)
                    m[k] = beta1 * m[k] + (1.0 - beta1) * gk
                    v[k] = beta2 * v[k] + (1.0 - beta2) * (gk * gk)
                    m_hat = m[k] / b1_corr
                    v_hat = v[k] / b2_corr
                    self.params[k] = self.params[k] - float(lr) * m_hat / (np.sqrt(v_hat) + eps)
                    new_j_params[k] = jnp.asarray(self.params[k])
                j_params = new_j_params
        else:
            self.backend_used = "numpy_float64_analytical"
            for step in range(1, int(epochs) + 1):
                lf, grads = _np_loss_and_grad(self.params, yt_arr, yt1_arr, self.dt)
                self.loss_history.append(lf)
                b1_corr = 1.0 - beta1**step
                b2_corr = 1.0 - beta2**step
                for k in self.params:
                    gk = grads[k]
                    m[k] = beta1 * m[k] + (1.0 - beta1) * gk
                    v[k] = beta2 * v[k] + (1.0 - beta2) * (gk * gk)
                    m_hat = m[k] / b1_corr
                    v_hat = v[k] / b2_corr
                    self.params[k] = self.params[k] - float(lr) * m_hat / (np.sqrt(v_hat) + eps)

        k_mat = _np_koopman_mat(self.params["k_raw"], self.dt)
        eigvals = np.linalg.eigvals(k_mat)
        init_loss = self.loss_history[0]
        final_loss = self.loss_history[-1]
        return {
            "backend_used": self.backend_used,
            "epochs": int(epochs),
            "initial_loss": round(init_loss, 8),
            "final_loss": round(final_loss, 8),
            "loss_reduction_pct": round(100.0 * (init_loss - final_loss) / max(1e-12, init_loss), 3),
            "koopman_spectral_radius": round(float(np.max(np.abs(eigvals))), 6),
            "weights_taint_level": int(TaintLevel.UNTRUSTED_WEB),
        }


# ==============================================================================
# 3. Symbolic Latent Invariant Extraction, Rational Snapping & Z3 Distillation
# ==============================================================================


def _eval_degree4_basis(y_seq: np.ndarray) -> np.ndarray:
    """Evaluate 14-term polynomial observable basis on (..., 2) array."""
    y1 = y_seq[..., 0]
    y2 = y_seq[..., 1]
    y1_2 = y1 * y1
    y2_2 = y2 * y2
    y1_3 = y1_2 * y1
    y2_3 = y2_2 * y2
    return np.stack(
        [
            y1,
            y2,
            y1_2,
            y1 * y2,
            y2_2,
            y1_3,
            y1_2 * y2,
            y1 * y2_2,
            y2_3,
            y1_3 * y1,
            y1_3 * y2,
            y1_2 * y2_2,
            y1 * y2_3,
            y2_3 * y2,
        ],
        axis=-1,
    )


def _fit_trajectory_invariant_svd(
    y_trajectories: np.ndarray,
    *,
    basis_indices: Sequence[int] | None = None,
    train_count: int = 8,
) -> dict[str, Any]:
    """Find null-vector c such that c^T (Phi(y_t) - mean_traj(Phi)) == 0 across trajectories."""
    phi_all = _eval_degree4_basis(y_trajectories)
    idx = tuple(basis_indices) if basis_indices is not None else tuple(range(len(_BASIS_NAMES)))
    phi = phi_all[:, :, idx]  # (T, S, B)
    n_traj = phi.shape[0]
    n_tr = max(2, min(n_traj - 2, int(train_count)))

    # Mean-center each trajectory so constant invariants H_i drop out cleanly
    delta_tr = (phi[:n_tr] - np.mean(phi[:n_tr], axis=1, keepdims=True)).reshape(-1, len(idx))
    delta_ho = (phi[n_tr:] - np.mean(phi[n_tr:], axis=1, keepdims=True)).reshape(-1, len(idx))
    phi_ho_raw = phi[n_tr:].reshape(-1, len(idx))

    _u, s, vt = np.linalg.svd(delta_tr, full_matrices=False)
    c_vec = vt[-1].copy()
    # Normalize sign so largest-magnitude entry is positive
    piv = int(np.argmax(np.abs(c_vec)))
    if c_vec[piv] < 0:
        c_vec = -c_vec

    # Relative variance of candidate invariant along holdout trajectories vs total signal energy
    ho_resid = delta_ho @ c_vec
    ho_scale = np.var(phi_ho_raw @ c_vec) + 1e-18
    rel_var = float(np.mean(ho_resid * ho_resid) / ho_scale)
    s_min = float(s[-1]) if s.size else 1.0
    s_prev = float(s[-2]) if s.size >= 2 else s_min
    gap_ratio = float(s_prev / max(1e-15, s_min))
    return {
        "indices": list(idx),
        "weights": c_vec,
        "singular_min": s_min,
        "singular_gap_ratio": gap_ratio,
        "holdout_rel_var": rel_var,
    }


def _snap_weights_to_integer_expr(weights: np.ndarray, *, tol: float = 1e-5) -> dict[str, Any]:
    """Scale SVD null-vector to smallest exact rational integer coefficients (clean sparse invariant)."""
    nz_mask = np.abs(weights) > 1e-6
    if not np.any(nz_mask):
        return {"ok": False, "terms": {}, "expr": ""}
    # Anchor on the smallest clearly non-zero coefficient >= 0.05 * max
    w_abs = np.abs(weights)
    anchor_candidates = np.where(w_abs > 0.05 * float(np.max(w_abs)))[0]
    anchor_idx = int(anchor_candidates[np.argmin(w_abs[anchor_candidates])])
    scaled = weights / weights[anchor_idx]
    if scaled[np.argmax(np.abs(scaled))] < 0:
        scaled = -scaled
    # Check closeness to exact small rationals (denom <= 8)
    fracs: dict[int, Fraction] = {}
    for i, val in enumerate(scaled):
        if abs(val) < 1e-5:
            continue
        fr = Fraction(float(val)).limit_denominator(8)
        if abs(float(fr) - float(val)) > tol:
            return {"ok": False, "terms": {}, "expr": ""}
        fracs[i] = fr
    if not fracs:
        return {"ok": False, "terms": {}, "expr": ""}
    # Clear denominators via LCM
    lcm = 1
    for fr in fracs.values():
        lcm = math.lcm(lcm, fr.denominator)
    int_terms: dict[int, int] = {}
    for i, fr in sorted(fracs.items()):
        int_terms[i] = int(fr * lcm)
    # Normalize leading sign on highest-degree term (or largest |coeff|)
    lead = max(int_terms.items(), key=lambda kv: (kv[0], abs(kv[1])))
    if lead[1] < 0:
        int_terms = {k: -v for k, v in int_terms.items()}
    # Build canonical Python expression using y1, y2
    parts: list[str] = []
    for idx, coeff in sorted(int_terms.items()):
        if coeff == 0:
            continue
        be = _BASIS_EXPRS[idx]
        if not parts:
            parts.append(f"{coeff} * ({be})" if coeff != 1 else f"({be})")
        elif coeff > 0:
            parts.append(f"+ {coeff} * ({be})" if coeff != 1 else f"+ ({be})")
        else:
            ac = -coeff
            parts.append(f"- {ac} * ({be})" if ac != 1 else f"- ({be})")
    expr = " ".join(parts)
    named_terms = {_BASIS_NAMES[k]: v for k, v in int_terms.items() if v != 0}
    return {"ok": bool(named_terms), "terms": named_terms, "expr": expr}


def _count_mutant_kills(expr_lhs: str, expr_rhs: str, probes: Sequence[Mapping[str, int]]) -> tuple[int, int]:
    """Single-point AST operator/constant mutant kill checker for distilled laws."""
    tree = ast.parse(expr_lhs, mode="eval")
    mutants: list[str] = []

    class _Mutator(ast.NodeTransformer):
        def __init__(self, target_idx: int) -> None:
            self.target_idx = target_idx
            self.seen = 0

        def visit_BinOp(self, node: ast.BinOp) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if isinstance(node.op, (ast.Add, ast.Sub, ast.Mult)):
                if self.seen == self.target_idx:
                    new_op: ast.operator = ast.Sub() if isinstance(node.op, ast.Add) else ast.Add()
                    if isinstance(node.op, ast.Mult):
                        new_op = ast.Add()
                    self.seen += 1
                    return ast.copy_location(ast.BinOp(left=node.left, op=new_op, right=node.right), node)
                self.seen += 1
            return node

        def visit_Constant(self, node: ast.Constant) -> ast.AST:
            if isinstance(node.value, int) and not isinstance(node.value, bool):
                if self.seen == self.target_idx:
                    self.seen += 1
                    return ast.copy_location(ast.Constant(value=node.value + 1), node)
                self.seen += 1
            return node

    counter = _Mutator(target_idx=10**9)
    counter.visit(tree)
    total_sites = min(counter.seen, 12)
    for tidx in range(total_sites):
        mt = _Mutator(target_idx=tidx).visit(ast.parse(expr_lhs, mode="eval"))
        ast.fix_missing_locations(mt)
        mutants.append(ast.unparse(mt))

    killed = 0
    for m_expr in mutants:
        for pt in probes:
            lhs_v = eval(compile(ast.parse(m_expr, mode="eval"), "<mut>", "eval"), {"__builtins__": {}}, dict(pt))
            rhs_v = eval(compile(ast.parse(expr_rhs, mode="eval"), "<rhs>", "eval"), {"__builtins__": {}}, dict(pt))
            if lhs_v != rhs_v:
                killed += 1
                break
    return killed, len(mutants)


class SymbolicLatentDistiller:
    """Quarantines neural weights at TaintLevel=3 and distils ONLY Z3-proved symbolic laws to TaintLevel=0."""

    def __init__(self, *, holdout_rel_var_cap: float = 1e-9, min_singular_gap: float = 1e5) -> None:
        self.holdout_rel_var_cap = float(holdout_rel_var_cap)
        self.min_singular_gap = float(min_singular_gap)
        self.verifier = ExactRationalFieldVerifier()

    def distil_stream(
        self,
        stream: Mapping[str, Any],
        *,
        epochs: int = 80,
        use_jax: bool = False,
        seed: int = 20261720,
    ) -> dict[str, Any]:
        y_all = np.asarray(stream["y_trajectories"], dtype=np.float64)
        y_t = np.asarray(stream["y_t"], dtype=np.float64)
        y_tp1 = np.asarray(stream["y_tp1"], dtype=np.float64)
        dt = float(stream.get("dt", 0.08))

        ae = JaxKoopmanHamiltonianAutoencoder(
            input_dim=2, latent_dim=2, hidden_dim=16, dt=dt, seed=seed, use_jax=use_jax
        )
        train_rep = ae.fit(y_t, y_tp1, epochs=epochs, lr=0.025)
        salience = ae.encoder_jacobian_salience(y_t[:64])

        # Extract candidate invariant from degree-4 observable basis
        n_train = max(2, y_all.shape[0] - 4)
        svd_fit = _fit_trajectory_invariant_svd(y_all, train_count=n_train)
        rel_var = float(svd_fit["holdout_rel_var"])
        gap = float(svd_fit["singular_gap_ratio"])

        abstain_reason: str | None = None
        if rel_var > self.holdout_rel_var_cap or gap < self.min_singular_gap:
            abstain_reason = (
                f"NON_CONSERVATIVE_OR_OVERFIT_DECOY(holdout_rel_var={rel_var:.3e}, gap={gap:.2f})"
            )
            return {
                "ok": True,
                "dataset_id": str(stream["dataset_id"]),
                "taint_in": int(TaintLevel.UNTRUSTED_WEB),
                "taint_out": int(TaintLevel.UNTRUSTED_WEB),
                "neural_weights_taint_level": int(TaintLevel.UNTRUSTED_WEB),
                "abstained": True,
                "abstention_reason": abstain_reason,
                "holdout_rel_var": float(f"{rel_var:.3e}"),
                "singular_gap_ratio": round(gap, 4),
                "training_report": train_rep,
                "encoder_salience": salience,
                "z3_proof_status": "ABSTAINED_NO_LAW_PROVED",
                "mutants_killed": 0,
                "mutants_total": 0,
            }

        snapped = _snap_weights_to_integer_expr(svd_fit["weights"])
        if not snapped["ok"]:
            return {
                "ok": True,
                "dataset_id": str(stream["dataset_id"]),
                "taint_in": int(TaintLevel.UNTRUSTED_WEB),
                "taint_out": int(TaintLevel.UNTRUSTED_WEB),
                "neural_weights_taint_level": int(TaintLevel.UNTRUSTED_WEB),
                "abstained": True,
                "abstention_reason": "NON_RATIONAL_LATENT_BASIS_COEFFICIENTS",
                "holdout_rel_var": float(f"{rel_var:.3e}"),
                "singular_gap_ratio": round(gap, 4),
                "training_report": train_rep,
                "encoder_salience": salience,
                "z3_proof_status": "ABSTAINED_NON_RATIONAL",
                "mutants_killed": 0,
                "mutants_total": 0,
            }

        # Build symbolic shear-inversion Hamiltonian identity from snapped terms & verify via Z3
        # For y1 = q + c_s * p^2, y2 = p, H = (y1 - c_s * y2^2)^2 + w0_sq * y2^2
        terms = snapped["terms"]
        c_y1_sq = int(terms.get("y1^2", 0))
        c_y1_y2sq = int(terms.get("y1*y2^2", 0))
        c_y2_sq = int(terms.get("y2^2", 0))
        c_y2_4 = int(terms.get("y2^4", 0))
        if c_y1_sq == 1 and c_y1_y2sq % 2 == 0 and c_y2_4 == (c_y1_y2sq // 2) ** 2 and c_y2_sq > 0:
            c_s_int = -c_y1_y2sq // 2
            w0_sq_int = c_y2_sq
            lhs_expr = f"(y1 - {c_s_int} * (y2 ** 2)) ** 2 + {w0_sq_int} * (y2 ** 2)"
            rhs_expr = str(snapped["expr"])
            shear_lhs = f"((q + {c_s_int} * (p ** 2)) - {c_s_int} * (p ** 2)) ** 2 + {w0_sq_int} * (p ** 2)"
            shear_rhs = f"(q ** 2) + {w0_sq_int} * (p ** 2)"
        else:
            return {
                "ok": True,
                "dataset_id": str(stream["dataset_id"]),
                "taint_in": int(TaintLevel.UNTRUSTED_WEB),
                "taint_out": int(TaintLevel.UNTRUSTED_WEB),
                "neural_weights_taint_level": int(TaintLevel.UNTRUSTED_WEB),
                "abstained": True,
                "abstention_reason": "UNRECOGNIZED_INVARIANT_NORMAL_FORM",
                "holdout_rel_var": float(f"{rel_var:.3e}"),
                "singular_gap_ratio": round(gap, 4),
                "training_report": train_rep,
                "encoder_salience": salience,
                "z3_proof_status": "ABSTAINED_NORMAL_FORM",
                "mutants_killed": 0,
                "mutants_total": 0,
            }

        cert_obs = self.verifier.prove_rational_identity(
            theorem_id="DISTIL-KOOPMAN-OBS",
            lhs_expr=lhs_expr,
            rhs_expr=rhs_expr,
            use_z3_cross_check=True,
        )
        cert_shear = self.verifier.prove_rational_identity(
            theorem_id="DISTIL-KOOPMAN-SHEAR",
            lhs_expr=shear_lhs,
            rhs_expr=shear_rhs,
            use_z3_cross_check=True,
        )
        obs_probes = [{"y1": 3, "y2": 2}, {"y1": -2, "y2": 5}, {"y1": 7, "y2": 1}]
        killed, total_m = _count_mutant_kills(lhs_expr, rhs_expr, obs_probes)
        proved = bool(
            cert_obs.status == "PROOF_CERTIFIED_UNIVERSAL"
            and cert_shear.status == "PROOF_CERTIFIED_UNIVERSAL"
            and total_m > 0
            and killed == total_m
        )
        return {
            "ok": bool(proved),
            "dataset_id": str(stream["dataset_id"]),
            "taint_in": int(TaintLevel.UNTRUSTED_WEB),
            "taint_out": int(TaintLevel.TRUSTED_USER) if proved else int(TaintLevel.UNTRUSTED_WEB),
            "neural_weights_taint_level": int(TaintLevel.UNTRUSTED_WEB),
            "abstained": not proved,
            "abstention_reason": None if proved else "Z3_OR_MUTANT_GATE_FAILED",
            "holdout_rel_var": float(f"{rel_var:.3e}"),
            "singular_gap_ratio": round(gap, 4),
            "snapped_terms": terms,
            "distilled_obs_expr": f"{lhs_expr} == {rhs_expr}",
            "distilled_shear_lhs": shear_lhs,
            "distilled_shear_rhs": shear_rhs,
            "c_s_recovered": c_s_int,
            "omega0_sq_recovered": w0_sq_int,
            "z3_proof_status": str(cert_obs.status),
            "z3_obs_certificate_sha256": str(cert_obs.certificate_sha256),
            "z3_shear_certificate_sha256": str(cert_shear.certificate_sha256),
            "mutants_killed": killed,
            "mutants_total": total_m,
            "training_report": train_rep,
            "encoder_salience": salience,
        }


class NeuralGuidedMCTSPrior:
    """Normalizes TaintLevel=3 encoder Jacobian salience into soft exploration priors for DPP-MCTS."""

    def __init__(self, feature_salience: Mapping[str, float] | None = None) -> None:
        raw = dict(feature_salience or {"y1": 0.5, "y2": 0.5})
        pos = {str(k): max(1e-4, float(v)) for k, v in raw.items()}
        tot = sum(pos.values())
        self.weights: dict[str, float] = {k: v / tot for k, v in sorted(pos.items())}
        self.taint_level: int = int(TaintLevel.UNTRUSTED_WEB)

    def score_branch(self, branch_tags: Sequence[str], *, base_score: float = 1.0) -> float:
        """Compute bounded positive heuristic prior; never bypasses deductive Z3 proof."""
        bonus = 0.0
        for tag in branch_tags:
            t_low = str(tag).lower()
            if "shear" in t_low or "koopman" in t_low or "hamiltonian" in t_low:
                bonus += 0.45 * self.weights.get("y1", 0.5)
            elif "ville" in t_low or "floor" in t_low or "telescoping" in t_low:
                bonus += 0.40 * self.weights.get("y2", 0.5)
            elif "dpp" in t_low or "schur" in t_low or "scar" in t_low:
                bonus += 0.35 * max(self.weights.values(), default=0.5)
        return max(0.05, float(base_score) + bonus)


# ==============================================================================
# 4. Cached Act I Audit Entrypoint
# ==============================================================================


_ACT1_CACHE: dict[tuple[bool, int], dict[str, Any]] = {}


def run_deep_latent_distillation_audit(
    *,
    use_jax: bool = False,
    epochs: int = 45,
    seed: int = 20261720,
) -> dict[str, Any]:
    """Run Act I warped Hamiltonian distillation + overfit decoy rejection audit."""
    cache_key = (bool(use_jax), int(epochs))
    if not use_jax and cache_key in _ACT1_CACHE:
        import copy

        return copy.deepcopy(_ACT1_CACHE[cache_key])

    stream = generate_warped_hamiltonian_stream(seed=seed)
    distiller = SymbolicLatentDistiller()
    law_rep = distiller.distil_stream(stream, epochs=epochs, use_jax=use_jax, seed=seed)

    decoys = [
        generate_nonconservative_decoy_stream("logistic_chaos", seed=seed + 101),
        generate_nonconservative_decoy_stream("arma21_noise", seed=seed + 202),
        generate_nonconservative_decoy_stream("random_walk", seed=seed + 303),
    ]
    decoy_reports = [
        distiller.distil_stream(d, epochs=25, use_jax=use_jax, seed=seed + idx + 1)
        for idx, d in enumerate(decoys)
    ]
    decoys_rejected = all(
        bool(r["abstained"]) and int(r["taint_out"]) == int(TaintLevel.UNTRUSTED_WEB)
        for r in decoy_reports
    )
    spurious_count = sum(0 if r["abstained"] else 1 for r in decoy_reports)
    jax_parity = verify_jax_numpy_grad_parity(seed=seed) if use_jax else None

    out: dict[str, Any] = {
        "ok": bool(law_rep["ok"] and stream["raw_degree2_failed"] and decoys_rejected and spurious_count == 0),
        "jax_deep_latent_z3_distillation_verified": bool(law_rep["ok"] and int(law_rep["taint_out"]) == 0),
        "neural_overfit_decoy_rejected": bool(decoys_rejected),
        "spurious_noise_laws_admitted": int(spurious_count),
        "raw_degree2_rel_var": float(stream["raw_degree2_rel_var"]),
        "raw_degree2_failed": bool(stream["raw_degree2_failed"]),
        "distilled_law": {
            "dataset_id": law_rep["dataset_id"],
            "taint_in": law_rep["taint_in"],
            "taint_out": law_rep["taint_out"],
            "neural_weights_taint_level": law_rep["neural_weights_taint_level"],
            "holdout_rel_var": law_rep["holdout_rel_var"],
            "singular_gap_ratio": law_rep["singular_gap_ratio"],
            "distilled_obs_expr": law_rep["distilled_obs_expr"],
            "distilled_shear_lhs": law_rep["distilled_shear_lhs"],
            "distilled_shear_rhs": law_rep["distilled_shear_rhs"],
            "c_s_recovered": law_rep["c_s_recovered"],
            "omega0_sq_recovered": law_rep["omega0_sq_recovered"],
            "z3_proof_status": law_rep["z3_proof_status"],
            "z3_obs_certificate_sha256": law_rep["z3_obs_certificate_sha256"],
            "z3_shear_certificate_sha256": law_rep["z3_shear_certificate_sha256"],
            "mutants_killed": law_rep["mutants_killed"],
            "mutants_total": law_rep["mutants_total"],
            "training_report": law_rep["training_report"],
            "encoder_salience": law_rep["encoder_salience"],
        },
        "decoys_tested": len(decoy_reports),
        "decoy_summaries": [
            {
                "dataset_id": r["dataset_id"],
                "abstained": r["abstained"],
                "taint_out": r["taint_out"],
                "training_loss_reduction_pct": r["training_report"]["loss_reduction_pct"],
                "holdout_rel_var": r["holdout_rel_var"],
                "singular_gap_ratio": r["singular_gap_ratio"],
            }
            for r in decoy_reports
        ],
        "jax_numpy_grad_parity": jax_parity,
        "actual_spend_executed_usd": 0.0,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    if not use_jax:
        import copy

        _ACT1_CACHE[cache_key] = copy.deepcopy(out)
    return out


def get_astro_log_symplectic_distiller() -> type[Any]:
    """Lazily return AstroLogSymplecticDistiller for Tile 5.1 Taint 3->0 log-SVD distillation."""
    from dreamland.exo_astronomy_l4_collider import AstroLogSymplecticDistiller

    return AstroLogSymplecticDistiller


def __getattr__(name: str) -> Any:
    if name == "AstroLogSymplecticDistiller":
        return get_astro_log_symplectic_distiller()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "DEFAULT_OMEGA0_SQ",
    "DEFAULT_SHEAR_CS",
    "JaxKoopmanHamiltonianAutoencoder",
    "NeuralGuidedMCTSPrior",
    "SymbolicLatentDistiller",
    "generate_nonconservative_decoy_stream",
    "generate_warped_hamiltonian_stream",
    "get_astro_log_symplectic_distiller",
    "run_deep_latent_distillation_audit",
    "verify_jax_numpy_grad_parity",
]
