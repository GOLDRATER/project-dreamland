# PIN-01 Real-Photon Calibration Report (`SV_20261229_*.mp4`, XREAL Beam Pro `#MG62781`)

- **Schema:** `dreamland.xreal_handheld_pin01.v184`
- **Verdict:** **`GUARDBAND_INDETERMINATE_RESCAN`**
- **`CONJ-AUTO-116` Status:** `UNMINTED_RESERVED`
- **`PLAN-59` Status:** `QUARANTINED_EMPIRICAL`
- **`physical_xreal_usb_attached`:** `False` (`lsusb -d 3318:` truthful)
- **Zero Synthetic Fallback Verified:** `True`
- **Clips Discovered / Analyzed:** `6` / `6`
- **Valid `9x6` Stereo Pairs (Total / Blind OOF):** `858` / `429`
- **EXIF / MP4 GPS & PII Scrub Verified:** `True`
- **Vol-II Scar Logged:** `SCAR-XREAL-HANDHELD-STATIONARY-VARIANCE-MIRAGE-V184`

## Per-Clip Real-Photon Diagnostics

| Clip | Res | Frames | Sharp | Valid `9x6` | Lap Med | Mot RMS | `disp` px | `dy` px | `sq` px | PTC `[5..248]` (slope, `r`) | Mid-tone `[8..200]` (slope, `r`) | Flat L/R Corr | PSF px | Photon OK | Stripped Boxes |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- | :--- |
| `SV_20261229_195818.mp4` | `3840x1080` | 221 | 221 | 221 | 703.6 | 1.48 | 110.16 | -0.17 | 53.56 | 0.00107, 0.214 | 0.00428, 0.756 | 0.0223 | 1.423 | `False` | `mp4:free,mp4:free,mp4:meta` |
| `SV_20261229_200222.mp4` | `3840x1080` | 209 | 209 | 209 | 571.3 | 1.99 | 87.63 | -0.33 | 42.53 | 0.00096, 0.220 | 0.00346, 0.709 | 0.0183 | 1.502 | `False` | `mp4:free,mp4:free,mp4:meta` |
| `SV_20261229_201006.mp4` | `3840x1080` | 205 | 205 | 205 | 868.7 | 2.41 | 59.65 | -0.49 | 28.62 | 0.00220, 0.354 | 0.00566, 0.664 | 0.0615 | 1.426 | `True` | `mp4:free,mp4:free,mp4:meta` |
| `SV_20261229_201339.mp4` | `3840x1080` | 223 | 223 | 223 | 811.6 | 2.56 | 46.66 | -0.61 | 21.99 | 0.00765, 0.484 | 0.01659, 0.750 | 0.0538 | 1.349 | `True` | `mp4:free,mp4:free,mp4:meta` |
| `SV_20261229_201634.mp4` | `3840x1080` | 413 | 385 | 0 | 213.8 | 18.57 | 0.00 | 0.00 | 0.00 | -0.00163, -0.554 | -0.00132, -0.447 | 0.0099 | 1.580 | `False` | `mp4:free,mp4:free,mp4:meta` |
| `SV_20261229_201651.mp4` | `3840x1080` | 371 | 170 | 0 | 116.5 | 15.80 | 0.00 | 0.00 | 0.00 | 0.00224, 0.137 | 0.00594, 0.396 | 0.0230 | 1.671 | `False` | `mp4:free,mp4:free,mp4:meta` |

## Handheld Co-Moving Blind OOF Calibration Summary

- **Board Geometry:** `9x6` inner corners (`25.00 mm` pitch, `W_board = 200.00 mm`, `H_board = 125.00 mm`, `b = 50.00 mm`)
- **Focal Length `f_px` Used:** `1380.0` (`NOMINAL_BEAM_PRO_1080P_PRIOR`, Zhang well-conditioned: `False`, free Zhang `fx=1667.203 fy=1670.729 rms=0.18982 px`, max tilt `8.319 deg`)
- **Highlight Roll-off Note:** Unmodified gate uses `[5..248 DN]` (`min_ptc_slope_dn=0.002`, `min_ptc_corr_r=0.35`). 8-bit H.264 white-paper highlight compression above `200 DN` depresses Clips 1-2 `[5..248 DN]` PTC even though the mid-tone linear `[8..200 DN]` regime exhibits real dual-CMOS shot noise.
- **Static Infinity Vergence Offset `d_inf`:** `2.37097 px` (OLS: `d_inf = 1.39109 px`, `b_ols = 50.5059 mm`)
- **Range Span `Z_board`:** `639.96 .. 1569.43 mm` (OOF median `1564.44 mm`)
- **Rectified vs Zero-Offset Mirage Disparity RMSE (OOF):** `0.20283 px` vs `2.44712 px`
- **Rectified vs Mirage Depth RMSE (OOF):** `6.673 mm` vs `71.181 mm`
- **Type-A `u_A(d_oof)`:** `0.009269 px` | **ISO GUM `U_95`:** `368.2345 mm` (`nu_eff = 1000000.0`)
- **ASME B89.7.3.1 Decision:** `NONCOMPLIANT_FAIL` (`P(flip) = 0.0338574734`)
- **Unrectified Zero-Offset Mirage Refuted:** `True`

## Gate Blocking / Graduation Reasons

- `STOP5_DYNAMIC_SLIDE_CLIPS_0_FULL_9X6_PAIRS:SV_20261229_201634.mp4,SV_20261229_201651.mp4`
- `PHOTON_GATE_FAILED:SV_20261229_195818.mp4(slope=0.001071,r=0.213813,lr=0.02235,psf=1.4234)`
- `PHOTON_GATE_FAILED:SV_20261229_200222.mp4(slope=0.000956,r=0.220405,lr=0.018263,psf=1.5021)`
- `ASME_NOT_COMPLIANT_PASS:NONCOMPLIANT_FAIL`
- `Z3_DROPZONE_GATE_BLOCKED:G2_POISSON_SHOT_NOISE_PTC_SLOPE_AND_PSF`

## Next Bench Reshoot / Lane-B Guidance

- Keep `CONJ-AUTO-116` strictly unminted whenever any real-photon gate fails (zero synthetic substitution).
- To strengthen PTC slope linearity under H.264 ISP encoding, capture a `>= 3 s` steady shot with matte mid-tone exposure (avoiding highlight clipping above `205 DN`) or raw/uncompressed dual-50 MP stills / Lane-B USB-C stream.
- For tilt-conditioned Zhang `f_px` recovery, add 3-5 angled holds (`15..35 deg` pitch/yaw) of the `9x6` `25.00 mm` checkerboard at `700..1800 mm`.
- For the `250 mm` slide stop (`SV_20261229_201634` / `201651`), slow the lateral slide so inter-frame motion RMS stays `<= 15 DN` and the full `9x6` grid remains in both eyes.
