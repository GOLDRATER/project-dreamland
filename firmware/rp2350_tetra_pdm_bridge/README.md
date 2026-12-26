# HW-02D RP2350 3-Lane Synchronous 5-Channel PDM & FM-Chirp Bridge

Completes the embedded silicon bridge for **`HW-02D`** (`KIT_IM72D128V01_FLEX` `4 + 1` centroid tetrahedral PDM array + `JRN-0054` connector closure + coaxial `25–40 kHz` FM-chirp transducer).

## 1. Cycle-Accurate PIO Timing (`tetra_pdm_3lane.pio`)

- **System Clock:** `147.456 MHz` (`clkdiv = 6.0` -> PIO SM clock `24.576 MHz`)
- **Shared PDM Clock (`GP5`):** `24.576 MHz / 8 cycles = 3.072 MHz` (`50.0%` duty cycle: `4` SM cycles LOW + `4` SM cycles HIGH)
- **Inter-Channel Skew:** **`0` SM cycles** — a single atomic `in pins, 3` instruction latches all three consecutive data lanes simultaneously on both L-edge (`side 0`) and R-edge (`side 1`)
- **RX FIFO Packing:** `autopush` at `30` bits (`5` PDM bit-clocks x `6` bits/clock per 32-bit DMA word)

## 2. `JRN-0054` 6-Pin `0.5 mm` FFC/ZIF Pinout

| RP2350 Pin | Signal | Connected IM72D128V01 Channels | Edge / Role |
| :---: | :--- | :--- | :--- |
| `GP2` | `PDM_DATA0` | `r_1 (+a,+a,+a)` + `r_2 (+a,-a,-a)` | `r_1` L-edge (`SELECT=GND`), `r_2` R-edge (`SELECT=VDD`) |
| `GP3` | `PDM_DATA1` | `r_3 (-a,+a,-a)` + `r_4 (-a,-a,+a)` | `r_3` L-edge (`SELECT=GND`), `r_4` R-edge (`SELECT=VDD`) |
| `GP4` | `PDM_DATA2` | `r_0 (0,0,0)` centroid reference | `r_0` L-edge (`SELECT=GND`) |
| `GP5` | `PDM_CLK` | All 5 mics (star-routed equal length) | Shared `3.072 MHz` sideset output |
| `GP6` | `CHIRP_PWM` | Coaxial piezo emitter at `r_0` | Bounded `25–40 kHz` linear FM chirp (`35%` duty cap) |
| `3V3` / `GND` | Power | `1.8 V–3.3 V` clean LDO rail | Decoupled `100 nF` at each ZIF breakout |

## 3. Fixed-Point DSP & `DRP-HIL/1.0` Framing (`tetra_cic_chirp_dsp.h`, `rp2350_tetra_pdm_bridge.cpp`)

- **CIC (`sinc^3`) Decimation:** `R = 32` (`3.072 MHz -> 96.0 kHz` PCM, `48.0 kHz` Nyquist strictly above `40 kHz` chirp top)
- **Matched Filter:** Q15 `25–40 kHz` Hann-windowed linear FM-chirp cross-correlator with 3-point parabolic subsample ToA peak interpolation
- **Wire Format (`sensory.raw.hw02d.*`):** `DRP-HIL/1.0|<CRC16_CCITT_HEX4>|<STRICT_JSON>\n` (`poly=0x1021, init=0xFFFF`), strictly finite-checked before serial output.
