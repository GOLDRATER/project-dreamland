---
name: dreamland-k0-internal-helper
description: Internal helper skill documenting K0 constitutional SHA-256/BLAKE3 pin verification and custodian override boundaries for authorized subagents only.
disable-slash-command: true
---

# Internal `K0` Constitutional Helper (Hidden from User Slash Menu)

- Lists immutable `K0_CONSTITUTIONAL_MODULES` enforced by `ConstitutionalK0PinVerifier` and `.agents/scripts/dreamland_hook_gate.py`.
- Never disable or bypass `.agents/hooks.json` or `PreToolUse` denial semantics.
- Verify `ConstitutionalK0PinVerifier().verify_integrity()["ok"] is True` after any authorized custodian update.
