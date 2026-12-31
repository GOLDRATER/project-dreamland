"""Tests for Project Dreamland v16.2.0 (WO-DRM-016):
Quartermaster v1.1 — Forensic HW-02D Line L1 SKU Repair (RES-V162-SKU-CATEGORY-CROSSWIRE
to 1528-5613-ND) & Synthetic Shopify Stub Purge, 8-Gate JRN-0054/PMEL Z3 Hardware Verifier
(Gates 6-8: SKU Category & Split-Vendor Backorder Router, Linear PSU Ripple/CC-Clamp/50%
Kelvin Derating, ADuM4160 USB Speed & 6N137 Opto Bandwidth), Companion HW-03 Rotary
Pendulum/Isolation/KA3005D PSU Dossier, Master Consolidated Bench Cart (PLAN-76),
Custodian-Owned USB-C Cable Deduction, and Frozen 115-Theorem Continuity.
"""

from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.auth import AuthSettings
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.cognitive_microkernel import (
    FederatedCognitiveMicrokernel,
    TaintLevel,
    TaintViolationError,
)
from dreamland.quartermaster import (
    HW02D_DOSSIER_JSON_REL,
    HW02D_DOSSIER_MD_REL,
    HW03_DOSSIER_JSON_REL,
    HW03_DOSSIER_MD_REL,
    MASTER_CART_JSON_REL,
    MASTER_CART_MD_REL,
    RES_V162_CROSSWIRE_SCAR_ID,
    CartSynthesisEngine,
    CatalogTaintIngestor,
    FiduciaryAirGapEnforcer,
    FiduciaryAirGapViolation,
    PlaywrightMcpCartHook,
    SplitVendorBackorderRouter,
    Z3QuartermasterClosureGate,
    build_hw02d_5mic_closure_bom,
    build_hw03_pendulum_and_bench_supply_bom,
    run_jrn0054_sabotage_suite,
    verify_quartermaster_v162_dossiers_on_disk,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def _v162_shared_runtime():
    store = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(store)
    app = create_dream_app(
        store=store,
        auth_settings=AuthSettings(master_key="k" * 64, owner_passcode="test-pass-v162"),
        engine=svc._get_engine(),
    )
    client = TestClient(app)
    return store, svc, client


# ---------------------------------------------------------------------------
# Tier 1: Fast Unit Tests (14 tests -> >= 442 total fast tests in <= 15.0s)
# ---------------------------------------------------------------------------


def test_v162_version_sorted_tools_and_gemini_line_bounds() -> None:
    assert VERSION == "21.0.0"
    assert len(DREAM_TOOL_NAMES) == 10
    assert list(DREAM_TOOL_NAMES) == sorted(DREAM_TOOL_NAMES)
    assert "dream_open_collider" in DREAM_TOOL_NAMES
    gemini_lines = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert 180 <= len(gemini_lines) <= 300, f"GEMINI.md lines={len(gemini_lines)} outside [180, 300]"


def test_hw02d_line_l1_forensic_repair_1528_5613_nd_and_stub_purge() -> None:
    bom = build_hw02d_5mic_closure_bom()
    l1 = bom["line_items"][0]
    assert l1["line_id"] == "L1_ZIF_BREAKOUTS"
    assert l1["digikey_pn"] == "1528-5613-ND"
    assert l1["sku"] == "1528-5613-ND"
    assert l1["mpn"] == "5613"
    assert l1["unit_price_usd"] == pytest.approx(1.95)
    assert l1["repaired_from_crosswire_scar"] == RES_V162_CROSSWIRE_SCAR_ID
    assert "Molex 0527460671" in l1["custom_solder_alternate"]
    assert "FPC050P010-ND" in l1["custom_solder_alternate"]
    assert "1528-4505-ND" not in json.dumps(bom["line_items"])

    synth = CartSynthesisEngine()
    carts = synth.synthesize_all_carts(bom["line_items"])
    assert carts["shopify"]["storefront_permalinks"] == {}
    assert "41829301" not in json.dumps(carts)

    verified_line = {
        **l1,
        "shopify_store_host": "www.adafruit.com",
        "shopify_variant_id": "561399901",
        "verified_live_variant": True,
    }
    carts_verified = synth.synthesize_all_carts([verified_line])
    url = carts_verified["shopify"]["storefront_permalinks"]["www.adafruit.com"]["cart_permalink_url"]
    assert url == "https://www.adafruit.com/cart/561399901:4"


def test_z3_gate_6_sku_category_mismatch_and_backorder_split_routing() -> None:
    gate = Z3QuartermasterClosureGate(use_z3=True)

    # Category cross-wire trap (gas sensor ordered for FPC breakout slot)
    bad_cat = build_hw02d_5mic_closure_bom()
    bad_cat["line_items"][0]["sku"] = "1528-4505-ND"
    bad_cat["line_items"][0]["component_category"] = "ENVIRONMENTAL_GAS_SENSOR"
    cat_z3 = gate._check_gate_f(bad_cat, use_z3=True)
    cat_py = gate._check_gate_f(bad_cat, use_z3=False)
    assert cat_z3["passed"] is False and cat_py["passed"] is False
    assert any(w["violation"] == "SKU_CATEGORY_CROSSWIRE_MISMATCH" for w in cat_z3["witnesses"])

    # Unrouted 0-stock DigiKey backorder trap
    unrouted = build_hw03_pendulum_and_bench_supply_bom(
        strategy="strategy_a_split_vendor_optimal",
        apply_backorder_routing=False,
    )
    bo_z3 = gate._check_gate_f(unrouted, use_z3=True)
    bo_py = gate._check_gate_f(unrouted, use_z3=False)
    assert bo_z3["passed"] is False and bo_py["passed"] is False
    assert any(w["violation"] == "UNROUTED_ZERO_STOCK_PRIMARY_SKU" for w in bo_z3["witnesses"])

    # SplitVendorBackorderRouter re-routes 1738-FIT1034-ND and 1738-DRI0058-ND to dfrobot_direct
    routed_bom, events = SplitVendorBackorderRouter().route_backorders(unrouted)
    routed_mpns = {e["mpn"] for e in events}
    assert {"FIT1034", "DRI0058"}.issubset(routed_mpns)
    assert all(e["to_distributor"] == "dfrobot_direct" for e in events)
    assert gate._check_gate_f(routed_bom, use_z3=True)["passed"] is True


def test_z3_gate_7_psu_ripple_cc_clamp_and_kelvin_50pct_derating() -> None:
    gate = Z3QuartermasterClosureGate(use_z3=True)
    good = build_hw03_pendulum_and_bench_supply_bom(strategy="strategy_a_split_vendor_optimal")
    ok_z3 = gate._check_gate_g(good, use_z3=True)
    ok_py = gate._check_gate_g(good, use_z3=False)
    assert ok_z3["passed"] is True and ok_py["passed"] is True

    # Sabotage: SMPS 35 mVrms ultrasonic hash + excessive CC clamp + >50% Kelvin shunt power
    bad = copy.deepcopy(good)
    bad["psu_and_thermal_spec"].update(
        {
            "regulator_topology": "SMPS_SWITCHING",
            "v_ripple_rms_mv": 35.0,
            "smps_switching_freq_hz": 40000,
            "i_cc_set_ma": 2600,
            "p_shunt_rated_w": 0.25,
        }
    )
    bad_z3 = gate._check_gate_g(bad, use_z3=True)
    bad_py = gate._check_gate_g(bad, use_z3=False)
    assert bad_z3["passed"] is False and bad_py["passed"] is False
    v_codes = {w["violation"] for w in bad_z3["witnesses"]}
    assert "PSU_RIPPLE_OR_ULTRASONIC_SMPS_HASH_VIOLATION" in v_codes
    assert "PSU_CC_CLAMP_EXCEEDS_MOTOR_OR_LEAD_RATING" in v_codes
    assert "KELVIN_SHUNT_50PCT_THERMAL_DERATING_EXCEEDED" in v_codes


def test_z3_gate_8_usb_isolator_12mbps_ceiling_and_6n137_opto_bandwidth() -> None:
    gate = Z3QuartermasterClosureGate(use_z3=True)
    good = build_hw03_pendulum_and_bench_supply_bom(strategy="strategy_a_split_vendor_optimal")
    ok_z3 = gate._check_gate_h(good, use_z3=True)
    ok_py = gate._check_gate_h(good, use_z3=False)
    assert ok_z3["passed"] is True and ok_py["passed"] is True

    # Sabotage: 480 Mbps High-Speed XREAL video through 12 Mbps ADuM4160 + DC-DC overload + slow phototransistor opto
    bad = copy.deepcopy(good)
    bad["isolation_and_bandwidth_spec"]["isolated_usb_links"][0]["device_usb_rate_mbps"] = 480
    bad["isolation_and_bandwidth_spec"]["isolated_usb_links"][0]["downstream_5v_draw_ma"] = 600
    bad["isolation_and_bandwidth_spec"]["carrier_opto_channels"][0]["opto_bitrate_bps"] = 15000
    bad_z3 = gate._check_gate_h(bad, use_z3=True)
    bad_py = gate._check_gate_h(bad, use_z3=False)
    assert bad_z3["passed"] is False and bad_py["passed"] is False
    v_codes = {w["violation"] for w in bad_z3["witnesses"]}
    assert "USB_ISOLATOR_BANDWIDTH_EXCEEDED_BY_HIGHSPEED_DEVICE" in v_codes
    assert "ISOLATED_USB_5V_DCDC_CURRENT_OVERLOAD" in v_codes
    assert "CARRIER_OPTOCOUPLER_BANDWIDTH_TOO_SLOW_FOR_FOC_PWM" in v_codes


def test_hw03_strategy_a_split_vendor_optimal_bom_and_usbc_deduction() -> None:
    bom = build_hw03_pendulum_and_bench_supply_bom(strategy="strategy_a_split_vendor_optimal")
    assert bom["owned_usbc_cables_deducted"] is True
    skus = {str(li.get("digikey_pn") or li.get("sku") or "") for li in bom["line_items"]}
    mpns = {str(li.get("mpn") or "") for li in bom["line_items"]}
    for req_sku in ("2260-KA3005D-ND", "1188-1019-ND", "751-1262-5-ND", "1568-19764-ND"):
        assert req_sku in skus, f"Missing {req_sku}"
    assert "MSR1-0R1F1" in mpns
    assert {"FIT1034", "DRI0058"}.issubset(mpns)
    cert = Z3QuartermasterClosureGate(use_z3=True).evaluate_bom(bom, use_z3=True)
    assert cert["all_eight_gates_passed"] is True
    assert cert["gates_passed_count"] == 8


def test_hw03_strategy_b_all_digikey_instock_bom_passes_eight_gates() -> None:
    bom = build_hw03_pendulum_and_bench_supply_bom(strategy="strategy_b_all_digikey_instock")
    skus = {str(li.get("digikey_pn") or li.get("sku") or "") for li in bom["line_items"]}
    assert "1471-MIKROE-5294-ND" in skus
    assert "1597-101020692-ND" in skus
    assert all(li["primary_distributor"] == "digikey" and li["available_stock_qty"] > 0 for li in bom["line_items"])
    cert = Z3QuartermasterClosureGate(use_z3=True).evaluate_bom(bom, use_z3=True)
    assert cert["all_eight_gates_passed"] is True
    assert cert["gates_passed_count"] == 8


def test_taint3_hw03_and_psu_catalog_ingestion_and_biba_isolation() -> None:
    mk = FederatedCognitiveMicrokernel(InMemoryGcsStore())
    ing = CatalogTaintIngestor(microkernel=mk)
    for vendor, sku, desc in (
        ("digikey", "2260-KA3005D-ND", "Korad KA3005D 0-30V 5A linear PSU"),
        ("olimex", "1188-1019-ND", "Olimex USB-ISO ADuM4160 12 Mbps isolator"),
        ("dfrobot", "DFR-FIT1034", "2804 Gimbal BLDC + AS5600 encoder"),
    ):
        rec = ing.ingest_catalog_record(
            distributor=vendor,
            sku=sku,
            raw_record={"description": desc, "stock_qty": 25, "unit_price_usd": 19.9},
        )
        assert rec["effective_taint"] == int(TaintLevel.UNTRUSTED_WEB)
        assert rec["namespace"] == f"sensory.raw.catalog.{vendor}"
    tok = ing._ensure_lease()
    for protected_ns in ("core.hardware_bom", "exec.procurement_orders"):
        with pytest.raises(TaintViolationError):
            mk.commit_patch(
                session_id=ing.session_id,
                surface_id=ing.surface_id,
                namespace=protected_ns,
                slot_key="hw03_psu_attempt",
                base_revision=0,
                fencing_token=tok,
                patch_ops=[{"op": "add", "path": "/psu", "value": "KA3005D"}],
                taint_level=TaintLevel.UNTRUSTED_WEB,
            )


def test_master_consolidated_bench_cart_and_fiduciary_air_gap() -> None:
    for rel in (
        HW02D_DOSSIER_MD_REL,
        HW02D_DOSSIER_JSON_REL,
        HW03_DOSSIER_MD_REL,
        HW03_DOSSIER_JSON_REL,
        MASTER_CART_MD_REL,
        MASTER_CART_JSON_REL,
    ):
        assert (REPO_ROOT / rel).is_file(), f"Missing artifact {rel}"
    disk = verify_quartermaster_v162_dossiers_on_disk(REPO_ROOT)
    assert disk["ok"] is True
    assert disk["hw02d_l1_sku_crosswire_repaired"] is True
    assert disk["hw03_pendulum_psu_dossier_generated"] is True
    assert disk["master_consolidated_bench_cart_generated"] is True
    assert disk["owned_usbc_cables_deducted"] is True
    assert disk["z3_eight_gate_verifier_active"] is True
    assert disk["jrn0054_sabotage_traps_caught"] >= 12
    assert disk["actual_spend_executed_usd"] == 0.0
    assert disk["human_fiduciary_signoff_required"] is True
    assert disk["auto_checkout_permitted"] is False


def test_dfrobot_direct_staging_and_checkout_url_air_gap_blocking() -> None:
    air_gap = FiduciaryAirGapEnforcer()
    air_gap.validate_staging_url("https://www.dfrobot.com/cart")
    air_gap.validate_staging_url("https://www.olimex.com/Products/Modules/Interface/USB-ISO/")
    for blocked in (
        "https://www.dfrobot.com/checkout",
        "https://www.olimex.com/payment/submit",
        "https://www.mikroe.com/billing",
    ):
        with pytest.raises(FiduciaryAirGapViolation):
            air_gap.validate_staging_url(blocked)


def test_cli_quartermaster_target_flag_parsing() -> None:
    from dreamland.cli import _build_v2_parser

    parser = _build_v2_parser()
    for tgt in ("hw02d", "hw03", "master", "audit"):
        parsed = parser.parse_args(["quartermaster", "--target", tgt, "--json"])
        assert parsed.command == "quartermaster"
        assert parsed.target == tgt
        assert parsed.json is True


def test_at_dream_quartermaster_v162_actions_and_target_routing(_v162_shared_runtime) -> None:
    store, svc, _client = _v162_shared_runtime
    before_gen = store.get_generation("dreamland/live_overlay/overlay_state.json")

    for mode, kwargs, expected_key in (
        ("HORIZON", {"action": "QUARTERMASTER_HW02D_DOSSIER"}, "dossier"),
        ("HORIZON", {"action": "QUARTERMASTER_HW03_DOSSIER"}, "hw03_dossier"),
        ("HORIZON", {"action": "QUARTERMASTER_MASTER_CART"}, "master_cart"),
        ("HORIZON", {"action": "QUARTERMASTER_AUDIT"}, "z3_eight_gate_verifier_active"),
        ("QUARTERMASTER", {"target": "hw03"}, "hw03_dossier"),
    ):
        res = svc.call_tool("dream", {"mode": mode, **kwargs})
        assert res["ok"] is True
        assert res["z3_eight_gate_verifier_active"] is True
        assert res["hw02d_l1_sku_crosswire_repaired"] is True
        assert res["owned_usbc_cables_deducted"] is True
        assert res["actual_spend_executed_usd"] == 0.0
        assert res["auto_checkout_permitted"] is False
        assert expected_key in res

    assert store.get_generation("dreamland/live_overlay/overlay_state.json") == before_gen


def test_console_health_and_sse_quartermaster_v162_dual_rig_matrix(_v162_shared_runtime) -> None:
    _store, _svc, client = _v162_shared_runtime
    hd = client.get("/health").json()
    assert hd["version"] == "21.0.0"
    assert hd["tool_count"] == 10
    assert hd["quartermaster_v162_ready"] is True
    assert hd["z3_eight_gate_verifier_active"] is True
    assert hd["hw02d_l1_sku_crosswire_repaired"] is True
    assert hd["hw03_pendulum_psu_dossier_generated"] is True
    assert hd["master_consolidated_bench_cart_generated"] is True
    assert hd["owned_usbc_cables_deducted"] is True
    assert hd["actual_spend_executed_usd"] == 0.0
    assert hd["auto_checkout_permitted"] is False

    html_doc = client.get("/console").text
    assert 'id="quartermaster-v162-card"' in html_doc
    assert "1528-5613-ND" in html_doc
    assert "KA3005D" in html_doc

    sse_text = client.get("/console/events?once=true").text
    assert "event: quartermaster_v162_telemetry" in sse_text
    assert '"quartermaster_v162_ready":true' in sse_text


def test_sidecar_frozen_115_theorems_89_mops_and_plan_76_continuity() -> None:
    cap = json.loads((REPO_ROOT / "docs/dreamland/sidecars/latest_capsule.json").read_text(encoding="utf-8"))
    qm2 = cap.get("quartermaster_v162_telemetry") or {}
    assert qm2.get("synthetic_physics_churn_frozen") is True
    assert int(qm2.get("total_theorems_indexed", 0)) >= 115
    assert "CONJ-AUTO-116" not in (cap.get("theorem_taste_index") or {})
    assert int(cap.get("max_mop_id", 0)) == 89
    assert int(cap.get("max_plan_id", 0)) >= 76
    open_ids = set(qm2.get("active_open_spark_ids") or [])
    assert {"SPARK-33D9C99C", "SPARK-A9DCFC70", "SPARK-69284AA7"}.issubset(open_ids)
    assert "SPARK-88C86B37" in set(qm2.get("pruned_closed_spark_ids") or [])


# ---------------------------------------------------------------------------
# Tier 2: Deep Tests (5 tests -> >= 76 total deep tests in <= 120.0s)
# ---------------------------------------------------------------------------


@pytest.mark.deep
def test_deep_all_12_jrn0054_pmel_sabotage_traps_z3_and_python_parity() -> None:
    gate = Z3QuartermasterClosureGate(use_z3=True)
    sab = run_jrn0054_sabotage_suite(gate)
    assert sab["ok"] is True
    assert sab["z3_available"] is True
    assert sab["z3_eight_gate_verifier_active"] is True
    assert sab["jrn0054_sabotage_traps_caught"] == 12
    assert sab["all_traps_z3_python_parity"] is True

    # Failed HW-03 PSU sabotage BOM must be refused Biba promotion
    mk = FederatedCognitiveMicrokernel(InMemoryGcsStore())
    bad_hw03 = build_hw03_pendulum_and_bench_supply_bom(strategy="strategy_a_split_vendor_optimal")
    bad_hw03["psu_and_thermal_spec"]["v_ripple_rms_mv"] = 42.0
    with pytest.raises(PermissionError):
        gate.promote_certified_bom_to_workspace(bom=bad_hw03, microkernel=mk)


@pytest.mark.deep
def test_deep_hw03_strategy_a_and_b_full_eight_gate_z3_parity_and_playwright() -> None:
    gate = Z3QuartermasterClosureGate(use_z3=True)
    synth = CartSynthesisEngine()
    hook = PlaywrightMcpCartHook()
    for bom in (
        build_hw02d_5mic_closure_bom(variant="primary_pico2_micro_b"),
        build_hw02d_5mic_closure_bom(variant="alternate_usbc_rp2350_400st160"),
        build_hw03_pendulum_and_bench_supply_bom(strategy="strategy_a_split_vendor_optimal"),
        build_hw03_pendulum_and_bench_supply_bom(strategy="strategy_b_all_digikey_instock"),
    ):
        cert = gate.evaluate_bom_with_parity(bom)
        assert cert["all_eight_gates_passed"] is True, cert["failed_gates"]
        assert cert["z3_vs_python_parity"] is True
        carts = synth.synthesize_all_carts(bom["line_items"])
        recipe = hook.build_staging_recipe(bom_id=bom["bom_id"], cart_exports=carts)
        assert recipe["halt_at_cart_review"] is True
        assert recipe["auto_checkout_permitted"] is False
        assert recipe["actual_spend_executed_usd"] == 0.0


@pytest.mark.deep
def test_deep_cli_quartermaster_targets_hw02d_hw03_master_audit_subprocesses() -> None:
    env = {**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")}
    for tgt in ("hw03", "master"):
        proc = subprocess.run(
            [sys.executable, "-m", "dreamland.cli", "quartermaster", "--target", tgt, "--json"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )
        assert proc.returncode == 0, proc.stderr
        doc = json.loads(proc.stdout)
        assert doc["ok"] is True
        assert doc["actual_spend_executed_usd"] == 0.0
        assert doc["auto_checkout_permitted"] is False


@pytest.mark.deep
def test_deep_isolated_quartermaster_v162_autonomy_epoch_and_19_predicates(tmp_path: Path) -> None:
    from dreamland.autonomy import FreeRunningAutonomyHarness

    iso_jdir = tmp_path / "journals"
    iso_sdir = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs/dreamland/journals", iso_jdir)
    shutil.copytree(REPO_ROOT / "docs/dreamland/sidecars", iso_sdir)

    res = FreeRunningAutonomyHarness.run_quartermaster_v162_epoch(
        journals_dir=iso_jdir,
        sidecars_dir=iso_sdir,
        capsule_path=tmp_path / "HIPPOCAMPUS_WAKE_CAPSULE.json",
        brief_path=tmp_path / "HIPPOCAMPUS_WAKE_BRIEF.md",
        scorecard_path=tmp_path / "AUTONOMY_SCORECARD.md",
        omnibus_v160_path=tmp_path / "NOTEBOOK_V9_TO_V160_OMNIBUS.md",
        omnibus_v151_path=tmp_path / "NOTEBOOK_V9_TO_V151_OMNIBUS.md",
        repo_root=REPO_ROOT,
        write_dossier=False,
        simd_pytest_telemetry={
            "v40_reference_duration_s": 54.0,
            "v42_full_suite_duration_s": 13.8,
            "full_suite_duration_s": 13.8,
            "speedup_factor": 3.91,
            "passed": 445,
            "failed": 0,
            "overflow_fallback_verified": True,
            "parity_probes_checked": 2,
            "parity_mismatches": 0,
        },
        deep_tier_pytest_passed=77,
        deep_tier_duration_s=35.0,
        cloud_run_deployed_v162=True,
        cloud_run_revision="dream-mcp-cortex-v162-test",
    )
    assert res["ok"] is True
    assert res["acceptance_predicate_report"]["passed"] is True
    assert res["acceptance_predicate_report"]["checked_count"] == 19
    tel = res["quartermaster_v162_telemetry"]
    assert tel["synthetic_physics_churn_frozen"] is True
    assert tel["total_theorems_indexed"] >= 115
    assert "CONJ-AUTO-116" not in (res["wake_capsule"].get("theorem_taste_index") or {})
    assert tel["max_mop_id"] == 89
    assert tel["max_plan_id"] >= 76
    assert tel["hw02d_l1_sku_crosswire_repaired"] is True
    assert tel["z3_eight_gate_verifier_active"] is True
    assert tel["jrn0054_sabotage_traps_caught"] >= 12
    assert tel["hw03_pendulum_psu_dossier_generated"] is True
    assert tel["master_consolidated_bench_cart_generated"] is True
    assert tel["owned_usbc_cables_deducted"] is True
    assert tel["human_fiduciary_signoff_required"] is True
    assert tel["actual_spend_executed_usd"] == 0.0
    assert tel["self_requeue_work_orders_published"] == 0
    assert tel["inline_completion_bytes"] <= 24576


@pytest.mark.deep
def test_deep_v162_public_github_and_all_six_quartermaster_files_pii_scrub() -> None:
    from dreamland.embodied_io import audit_hw_docs_pii_and_firewall, audit_public_github_release_readiness

    pub = audit_public_github_release_readiness(REPO_ROOT)
    hw = audit_hw_docs_pii_and_firewall(REPO_ROOT)
    assert pub["public_github_pii_and_gra_scrub_verified"] is True, pub["violations"][:5]
    assert hw["ok"] is True, hw["violations"][:5]
    for fname in (
        "HW02D_5MIC_CLOSURE_CART_DOSSIER.md",
        "hw02d_5mic_closure_cart.json",
        "HW03_PENDULUM_AND_BENCH_SUPPLY_DOSSIER.md",
        "hw03_pendulum_and_bench_supply_cart.json",
        "MASTER_CONSOLIDATED_BENCH_CART.md",
        "master_consolidated_bench_cart.json",
    ):
        assert any(fname in p for p in hw["files_scanned"]), f"Unscanned Quartermaster file: {fname}"
