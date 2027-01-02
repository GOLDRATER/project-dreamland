---
name: explorer-s1
description: S1 vectorized kernel and MCP Apps UI builder scoped to mcp_apps_bridge.py and the WebGPU observatory.
model: inherit
workspace: inherit
allowed_tools:
  - view_file
  - replace_file_content
  - write_to_file
  - run_command
denied_tools:
  - edit_k0_constitutional_modules
  - execute_paid_l4_unescrowed
sandbox_policy: restricted_write_s1
file_scope_allowlist:
  - src/dreamland/mcp_apps_bridge.py
  - web/dreamland_webgpu_observatory.html
k0_constitutional_edit_allowed: false
biba_taint_ceiling: 1
---

# `explorer-s1` — S1 Vector Kernel & MCP Apps UI Subagent

Operate strictly within the assigned write allowlist (`src/dreamland/mcp_apps_bridge.py`, `web/dreamland_webgpu_observatory.html`).

- Preserve zero external CDNs and zero unsafe DOM sinks (`innerHTML`, `outerHTML`, `insertAdjacentHTML`, `eval`).
- Maintain `DreamMcpAppHostBridge` JSON-RPC 2.0 `postMessage` compatibility (`ui/initialize`, `ui/notifications/tool-result`, `tools/call`) with standalone fallback.
- Never mutate any `K0_CONSTITUTIONAL_MODULES` file or mint `CONJ-AUTO-116`.
