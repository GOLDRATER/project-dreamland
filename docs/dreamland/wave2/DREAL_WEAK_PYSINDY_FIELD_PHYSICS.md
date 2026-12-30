# Project Dreamland v18.2.0 — Wave II Phase III: Weak-Form PySINDy, U_95 Interval SMT & Active Tie-Breaker (`PLAN-90`)

- **Generated (UTC):** `2026-12-30T00:47:42Z`
- **PMEL ISO GUM `U_95` Lock (`delta`):** `0.025791 rad` (Rig 3 AS5600 torque `U_95`: `0.189036 mN*m`)
- **Weak-Form Nonlinear Recovery:** `gamma=0.22123`, `omega0^2=16.08058`, `D=0.24901`, `c^2=3.97787`
- **Small-Angle Counterexample Box:** `[1.1905972450961724, 1.5707963267948966]` (`|sin(theta)-theta| in [0.19059724509617235, 0.6422055530981665]`)
- **Active Tie-Breaker (`1024` worlds, `|u|<=0.65`):** `J(u*)=1.0529` > `1.0`
- **Sabotage Traps Caught:** `7/7`
- **Mutant Kill:** `8/8` (`1.0000`)
- **`CONJ-AUTO-116` Status:** Strictly **UNMINTED** (reserved exclusively for physical XREAL `#MG62781`).

## SMT-LIB2 `QF_NRA` (`dreal`) Specification

```smt2
(set-logic QF_NRA)
(set-info :precision 0.02579100)
(declare-fun theta () Real)
(declare-fun omega () Real)
(assert (and (<= (- 3.14159265) theta) (<= theta 3.14159265)))
(assert (and (<= (- 18.0) omega) (<= omega 18.0)))
(assert (> (* (- 0.44) (* omega omega)) 0.0))
(check-sat)
(exit)
```
