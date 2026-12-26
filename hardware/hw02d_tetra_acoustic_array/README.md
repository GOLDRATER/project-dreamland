# HW-02D `4 + 1` Centroid Tetrahedral Acoustic Spider & Active Chirp Mount

- **CAD Source:** [`tetra_4plus1_mic_spider.scad`](./tetra_4plus1_mic_spider.scad)
- **RP2350 PIO Firmware:** [`firmware/rp2350_tetra_pdm_bridge/`](../../firmware/rp2350_tetra_pdm_bridge/README.md) (`tetra_pdm_3lane.pio`, `3.072 MHz` shared clock, `0`-cycle skew)
- **Target Kit:** Infineon `KIT_IM72D128V01_FLEX` (`KITIM72D128V01FLEXTOBO1`, 5 phase-matched IM72D128V01 flex PDM microphones)
- **RoadTest Dossier:** [`04_ELEMENT14_INFINEON_TETRA_ACOUSTIC_ROADTEST.md`](../../docs/dreamland/hardware_campaigns/04_ELEMENT14_INFINEON_TETRA_ACOUSTIC_ROADTEST.md)
- **Acoustic Engine:** [`src/dreamland/acoustic_3d_simplex.py`](../../src/dreamland/acoustic_3d_simplex.py)

---

## 1. Exact Tetrahedral Geometry (`edge_len_L = 80.0 mm`)

With `a = edge_len_L / sqrt(8) = 28.284271 mm` and circumradius `R = a * sqrt(3) = 48.989795 mm`:

| Channel | Vertex Symbol | Coordinates `(x, y, z)` mm | Role |
| :---: | :---: | :--- | :--- |
| `ch0` | `r_0` | `(0.000, 0.000, 0.000)` | Centroid reference IM72D128V01 + coaxial `25–40 kHz` chirp emitter seat |
| `ch1` | `r_1` | `(+28.284, +28.284, +28.284)` | Outer flex cradle (`25.0 mm x 4.5 mm`) |
| `ch2` | `r_2` | `(+28.284, -28.284, -28.284)` | Outer flex cradle (`25.0 mm x 4.5 mm`) |
| `ch3` | `r_3` | `(-28.284, +28.284, -28.284)` | Outer flex cradle (`25.0 mm x 4.5 mm`) |
| `ch4` | `r_4` | `(-28.284, -28.284, +28.284)` | Outer flex cradle (`25.0 mm x 4.5 mm`) |

- **Zero-Centroid Identity:** `r_1 + r_2 + r_3 + r_4 = (0, 0, 0)`
- **Pairwise Edge Length:** `||r_i - r_j|| = 80.000 mm` for all `i != j` in `{1, 2, 3, 4}`
- **Curvature Parity Identity:** `sum_{i=1..4} (||s - r_i||^2 - ||s||^2) = 12 * a^2 = 9600.0 mm^2`

## 2. `JRN-0054` Connector-Closure Wiring (3-Lane Synchronous RP2350 PIO PDM)

- `Lane 0` (`CLK` shared, `DATA0`): `r_1` (L-edge) + `r_2` (R-edge)
- `Lane 1` (`CLK` shared, `DATA1`): `r_3` (L-edge) + `r_4` (R-edge)
- `Lane 2` (`CLK` shared, `DATA2`): `r_0` centroid reference (mono edge)
- Interconnect: 4 extra 6-pin `0.5 mm` ZIF breakouts + `15 cm` 6-pin `0.5 mm` FFC ribbons routed inside the integrated radial strut channels (`3.8 mm x 1.2 mm`).
- Mounting: lower flange features both a central `1/4-20` tripod brass heat-set insert bore (`8.1 mm`) and `4x M3` bench clearance holes (`BCD = 34.0 mm`).

## 3. PCBWay 3D-Printing Sponsorship Notes

- Export parts with `openscad -D 'part="spider_monolithic"' -o spider.stl tetra_4plus1_mic_spider.scad` (and `part="chirp_cap"` for the coaxial piezo retention ring).
- Recommended process: SLA resin (rigid, smooth low-diffraction struts) or PETG FDM (`0.16 mm` layer height, `35%` gyroid infill, `4` perimeters).
