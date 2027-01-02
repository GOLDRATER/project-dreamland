---
name: dreamland-work-order
description: Execute and verify a standalone Project Dreamland work order from DreamWorkOrderBus with PrerequisiteDAGGate, Z3 saboteur checks, epoch sealing, and post-seal cockpit sync.
---

# `/dreamland-work-order`

1. Confirm the prerequisite work order is `COMPLETED` via `PrerequisiteDAGGate(repo_root=Path(".")).check_ready(wo_doc, service)`.
2. Inspect `acceptance_predicates` and `mission_l4_budget_cap_usd` (never execute paid `gpu-l4` jobs when cap is `0`).
3. Keep `CONJ-AUTO-116` strictly `RESERVED_UNMINTED`, `DREAM_TOOL_NAMES` at exact `10` sorted tools, and `K0` constitutional pins intact.
4. Run fast-tier `pytest -m "not deep"` and deep-tier `pytest -m deep`, plus `python3 -m dream_mcp.server --smoke` and `fuzz_smoke_atheris.py`.
5. Deploy Cloud Run first, stamp the work order `COMPLETED` with exact 40-hex commit SHA, reconcile `_index.json`, and run `--post-seal` Drive Cockpit sync last.
