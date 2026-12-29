# Project Dreamland v16.3.0 — Tuesday Day-1 XREAL `#MG62781` Unboxing & Calibration Flight Plan

- **Hardware Target:** Inbound XREAL `#MG62781` bundle (`Beam Pro` Dual-50MP `50.0 mm`, `Aura X1S` SLAM `64.0 mm`, `Eye X7011` RGB; USB `VID 0x3318`)
- **Current Gate Status:** `PLAN-59` remains Tier V4 `QUARANTINED_EMPIRICAL` (`physical_xreal_usb_attached == false`); `CONJ-AUTO-116` remains strictly unminted until live physical frames pass Taint-3 ingest + ASME B89.7.3.1 guardband checks.
- **Interlock Verification:** `z3_first_power_interlock_verified=True` (`8/8` hazards caught).

## Phase 0 — ESD & USB Topology Pre-Flight (Hard Interlock)

1. Verify `W1212523AS6C1` ESD mat ground path before opening `#MG62781` inner ESD packaging.
2. **CRITICAL `ADuM4160` BYPASS RULE (`HAZARD-03`):** NEVER connect XREAL (`VID 0x3318`, `480 Mbps` USB 2.0 High-Speed / `5 Gbps` USB 3.1 Gen 1 DP Alt-Mode) through the `12 Mbps` Full-Speed `Olimex USB-ISO` (`ADuM4160`). Route XREAL directly to a native host USB-C / USB 3.1 Gen 1 port using custodian-owned USB-C cabling.
3. Keep `HW-03` `12 V` motor power (`KA3005D`) **OFF** during XREAL Day-1 optical calibration.

## Phase 1 — Non-Destructive Linux Enumeration & `udev` Verification

```bash
lsusb -d 3318:
bash scripts/unbox_xreal_dock.sh --json
PYTHONPATH=src .venv/bin/python -m dreamland.cli pmel --action xreal-flight-plan --json
```

- Confirm `hardware/udev/51-xreal-dreamland.rules` grants `plugdev` access without root escalation.
- Confirm all three profiles (`XREAL_AURA_USB3`, `XREAL_BEAM_PRO_ADB`, `XREAL_EYE_UVC_RGB`) enumerate cleanly or degrade gracefully without modifying live overlay state.

## Phase 2 — Intrinsic, Extrinsic & Parabolic Sub-Pixel 2D ZNCC Calibration

1. Mount a rigid planar `9x6` checkerboard (`25.00 mm` square pitch, flatness `<= 0.05 mm`) at `Z = 0.70 m`, `0.95 m`, `1.35 m`, and `1.80 m`.
2. Capture `N = 64` synchronized stereo frame pairs per range for `Beam Pro` (`b = 50.0 mm`) and `Aura X1S` (`b = 64.0 mm`) plus `Eye X7011` RGB hand-eye poses to certify Type A parabolic sub-pixel 2D ZNCC disparity precision (`target u_A(d) <= 0.0176 px`, `nu = 63`).
3. Expected ASME B89.7.3.1 outcomes once `u_A(d) <= 0.0176 px` is achieved:
   - `Z = 1.80 m` (`Beam Pro` `50.0 mm`): `U_95(Z) = 3.2745 mm < 3.60 mm`; statutory 1:12 incline margin `U_95(M) = 39.42 mm << 360.0 mm` (`COMPLIANT_PASS`, resolving the `31.50 mm` / `P(flip) = 0.1602` coarse warning).
   - `Z = 0.95 m` (`Beam Pro` `50.0 mm` / `Aura X1S` `64.0 mm`): `U_95(Z) = 0.9614 mm` / `0.7813 mm` (`< 1.00 mm`).
   - `Z = 1.80 m` Multi-Pose `SE(3)` Synthetic Baseline (`b_eff = 250.0 mm`): translate rig across two registered fiducial stops (`250.0 mm` baseline) to reach `U_95(Z) = 0.8586 mm < 1.00 mm`.

## Phase 3 — Bidirectional Motion-Reversal USB Clock-Skew Cancellation (`CONJ-AUTO-93`)

1. Execute forward (`+v_z ~ 250 mm/s`) and reverse (`-v_z ~ -250 mm/s`) linear slider sweeps past a stationary checkerboard target.
2. Compute half-difference residual `delta_t_usb = (Z_fwd - Z_rev) / (2 * v_z)` to cancel systematic host-to-camera USB frame latency from `4.0 ms` uncompensated down to `<= 0.05 ms` residual.
3. Log raw calibration captures under `TaintLevel = 3` (`sensory.raw.xreal.*`) before any Biba promotion.

## Phase 4 — Tier V4 -> V2 Promotion Gate (`PLAN-59` & `CONJ-AUTO-116`)

- `PLAN-59` exits `QUARANTINED_EMPIRICAL` ONLY AFTER: (a) physical provenance is verified via either native host `VID 0x3318` USB enumeration OR `PHYSICAL_DROPZONE_PHOTON_ATTESTED` Beam Pro Wi-Fi dropzone capture (preserving `physical_xreal_usb_attached == false` truthfully whenever `VID 0x3318` is absent on local USB), (b) `N >= 64` real stereo frames pass Type A parabolic ZNCC `u_A(d) <= 0.025 px` with blind OOF vergence calibration on held-out Stops 3-4, (c) bidirectional clock skew converges to `<= 0.10 ms`, and (d) statutory ASME B89.7.3.1 guardband yields `COMPLIANT_PASS` (`|y - tau| >= U_95`, `P(flip) <= 0.05`).
- Only upon passing all four checks (plus `PhysicalPhotonProvenanceGate` and `Z3DropzoneGraduationGate` when ingested via dropzone; synthetic/CI renders are hard-blocked) may a subsequent physical-hardware work order mint `CONJ-AUTO-116`.
