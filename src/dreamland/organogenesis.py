"""Self-directed organogenesis solver, electrical bus-closure falsifier, and executable requisition emitter."""

from __future__ import annotations

import csv
import io
import itertools
import json
import math
import re
import struct
import urllib.parse
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

VALID_WORK_PACKAGES: tuple[str, ...] = ("WP1", "WP2", "WP3", "WP4", "WP5", "WP6")
WP_DEFINITIONS: dict[str, dict[str, tuple[str, ...]]] = {
    "WP1": {"exclusive_keywords": ("terrestrial lidar", "inclinometer")},
    "WP2": {"exclusive_keywords": ("vicon", "force-plate")},
    "WP3": {"exclusive_keywords": ("sony imx296", "940nm nir")},
    "WP4": {"exclusive_keywords": ("litert", "vertex ai", "snapdragon npu")},
    "WP5": {"exclusive_keywords": ("patent filing", "ip prosecution")},
    "WP6": {"exclusive_keywords": ("audit attestation", "bookkeeping")},
}
from dream_mcp.json_strict import assert_no_nan_or_inf
from dream_mcp.scrubber import scrub_payload, scrub_text

from dreamland.bitemporal_ledger import BiTemporalChronosLedger
from dreamland.interoception import DirectFieldTransducerGate, SiliconInteroceptor
from dreamland.pfo_sandbox import PFOSandboxEngine, ResidualTask

LINE_G1_UNIT_CAP_USD = 5000.0
LEGACY_PRICE_GOUGE_USD = 3000.0
FIDUCIARY_RESERVE_THRESHOLD_USD = 15000.0
DEFAULT_RAIL_A_CASH_BUDGET_USD = 240.0
DEFAULT_USB_POWER_BUDGET_MW = 2250.0

RAIL_A = "RAIL_A_DISTRIBUTOR_FASTADD"
RAIL_B = "RAIL_B_VENDOR_ISV_SEEDING"
RAIL_C = "RAIL_C_GRANT_LINE_G1_SCHEDULE"
RAIL_D = "RAIL_D_CUSTOM_KICAD_PCB_SYNTHESIS"

_USB_FRAME_MAGIC = 0xD24A
_USB_FRAME_HEADER_FMT = ">HBHH"
_USB_FRAME_HEADER_SIZE = struct.calcsize(_USB_FRAME_HEADER_FMT)
_MODALITY_WIRE_CODES: dict[str, int] = {
    "spad_dtof_8x8": 1,
    "tmr_magnetometer_3axis": 2,
    "ultrasonic_iq_85khz": 3,
    "capacitive_cdc_24bit": 4,
}
_WIRE_CODE_TO_MODALITY: dict[int, str] = {v: k for k, v in _MODALITY_WIRE_CODES.items()}

_WP_TAG_RE = re.compile(r"\b(WP[1-6])\b", re.IGNORECASE)
_COMP_RESTRICTED_RE = re.compile(
    r"(?i)\b(?:"
    r"pi\s+wage|pi\s+salary|owner\s+draw|owner\s+distribution|guaranteed\s+payment|"
    r"founder\s+salary|founder\s+wage|w-?2\s+(?:wage|salary|compensation)|"
    r"reasonable\s+compensation|entity\s+conversion"
    r")\b"
)


class StatutoryGateViolation(ValueError):
    """Raised when a staged procurement requisition violates entity statutory invariants."""


@dataclass(frozen=True)
class CandidateOrganSpec:
    """Raw physical, electrical, and economic parameters for an unflagged hardware/compute option."""

    option_id: str
    mpn: str
    distributor_sku: str
    manufacturer: str
    description: str
    modality: str
    work_package: str
    fisher_info_gain: float
    proper_time_uptime_gain: float
    unit_cost_usd: float
    power_mw: float
    logic_voltage_v: float
    max_tolerant_logic_v: float
    connector_standard: str
    requires_host_bridge: bool
    provides_host_bridge: bool = False
    supported_downstream_connectors: tuple[str, ...] = ()
    vendor_sample_eligible: bool = False
    raw_ic_mpn: str | None = None
    raw_ic_cost_usd: float = 0.0
    independent_power: bool = False
    deliverable_id: str = ""
    vendor_channel: str = "Authorized Electronics Distributor"

    def to_dict(self) -> dict[str, Any]:
        raw = asdict(self)
        raw["supported_downstream_connectors"] = list(self.supported_downstream_connectors)
        return raw


def open_organogenesis_candidate_universe() -> list[CandidateOrganSpec]:
    """Open 19-option physical and computational catalog with zero hardcoded selection flags."""
    return [
        # 1. USB-C Host Bridge Controller
        CandidateOrganSpec(
            option_id="OPT-01_RP2350_USBC_HOST",
            mpn="DEV-2350-QWIIC",
            distributor_sku="1568-DEV-2350-QWIIC-ND",
            manufacturer="Open Silicon Carrier",
            description="Dual-core RP2350 USB-C CDC-ACM host bridge with 3.3V 4-pin Qwiic I2C master rail",
            modality="usbc_host_bridge",
            work_package="WP3",
            fisher_info_gain=30.0,
            proper_time_uptime_gain=1.40,
            unit_cost_usd=15.00,
            power_mw=140.0,
            logic_voltage_v=3.3,
            max_tolerant_logic_v=3.6,
            connector_standard="USBC_HOST_ROOT",
            requires_host_bridge=False,
            provides_host_bridge=True,
            supported_downstream_connectors=("QWIIC_I2C_4PIN",),
            vendor_sample_eligible=False,
            raw_ic_mpn="RP2350A",
            raw_ic_cost_usd=0.80,
            deliverable_id="DEL-WP3-ORG-HOST",
        ),
        # 2-3. 8x8 SPAD Photon Histogram dToF
        CandidateOrganSpec(
            option_id="OPT-02_VL53L8CX_QWIIC",
            mpn="SEN-24161",
            distributor_sku="1568-SEN-24161-ND",
            manufacturer="STMicroelectronics Ecosystem",
            description="8x8 multizone SPAD direct time-of-flight ranging breakout with 3.3V Qwiic interface",
            modality="spad_dtof_8x8",
            work_package="WP3",
            fisher_info_gain=18500.0,
            proper_time_uptime_gain=0.25,
            unit_cost_usd=34.95,
            power_mw=95.0,
            logic_voltage_v=3.3,
            max_tolerant_logic_v=3.6,
            connector_standard="QWIIC_I2C_4PIN",
            requires_host_bridge=True,
            vendor_sample_eligible=True,
            raw_ic_mpn="VL53L8CHV0GC/1",
            raw_ic_cost_usd=7.80,
            deliverable_id="DEL-WP3-ORG-SPAD",
        ),
        CandidateOrganSpec(
            option_id="OPT-03_LEGACY_OPT_SCANNER",
            mpn="LEG-OPT-SCAN-2400",
            distributor_sku="LEGACY-OPT-2400",
            manufacturer="Legacy Optical Bench",
            description="Legacy motorized optical scanning bench head requiring AC mains and Ethernet",
            modality="spad_dtof_8x8",
            work_package="WP3",
            fisher_info_gain=21000.0,
            proper_time_uptime_gain=0.05,
            unit_cost_usd=2400.00,
            power_mw=12000.0,
            logic_voltage_v=5.0,
            max_tolerant_logic_v=5.2,
            connector_standard="ETH_AC_BENCHTOP",
            requires_host_bridge=True,
            independent_power=True,
            deliverable_id="DEL-WP3-ORG-SPAD-LEG",
            vendor_channel="Legacy Benchtop Catalog",
        ),
        # 4-6. 3-Axis Magnetic Vector Sensing (Orphan 1.8V Shuttle 3.0 vs Closed 3.3V Qwiic vs Fluxgate)
        CandidateOrganSpec(
            option_id="OPT-04_BMM350_SHUTTLE_1V8",
            mpn="0330.SB0.350-001",
            distributor_sku="828-0330.SB0.350-001-ND",
            manufacturer="Bosch Sensortec",
            description="3-axis TMR magnetometer on 28-pin 1.27mm Shuttle 3.0 daughterboard (1.8V logic only)",
            modality="tmr_magnetometer_3axis",
            work_package="WP3",
            fisher_info_gain=48000.0,
            proper_time_uptime_gain=0.20,
            unit_cost_usd=28.00,
            power_mw=2.0,
            logic_voltage_v=1.8,
            max_tolerant_logic_v=1.98,
            connector_standard="SHUTTLE_3_0_28PIN_1P27MM",
            requires_host_bridge=True,
            vendor_sample_eligible=True,
            raw_ic_mpn="BMM350",
            raw_ic_cost_usd=2.65,
            deliverable_id="DEL-WP3-ORG-TMR-SH",
        ),
        CandidateOrganSpec(
            option_id="OPT-05_MMC5983MA_QWIIC",
            mpn="SEN-19921",
            distributor_sku="1568-SEN-19921-ND",
            manufacturer="MEMSIC Ecosystem",
            description="High-sensitivity 3-axis anisotropic magnetoresistive vector breakout (3.3V Qwiic)",
            modality="tmr_magnetometer_3axis",
            work_package="WP3",
            fisher_info_gain=42000.0,
            proper_time_uptime_gain=0.25,
            unit_cost_usd=19.95,
            power_mw=5.5,
            logic_voltage_v=3.3,
            max_tolerant_logic_v=3.6,
            connector_standard="QWIIC_I2C_4PIN",
            requires_host_bridge=True,
            vendor_sample_eligible=False,
            raw_ic_mpn="MMC5983MA",
            raw_ic_cost_usd=2.90,
            deliverable_id="DEL-WP3-ORG-MAG",
        ),
        CandidateOrganSpec(
            option_id="OPT-06_LEGACY_FLUXGATE",
            mpn="LEG-FLUX-1850",
            distributor_sku="LEGACY-FLUX-1850",
            manufacturer="Legacy Magnetics Lab",
            description="Legacy RS-232 benchtop fluxgate magnetometer unit requiring AC power rail",
            modality="tmr_magnetometer_3axis",
            work_package="WP3",
            fisher_info_gain=55000.0,
            proper_time_uptime_gain=0.05,
            unit_cost_usd=1850.00,
            power_mw=9500.0,
            logic_voltage_v=5.0,
            max_tolerant_logic_v=5.5,
            connector_standard="RS232_AC_BENCHTOP",
            requires_host_bridge=True,
            independent_power=True,
            deliverable_id="DEL-WP3-ORG-MAG-LEG",
            vendor_channel="Legacy Benchtop Catalog",
        ),
        # 7. Sub-Pascal Barometric Infrasound
        CandidateOrganSpec(
            option_id="OPT-07_ICP20100_QWIIC",
            mpn="SEN-21221",
            distributor_sku="1568-SEN-21221-ND",
            manufacturer="TDK InvenSense Ecosystem",
            description="Sub-Pascal capacitive barometric infrasound and differential pressure breakout (3.3V Qwiic)",
            modality="sub_pascal_barometric_infrasound",
            work_package="WP3",
            fisher_info_gain=26000.0,
            proper_time_uptime_gain=0.35,
            unit_cost_usd=16.95,
            power_mw=1.5,
            logic_voltage_v=3.3,
            max_tolerant_logic_v=3.6,
            connector_standard="QWIIC_I2C_4PIN",
            requires_host_bridge=True,
            vendor_sample_eligible=False,
            raw_ic_mpn="ICP-20100",
            raw_ic_cost_usd=2.40,
            deliverable_id="DEL-WP3-ORG-BARO",
        ),
        # 8. Far-IR Thermal Bolometry Array
        CandidateOrganSpec(
            option_id="OPT-08_MLX90640_QWIIC",
            mpn="SEN-14843",
            distributor_sku="1568-SEN-14843-ND",
            manufacturer="Melexis Ecosystem",
            description="32x24 far-IR thermal bolometry array breakout with 3.3V Qwiic bus",
            modality="far_ir_thermal_bolometry",
            work_package="WP3",
            fisher_info_gain=12000.0,
            proper_time_uptime_gain=0.20,
            unit_cost_usd=64.95,
            power_mw=75.0,
            logic_voltage_v=3.3,
            max_tolerant_logic_v=3.6,
            connector_standard="QWIIC_I2C_4PIN",
            requires_host_bridge=True,
            vendor_sample_eligible=True,
            raw_ic_mpn="MLX90640ESF-BAB",
            raw_ic_cost_usd=29.50,
            deliverable_id="DEL-WP3-ORG-FIR",
        ),
        # 9-10. 85 kHz Ultrasonic I/Q Phase-Envelope (Orphan 1.8V Flex vs Standalone USB-C EVK)
        CandidateOrganSpec(
            option_id="OPT-09_CH201_FLEX_1V8",
            mpn="MOD_CH201",
            distributor_sku="1428-MOD_CH201-ND",
            manufacturer="TDK Chirp Microsystems",
            description="85 kHz MEMS ultrasonic I/Q daughterboard on 1.8V 16-pin SmartSonic flex ribbon",
            modality="ultrasonic_iq_85khz",
            work_package="WP3",
            fisher_info_gain=32000.0,
            proper_time_uptime_gain=0.18,
            unit_cost_usd=39.00,
            power_mw=1.2,
            logic_voltage_v=1.8,
            max_tolerant_logic_v=1.98,
            connector_standard="SMARTSONIC_1V8_FLEX_16PIN",
            requires_host_bridge=True,
            vendor_sample_eligible=True,
            raw_ic_mpn="CH201-00-01",
            raw_ic_cost_usd=5.85,
            deliverable_id="DEL-WP3-ORG-US-FLX",
        ),
        CandidateOrganSpec(
            option_id="OPT-10_DK_CH201_EVK",
            mpn="DK-CH201",
            distributor_sku="1428-DK-CH201-ND",
            manufacturer="TDK Chirp Microsystems",
            description="Complete SmartSonic CH201 USB-C evaluation kit with onboard 1.8V host and translator",
            modality="ultrasonic_iq_85khz",
            work_package="WP3",
            fisher_info_gain=34000.0,
            proper_time_uptime_gain=0.30,
            unit_cost_usd=198.00,
            power_mw=160.0,
            logic_voltage_v=1.8,
            max_tolerant_logic_v=5.0,
            connector_standard="USBC_STANDALONE_EVK",
            requires_host_bridge=False,
            vendor_sample_eligible=True,
            deliverable_id="DEL-WP3-ORG-US-EVK",
        ),
        # 11-13. 24-Bit Femtofarad Capacitive-Dielectric CDC vs Legacy >$3k EVM vs >$5k LCR Rack
        CandidateOrganSpec(
            option_id="OPT-11_AD7746_QWIIC",
            mpn="AD7746ARUZ-MOD",
            distributor_sku="AD7746ARUZ-RL7-ND",
            manufacturer="Analog Devices Ecosystem",
            description="24-bit sigma-delta femtofarad capacitive-dielectric converter carrier (3.3V Qwiic)",
            modality="capacitive_cdc_24bit",
            work_package="WP3",
            fisher_info_gain=95000.0,
            proper_time_uptime_gain=0.35,
            unit_cost_usd=29.40,
            power_mw=3.5,
            logic_voltage_v=3.3,
            max_tolerant_logic_v=3.6,
            connector_standard="QWIIC_I2C_4PIN",
            requires_host_bridge=True,
            vendor_sample_eligible=False,
            raw_ic_mpn="AD7746ARUZ",
            raw_ic_cost_usd=14.90,
            deliverable_id="DEL-WP3-ORG-CDC",
        ),
        CandidateOrganSpec(
            option_id="OPT-12_LEGACY_CAP_EVM",
            mpn="LEG-CAP-EVM-3150",
            distributor_sku="LEGACY-CAP-3150",
            manufacturer="Legacy Precision Instrumentation",
            description="Legacy benchtop capacitive evaluation chassis exceeding $3,000 efficiency threshold",
            modality="capacitive_cdc_24bit",
            work_package="WP3",
            fisher_info_gain=98000.0,
            proper_time_uptime_gain=0.05,
            unit_cost_usd=3150.00,
            power_mw=18000.0,
            logic_voltage_v=5.0,
            max_tolerant_logic_v=5.2,
            connector_standard="GPIB_AC_BENCHTOP",
            requires_host_bridge=True,
            independent_power=True,
            deliverable_id="DEL-WP3-ORG-CDC-LEG",
            vendor_channel="Legacy Benchtop Catalog",
        ),
        CandidateOrganSpec(
            option_id="OPT-13_BENCH_LCR_RACK",
            mpn="LEG-LCR-RACK-6200",
            distributor_sku="LEGACY-LCR-6200",
            manufacturer="Legacy Precision Instrumentation",
            description="Rackmount precision LCR impedance analyzer exceeding Line G.1 $5,000 unit cap",
            modality="capacitive_cdc_24bit",
            work_package="WP3",
            fisher_info_gain=110000.0,
            proper_time_uptime_gain=0.05,
            unit_cost_usd=6200.00,
            power_mw=45000.0,
            logic_voltage_v=5.0,
            max_tolerant_logic_v=5.2,
            connector_standard="GPIB_AC_BENCHTOP",
            requires_host_bridge=True,
            independent_power=True,
            deliverable_id="DEL-WP3-ORG-LCR-CAP",
            vendor_channel="Legacy Benchtop Catalog",
        ),
        # 14. GNSS 1-PPS Proper-Time Disciplined Clock
        CandidateOrganSpec(
            option_id="OPT-14_NEOM9N_1PPS",
            mpn="GPS-17285",
            distributor_sku="1568-GPS-17285-ND",
            manufacturer="u-blox Ecosystem",
            description="Multi-constellation GNSS receiver with 1-PPS timing pulse for proper-time discipline",
            modality="gnss_1pps_proper_time",
            work_package="WP3",
            fisher_info_gain=9500.0,
            proper_time_uptime_gain=0.95,
            unit_cost_usd=69.95,
            power_mw=110.0,
            logic_voltage_v=3.3,
            max_tolerant_logic_v=3.6,
            connector_standard="QWIIC_I2C_4PIN",
            requires_host_bridge=True,
            vendor_sample_eligible=False,
            raw_ic_mpn="NEO-M9N-00B",
            raw_ic_cost_usd=24.00,
            deliverable_id="DEL-WP3-ORG-1PPS",
        ),
        # 15. Coherent RF / SDR Transceiver
        CandidateOrganSpec(
            option_id="OPT-15_RTLSDR_TCXO",
            mpn="RTL-SDR-BLOG-V4",
            distributor_sku="RTL-SDR-V4-ND",
            manufacturer="Open RF Collective",
            description="TCXO-disciplined wideband USB software-defined radio receiver for ambient RF sensing",
            modality="coherent_rf_sdr",
            work_package="WP3",
            fisher_info_gain=22000.0,
            proper_time_uptime_gain=0.40,
            unit_cost_usd=39.95,
            power_mw=820.0,
            logic_voltage_v=5.0,
            max_tolerant_logic_v=5.2,
            connector_standard="USBC_STANDALONE_EVK",
            requires_host_bridge=False,
            vendor_sample_eligible=False,
            deliverable_id="DEL-WP3-ORG-SDR",
        ),
        # 16. Always-On Low-Wattage Sleep Cortex Host (WP4)
        CandidateOrganSpec(
            option_id="OPT-16_SLEEP_CORTEX_HOST",
            mpn="SC1112",
            distributor_sku="2648-SC1112-ND",
            manufacturer="Embedded Compute Foundation",
            description="Always-on 8GB low-wattage embedded host for continuous sleep incubation",
            modality="sleep_cortex_host",
            work_package="WP4",
            fisher_info_gain=1500.0,
            proper_time_uptime_gain=1.65,
            unit_cost_usd=115.00,
            power_mw=6000.0,
            logic_voltage_v=3.3,
            max_tolerant_logic_v=3.6,
            connector_standard="USBC_STANDALONE_EVK",
            requires_host_bridge=False,
            independent_power=True,
            vendor_sample_eligible=False,
            deliverable_id="DEL-WP4-ORG-HOST",
        ),
        # 17. Systolic Cloud Compute Credits (WP4)
        CandidateOrganSpec(
            option_id="OPT-17_WP4_CLOUD_CREDITS",
            mpn="CLOUD-ISV-SEED-WP4",
            distributor_sku="CLOUD-SEED-WP4",
            manufacturer="Cloud Startup Credit Program",
            description="Non-dilutive cloud systolic tensor consolidation compute credit tranche",
            modality="systolic_cloud_compute",
            work_package="WP4",
            fisher_info_gain=8000.0,
            proper_time_uptime_gain=1.80,
            unit_cost_usd=2500.00,
            power_mw=0.0,
            logic_voltage_v=0.0,
            max_tolerant_logic_v=5.0,
            connector_standard="CLOUD_HTTPS_BUS",
            requires_host_bridge=False,
            independent_power=True,
            vendor_sample_eligible=True,
            deliverable_id="DEL-WP4-ORG-CREDITS",
            vendor_channel="Cloud Startup Credit Program",
        ),
        # 18. Closed-Loop 2-Axis Micro-Gimbal Actuation (WP3)
        CandidateOrganSpec(
            option_id="OPT-18_MICRO_GIMBAL_16B",
            mpn="ROB-GIMBAL-16B",
            distributor_sku="ROB-GIMBAL-16B-ND",
            manufacturer="Precision Motion Systems",
            description="Closed-loop 2-axis micro-gimbal stage with 16-bit magnetic encoders",
            modality="closed_loop_micro_actuation",
            work_package="WP3",
            fisher_info_gain=14000.0,
            proper_time_uptime_gain=0.45,
            unit_cost_usd=340.00,
            power_mw=420.0,
            logic_voltage_v=3.3,
            max_tolerant_logic_v=5.0,
            connector_standard="USBC_STANDALONE_EVK",
            requires_host_bridge=False,
            independent_power=True,
            deliverable_id="DEL-WP3-ORG-GIMBAL",
        ),
        # 19. Traceable Physical Calibration Standard (WP1)
        CandidateOrganSpec(
            option_id="OPT-19_CAL_TOTEM_REF",
            mpn="CAL-TOTEM-NP0-500MM",
            distributor_sku="CAL-TOTEM-500-ND",
            manufacturer="Traceable Metrology Supplier",
            description="Traceable optical-acoustic-capacitive physical calibration totem standard",
            modality="physical_calibration_standard",
            work_package="WP1",
            fisher_info_gain=29000.0,
            proper_time_uptime_gain=0.30,
            unit_cost_usd=485.00,
            power_mw=0.0,
            logic_voltage_v=0.0,
            max_tolerant_logic_v=5.0,
            connector_standard="PASSIVE_CALIBRATION_ARTIFACT",
            requires_host_bridge=False,
            independent_power=True,
            deliverable_id="DEL-WP1-ORG-TOTEM",
            vendor_channel="Traceable Metrology Supplier",
        ),
    ]


class InterfaceBusFalsifier:
    """Clean-room electrical, logic-rail, connector, power-budget, and cap-threshold falsifier."""

    def __init__(
        self,
        *,
        usb_power_budget_mw: float = DEFAULT_USB_POWER_BUDGET_MW,
        unit_cap_usd: float = LINE_G1_UNIT_CAP_USD,
        price_gouge_usd: float = LEGACY_PRICE_GOUGE_USD,
    ) -> None:
        self.usb_power_budget_mw = float(usb_power_budget_mw)
        self.unit_cap_usd = float(unit_cap_usd)
        self.price_gouge_usd = float(price_gouge_usd)

    def audit_topology(
        self,
        topology_id: str,
        items: Sequence[CandidateOrganSpec],
        *,
        custom_carrier_active: bool = False,
        custom_carrier_connectors: Sequence[str] = (
            "QWIIC_I2C_4PIN",
            "SHUTTLE_3_0_28PIN_1P27MM",
            "SMARTSONIC_1V8_FLEX_16PIN",
        ),
        dual_rail_level_translator: bool = False,
    ) -> dict[str, Any]:
        """Verify electrical, connector, voltage-rail, power-budget, and statutory cap closure."""
        violations: list[dict[str, Any]] = []
        hosts = [item for item in items if item.provides_host_bridge]
        has_host = bool(hosts) or custom_carrier_active

        supported_conns: set[str] = set()
        host_voltages: set[float] = set()
        for h in hosts:
            supported_conns.update(h.supported_downstream_connectors)
            host_voltages.add(h.logic_voltage_v)
        if custom_carrier_active:
            supported_conns.update(custom_carrier_connectors)
            host_voltages.add(3.3)
            if dual_rail_level_translator:
                host_voltages.add(1.8)

        total_bus_power_mw = 0.0
        for item in items:
            if not item.independent_power:
                total_bus_power_mw += float(item.power_mw)

            if item.unit_cost_usd >= self.unit_cap_usd:
                violations.append(
                    {
                        "code": "STATUTORY_UNIT_CAP_EXCEEDED",
                        "option_id": item.option_id,
                        "mpn": item.mpn,
                        "detail": (
                            f"unit_cost_usd=${item.unit_cost_usd:.2f} >= "
                            f"${self.unit_cap_usd:.2f} Line G.1 cap"
                        ),
                    }
                )
            elif item.unit_cost_usd > self.price_gouge_usd and "BENCHTOP" in item.connector_standard:
                info_per_usd = math.log2(1.0 + item.fisher_info_gain) / max(0.01, item.unit_cost_usd)
                violations.append(
                    {
                        "code": "PRICE_GOUGED_LEGACY_EVM",
                        "option_id": item.option_id,
                        "mpn": item.mpn,
                        "detail": (
                            f"Legacy benchtop unit ${item.unit_cost_usd:.2f} > ${self.price_gouge_usd:.2f} "
                            f"(info_per_usd={info_per_usd:.5f}, connector={item.connector_standard})"
                        ),
                    }
                )

            if item.requires_host_bridge:
                if not has_host:
                    violations.append(
                        {
                            "code": "MISSING_USBC_HOST_BRIDGE",
                            "option_id": item.option_id,
                            "mpn": item.mpn,
                            "detail": f"{item.mpn} requires a USB-C host bridge; none present in topology",
                        }
                    )
                else:
                    if item.connector_standard not in supported_conns:
                        violations.append(
                            {
                                "code": "ORPHAN_CONNECTOR_TOPOLOGY_MISMATCH",
                                "option_id": item.option_id,
                                "mpn": item.mpn,
                                "detail": (
                                    f"{item.mpn} uses {item.connector_standard}, unsupported by host "
                                    f"connectors {sorted(supported_conns)}"
                                ),
                            }
                        )
                    if not (custom_carrier_active and dual_rail_level_translator):
                        for h_v in sorted(host_voltages):
                            if item.max_tolerant_logic_v < h_v:
                                violations.append(
                                    {
                                        "code": "LOGIC_VOLTAGE_RAIL_OVERDRIVE_HAZARD",
                                        "option_id": item.option_id,
                                        "mpn": item.mpn,
                                        "detail": (
                                            f"{item.mpn} max logic {item.max_tolerant_logic_v:.2f}V < "
                                            f"host bus {h_v:.2f}V (requires 1.8V LDO + level translator)"
                                        ),
                                    }
                                )

        if total_bus_power_mw > self.usb_power_budget_mw:
            violations.append(
                {
                    "code": "USB_POWER_BUDGET_EXCEEDED",
                    "option_id": topology_id,
                    "mpn": "USB-C-BUS",
                    "detail": (
                        f"Bus draw {total_bus_power_mw:.1f} mW exceeds "
                        f"budget {self.usb_power_budget_mw:.1f} mW"
                    ),
                }
            )

        return {
            "topology_id": topology_id,
            "valid": len(violations) == 0,
            "has_host_bridge": has_host,
            "bus_power_mw": round(total_bus_power_mw, 2),
            "usb_power_budget_mw": self.usb_power_budget_mw,
            "violations": violations,
        }

    def run_adversarial_topology_probes(
        self,
        catalog: Sequence[CandidateOrganSpec],
    ) -> list[dict[str, Any]]:
        """Refute naive unclosed daughterboard mixes and price-gouged/over-cap benchtop units."""
        by_id = {c.option_id: c for c in catalog}
        probes = [
            (
                "REFUTE-01_NAIVE_4BOARD_ORPHAN_DAUGHTERBOARD_MIX",
                [
                    by_id["OPT-01_RP2350_USBC_HOST"],
                    by_id["OPT-02_VL53L8CX_QWIIC"],
                    by_id["OPT-04_BMM350_SHUTTLE_1V8"],
                    by_id["OPT-09_CH201_FLEX_1V8"],
                    by_id["OPT-11_AD7746_QWIIC"],
                ],
                "Naive 4-board mix wiring 28-pin 1.27mm Shuttle 3.0 & 1.8V SmartSonic flex directly onto 3.3V Qwiic bus",
            ),
            (
                "REFUTE-02_MISSING_USBC_HOST_BRIDGE",
                [
                    by_id["OPT-02_VL53L8CX_QWIIC"],
                    by_id["OPT-11_AD7746_QWIIC"],
                ],
                "Raw sensor daughterboards lacking a USB-C CDC-ACM host bridge controller",
            ),
            (
                "REFUTE-03_PRICE_GOUGED_LEGACY_CAP_EVM_3150",
                [
                    by_id["OPT-01_RP2350_USBC_HOST"],
                    by_id["OPT-12_LEGACY_CAP_EVM"],
                ],
                "Legacy $3,150 benchtop capacitive evaluation chassis violating price-efficiency & bus closure",
            ),
            (
                "REFUTE-04_OVER_CAP_LCR_ANALYZER_6200",
                [
                    by_id["OPT-01_RP2350_USBC_HOST"],
                    by_id["OPT-13_BENCH_LCR_RACK"],
                ],
                "Rackmount $6,200 LCR impedance analyzer breaching Line G.1 $5,000 unit cap",
            ),
            (
                "REFUTE-05_LEGACY_OPTICAL_AND_FLUXGATE_BENCH",
                [
                    by_id["OPT-01_RP2350_USBC_HOST"],
                    by_id["OPT-03_LEGACY_OPT_SCANNER"],
                    by_id["OPT-06_LEGACY_FLUXGATE"],
                ],
                "Heavy AC benchtop optical scanner & RS-232 fluxgate units unsuited to USB-C bus topology",
            ),
        ]
        refutations: list[dict[str, Any]] = []
        for tid, items, summary in probes:
            audit = self.audit_topology(tid, items, custom_carrier_active=False)
            if audit["valid"]:
                raise RuntimeError(f"Expected adversarial topology '{tid}' to be refuted")
            refutations.append(
                {
                    "topology_id": tid,
                    "summary": summary,
                    "refuted": True,
                    "parts": [i.mpn for i in items],
                    "violation_codes": sorted({v["code"] for v in audit["violations"]}),
                    "violations": audit["violations"],
                }
            )
        return refutations


class StatutoryProcurementGate:
    """Enforces unit-cost cap, compensation lock, orthogonal WP1..WP6, and human fiduciary invariants."""

    def __init__(
        self,
        *,
        unit_cost_cap_usd: float = LINE_G1_UNIT_CAP_USD,
        fiduciary_reserve_threshold_usd: float = FIDUCIARY_RESERVE_THRESHOLD_USD,
    ) -> None:
        self.unit_cost_cap_usd = float(unit_cost_cap_usd)
        self.fiduciary_reserve_threshold_usd = float(fiduciary_reserve_threshold_usd)

    @staticmethod
    def check_item_wp_isolation(item: Mapping[str, Any]) -> None:
        wp = str(item.get("work_package", "")).strip()
        if wp not in VALID_WORK_PACKAGES:
            raise StatutoryGateViolation(f"Invalid work_package {wp!r} for {item.get('mpn')}")
        combined = " ".join(
            str(item.get(field, ""))
            for field in ("mpn", "description", "vendor_channel", "deliverable_id")
        )
        scrub_text(combined, f"organogenesis:{item.get('mpn', 'item')}")
        if _COMP_RESTRICTED_RE.search(combined):
            raise StatutoryGateViolation(
                f"Restricted compensation terminology detected in {item.get('mpn')}"
            )
        norm = re.sub(r"\s+", " ", combined.lower())
        tags = {m.upper() for m in _WP_TAG_RE.findall(combined)}
        foreign_tags = tags - {wp}
        if foreign_tags:
            raise StatutoryGateViolation(
                f"Cross-WP tag overlap on {item.get('mpn')}: item={wp}, foreign={sorted(foreign_tags)}"
            )
        for other_wp, meta in WP_DEFINITIONS.items():
            if other_wp == wp:
                continue
            for kw in meta.get("exclusive_keywords", ()):
                if kw.lower() in norm:
                    raise StatutoryGateViolation(
                        f"Cross-WP keyword overlap on {item.get('mpn')}: "
                        f"item={wp} matches {other_wp} keyword {kw!r}"
                    )

    def validate_requisition(self, req: Mapping[str, Any]) -> dict[str, Any]:
        try:
            assert_no_nan_or_inf(dict(req))
        except Exception as exc:
            raise StatutoryGateViolation(f"Non-finite value in requisition: {exc}") from exc
        scrub_payload(dict(req))

        audit = req.get("statutory_audit")
        if not isinstance(audit, Mapping):
            raise StatutoryGateViolation("Requisition missing statutory_audit object")
        if req.get("human_fiduciary_signoff_required") is not True or audit.get("human_fiduciary_signoff_required") is not True:
            raise StatutoryGateViolation("Mandatory human_fiduciary_signoff_required must be strictly True")
        if audit.get("autonomous_purchase_execution_permitted") is not False:
            raise StatutoryGateViolation("Autonomous purchase execution is strictly prohibited")
        if audit.get("outbound_vendor_transmission_permitted") is not False:
            raise StatutoryGateViolation("Autonomous outbound vendor transmission is strictly prohibited")
        if float(audit.get("personal_pi_wage_draw_usd", -1.0)) != 0.0:
            raise StatutoryGateViolation("Protected Work Environment violated: personal draw must be 0.0")
        if audit.get("entity_election_locked_false") is not False:
            raise StatutoryGateViolation("Entity election lock must remain False")
        if float(audit.get("fiduciary_reserve_threshold_usd", 0.0)) != self.fiduciary_reserve_threshold_usd:
            raise StatutoryGateViolation("Fiduciary reserve threshold mismatch")

        organs = req.get("chosen_organs")
        if not isinstance(organs, list) or not organs:
            raise StatutoryGateViolation("chosen_organs must be a non-empty list")
        for item in organs:
            cost = float(item.get("unit_cost_usd", -1.0))
            if not math.isfinite(cost) or cost <= 0.0 or cost >= self.unit_cost_cap_usd:
                raise StatutoryGateViolation(
                    f"Organ {item.get('mpn')} unit_cost_usd={cost} violates (0, {self.unit_cost_cap_usd}) Line G.1 cap"
                )
            self.check_item_wp_isolation(item)

        return {
            "passed": True,
            "items_checked": len(organs),
            "max_unit_cost_usd": round(max(float(i["unit_cost_usd"]) for i in organs), 2),
            "unit_cost_cap_usd": self.unit_cost_cap_usd,
            "wp_disjointness_verified": True,
            "personal_pi_wage_draw_usd": 0.0,
            "fiduciary_reserve_threshold_usd": self.fiduciary_reserve_threshold_usd,
            "human_fiduciary_signoff_required": True,
        }


class AutonomousOrganogenesisSolver:
    """Exact constrained optimizer over electrically valid topologies and 4 corporate acquisition rails."""

    def __init__(
        self,
        *,
        bus_falsifier: InterfaceBusFalsifier | None = None,
        statutory_gate: StatutoryProcurementGate | None = None,
        rail_a_cash_budget_usd: float = DEFAULT_RAIL_A_CASH_BUDGET_USD,
    ) -> None:
        self.bus_falsifier = bus_falsifier or InterfaceBusFalsifier()
        self.statutory_gate = statutory_gate or StatutoryProcurementGate()
        self.rail_a_cash_budget_usd = float(rail_a_cash_budget_usd)

    @staticmethod
    def _item_value(item: CandidateOrganSpec, flip_weight: float) -> float:
        return (
            0.5 * math.log2(1.0 + max(0.0, item.fisher_info_gain)) * (1.0 + flip_weight)
            + 6.5 * max(0.0, item.proper_time_uptime_gain)
        )

    def solve(
        self,
        *,
        catalog: Sequence[CandidateOrganSpec] | None = None,
        routed_deficits: Sequence[Mapping[str, Any]] = (),
    ) -> dict[str, Any]:
        """Run bus-closure refutations and solve the 4-rail organogenesis optimization problem."""
        universe = list(catalog) if catalog is not None else open_organogenesis_candidate_universe()
        flip_by_mod = {
            str(d["modality"]): float(d.get("boundary_flip_prob", 0.15))
            for d in routed_deficits
        }
        refutations = self.bus_falsifier.run_adversarial_topology_probes(universe)

        # Filter out hard statutory / legacy price-gouged benchtop items before subset optimization
        eligible: list[CandidateOrganSpec] = []
        vetoed_items: list[dict[str, Any]] = []
        for item in universe:
            if item.unit_cost_usd >= self.statutory_gate.unit_cost_cap_usd:
                vetoed_items.append(
                    {
                        **item.to_dict(),
                        "veto_code": "STATUTORY_UNIT_CAP_EXCEEDED",
                        "veto_reason": f"${item.unit_cost_usd:.2f} >= ${self.statutory_gate.unit_cost_cap_usd:.2f} Line G.1 cap",
                    }
                )
            elif item.unit_cost_usd > LEGACY_PRICE_GOUGE_USD and "BENCHTOP" in item.connector_standard:
                vetoed_items.append(
                    {
                        **item.to_dict(),
                        "veto_code": "PRICE_GOUGED_LEGACY_EVM",
                        "veto_reason": f"Benchtop legacy unit ${item.unit_cost_usd:.2f} > ${LEGACY_PRICE_GOUGE_USD:.2f}",
                    }
                )
            else:
                eligible.append(item)

        # Exact constrained subset optimization for Rail A (WP3 immediate USB-C cash micro-budget)
        rail_a_pool = [
            item
            for item in eligible
            if item.work_package == "WP3"
            and item.unit_cost_usd <= self.rail_a_cash_budget_usd
            and item.modality != "closed_loop_micro_actuation"
        ]
        # Exclude physically unclosed connectors directly via InterfaceBusFalsifier inside subset search
        best_score = -1.0
        best_subset: tuple[CandidateOrganSpec, ...] = ()
        best_cost = float("inf")
        host_items = [i for i in rail_a_pool if i.provides_host_bridge]
        periph_items = [i for i in rail_a_pool if not i.provides_host_bridge]

        for host in host_items:
            compat_periphs: list[CandidateOrganSpec] = []
            for p in periph_items:
                if self.bus_falsifier.audit_topology("CHECK", [host, p], custom_carrier_active=False)["valid"]:
                    compat_periphs.append(p)
            for r in range(1, len(compat_periphs) + 1):
                for comb in itertools.combinations(compat_periphs, r):
                    mods = [p.modality for p in comb]
                    if len(mods) != len(set(mods)):
                        continue
                    subset = (host, *comb)
                    cost = round(sum(i.unit_cost_usd for i in subset), 2)
                    if cost > self.rail_a_cash_budget_usd:
                        continue
                    bus_audit = self.bus_falsifier.audit_topology("RAIL_A_SUBSET", subset, custom_carrier_active=False)
                    if not bus_audit["valid"]:
                        continue
                    score = sum(self._item_value(i, flip_by_mod.get(i.modality, 0.15)) for i in subset)
                    if (score > best_score + 1e-9) or (abs(score - best_score) <= 1e-9 and cost < best_cost):
                        best_score = score
                        best_subset = subset
                        best_cost = cost

        rail_a_ids = {i.option_id for i in best_subset}
        rail_a_modalities = {i.modality for i in best_subset}
        rail_a_audit = self.bus_falsifier.audit_topology(
            "RAIL_A_SELECTED_TOPOLOGY",
            best_subset,
            custom_carrier_active=False,
        )

        # Assign remaining eligible items across Rail B ($0-cash ISV seeding) and Rail C (Grant Line G.1)
        rail_b_items: list[CandidateOrganSpec] = []
        rail_c_items: list[CandidateOrganSpec] = []
        for item in eligible:
            if item.option_id in rail_a_ids:
                continue
            if item.vendor_sample_eligible:
                # Seed unacquired modalities plus low-voltage raw-IC reference daughterboards for Rail D validation
                if item.modality not in rail_a_modalities or (item.logic_voltage_v < 3.3 and item.raw_ic_mpn is not None):
                    rail_b_items.append(item)
            else:
                if item.modality not in rail_a_modalities:
                    rail_c_items.append(item)

        # Rail D — Custom KiCad dual-rail (3.3V + 1.8V level-translated) carrier PCB consolidating raw silicon ICs
        raw_ic_candidates = [i for i in eligible if i.raw_ic_mpn is not None and i.raw_ic_cost_usd > 0.0]
        # Deduplicate raw ICs by MPN
        dedup_ics: dict[str, CandidateOrganSpec] = {}
        for item in raw_ic_candidates:
            assert item.raw_ic_mpn is not None
            dedup_ics.setdefault(item.raw_ic_mpn, item)
        rail_d_audit = self.bus_falsifier.audit_topology(
            "RAIL_D_CUSTOM_CARRIER_TOPOLOGY",
            list(dedup_ics.values()),
            custom_carrier_active=True,
            dual_rail_level_translator=True,
        )
        if not rail_d_audit["valid"]:
            raise RuntimeError(f"Rail D custom carrier failed electrical closure: {rail_d_audit}")

        raw_ic_bom_usd = round(sum(i.raw_ic_cost_usd for i in dedup_ics.values()) + 4.85, 2)  # +LDO/translator/passives

        def _annotate(item: CandidateOrganSpec, rail: str, cash_cost: float) -> dict[str, Any]:
            row = item.to_dict()
            row["acquisition_rail"] = rail
            row["immediate_cash_usd"] = round(cash_cost, 2)
            row["computed_value_score"] = round(self._item_value(item, flip_by_mod.get(item.modality, 0.15)), 4)
            return row

        chosen_organs: list[dict[str, Any]] = []
        for item in sorted(best_subset, key=lambda x: x.unit_cost_usd):
            chosen_organs.append(_annotate(item, RAIL_A, item.unit_cost_usd))
        for item in sorted(rail_b_items, key=lambda x: -x.unit_cost_usd):
            chosen_organs.append(_annotate(item, RAIL_B, 0.0))
        for item in sorted(rail_c_items, key=lambda x: (x.work_package, x.unit_cost_usd)):
            chosen_organs.append(_annotate(item, RAIL_C, 0.0))

        total_immediate_cash = round(sum(i.unit_cost_usd for i in best_subset), 2)
        zero_cash_seeded = round(sum(i.unit_cost_usd for i in rail_b_items), 2)
        grant_routed = round(sum(i.unit_cost_usd for i in rail_c_items), 2)

        wp_routing: dict[str, dict[str, Any]] = {}
        for row in chosen_organs:
            wp = str(row["work_package"])
            b = wp_routing.setdefault(
                wp,
                {"work_package": wp, "item_count": 0, "total_value_usd": 0.0, "immediate_cash_usd": 0.0, "mpns": []},
            )
            b["item_count"] += 1
            b["total_value_usd"] = round(float(b["total_value_usd"]) + float(row["unit_cost_usd"]), 2)
            b["immediate_cash_usd"] = round(float(b["immediate_cash_usd"]) + float(row["immediate_cash_usd"]), 2)
            b["mpns"].append(str(row["mpn"]))

        # Build valid DigiKey FastAdd query + CSV BOM rows for Rail A
        fastadd_parts = [f"1+{urllib.parse.quote(i.distributor_sku, safe='-')}" for i in best_subset]
        fastadd_cart_query = "https://www.digikey.com/en/mylists/fastadd?part=" + ",".join(
            urllib.parse.quote(i.distributor_sku, safe="-") for i in best_subset
        )
        fastadd_cart_query_spec = ";".join(fastadd_parts)
        csv_rows = [
            {
                "quantity": 1,
                "distributor_part_number": i.distributor_sku,
                "manufacturer_part_number": i.mpn,
                "customer_reference": f"GRA-{i.work_package}-{i.deliverable_id}",
                "unit_price_usd": round(i.unit_cost_usd, 2),
                "description": i.description,
            }
            for i in sorted(best_subset, key=lambda x: x.unit_cost_usd)
        ]

        custom_kicad_summary = {
            "netlist_file": "docs/dreamland/organogenesis/dreamland_carrier_v1.net",
            "scad_file": "docs/dreamland/organogenesis/dreamland_pod_sled.scad",
            "rails": ["+5V_USB", "+3V3_REG", "+1V8_LDO_TPS7A2018", "GND"],
            "level_translator": "PCA9306DCUR (bidirectional I2C 1.8V <-> 3.3V)",
            "integrated_raw_ics": sorted(dedup_ics.keys()),
            "estimated_raw_silicon_bom_usd": raw_ic_bom_usd,
            "bus_closure_verified": True,
        }

        human_steps = [
            f"1. Review DREAMLAND_REQUISITION_DOSSIER.md and flip human_fiduciary_signoff_required approval switch (total immediate cash: ${total_immediate_cash:.2f} USD).",
            "2. Open digikey_fastadd_requisition.json, inspect CSV BOM rows / FastAdd loader URL, and place the Rail A WP3 order manually (zero autonomous purchasing).",
            f"3. Review VENDOR_SEEDING_DISPATCHES.md and send approved corporate sample/credit requests from research@dreamland.local for ${zero_cash_seeded:.2f} USD in zero-cash Rail B seeding.",
            f"4. Route Rail C Line G.1 schedules (${grant_routed:.2f} USD across WP1/WP3/WP4, every unit < $5,000) into active grant budgets.",
            "5. Inspect dreamland_carrier_v1.net and dreamland_pod_sled.scad in KiCad/OpenSCAD prior to any Rail D prototype fab release.",
            "6. After Rail A hardware arrives, plug in via USB-C and execute `log_rd_or_revenue_entry` using assimilation_report.ledger_entry_template.",
        ]

        statutory_audit = {
            "requisition_status": "STAGE_ONLY_AWAITING_HUMAN_FIDUCIARY_SIGNOFF",
            "human_fiduciary_signoff_required": True,
            "autonomous_purchase_execution_permitted": False,
            "outbound_vendor_transmission_permitted": False,
            "personal_pi_wage_draw_usd": 0.0,
            "entity_election_locked_false": False,
            "fiduciary_reserve_threshold_usd": FIDUCIARY_RESERVE_THRESHOLD_USD,
            "line_g1_unit_cap_usd": LINE_G1_UNIT_CAP_USD,
        }

        chosen_rails = {
            RAIL_A: {
                "label": "Rail A — Immediate Low-Cash Distributor FastAdd Cart",
                "cash_usd": total_immediate_cash,
                "item_count": len(best_subset),
                "bus_closure_valid": bool(rail_a_audit["valid"]),
                "bus_power_mw": rail_a_audit["bus_power_mw"],
                "mpns": [i.mpn for i in best_subset],
            },
            RAIL_B: {
                "label": "Rail B — Zero-Cash Vendor ISV EVK Seeding & Cloud Credits",
                "seeded_value_usd": zero_cash_seeded,
                "cash_usd": 0.0,
                "item_count": len(rail_b_items),
                "mpns": [i.mpn for i in rail_b_items],
            },
            RAIL_C: {
                "label": "Rail C — Orthogonal Grant Line G.1 Materials & Supplies (<$5,000/unit)",
                "grant_value_usd": grant_routed,
                "cash_usd": 0.0,
                "item_count": len(rail_c_items),
                "mpns": [i.mpn for i in rail_c_items],
            },
            RAIL_D: {
                "label": "Rail D — Custom Dual-Rail KiCad Carrier PCB + OpenSCAD Sled",
                "estimated_raw_silicon_bom_usd": raw_ic_bom_usd,
                "bus_closure_valid": bool(rail_d_audit["valid"]),
                "raw_ic_count": len(dedup_ics),
                "raw_ics": sorted(dedup_ics.keys()),
            },
        }

        self_selected_req: dict[str, Any] = {
            "chosen_organs": chosen_organs,
            "chosen_rails": chosen_rails,
            "total_immediate_cash_usd": total_immediate_cash,
            "zero_cash_seeded_value_usd": zero_cash_seeded,
            "grant_routed_value_usd": grant_routed,
            "fastadd_cart_query": fastadd_cart_query,
            "fastadd_pair_spec": fastadd_cart_query_spec,
            "fastadd_csv_rows": csv_rows,
            "human_assistance_steps": human_steps,
            "custom_kicad_netlist_summary": custom_kicad_summary,
            "wp_funding_routing": wp_routing,
            "vetoed_catalog_items": vetoed_items,
            "rail_a_topology_audit": rail_a_audit,
            "rail_d_topology_audit": rail_d_audit,
            "human_fiduciary_signoff_required": True,
            "statutory_audit": statutory_audit,
        }
        gate_check = self.statutory_gate.validate_requisition(self_selected_req)
        self_selected_req["statutory_gate_verification"] = gate_check

        assert_no_nan_or_inf(self_selected_req)
        scrub_payload(self_selected_req)
        return {
            "bus_closure_refutations": refutations,
            "self_selected_requisition": self_selected_req,
            "routed_deficits": list(routed_deficits),
        }


# ---------------------------------------------------------------------------
# USB-C CDC-ACM / I2C-Bridge Binary Framing, Calibration & Assimilation
# ---------------------------------------------------------------------------


def crc16_ccitt(data: bytes, init: int = 0xFFFF) -> int:
    crc = init & 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = (((crc << 1) ^ 0x1021) if (crc & 0x8000) else (crc << 1)) & 0xFFFF
    return crc


def _pack_usb_frame(modality: str, seq: int, payload: bytes) -> bytes:
    header = struct.pack(_USB_FRAME_HEADER_FMT, _USB_FRAME_MAGIC, _MODALITY_WIRE_CODES[modality], seq & 0xFFFF, len(payload))
    body = header + payload
    return body + struct.pack(">H", crc16_ccitt(body))


def _unpack_usb_frame(raw: bytes) -> tuple[str, int, bytes]:
    if len(raw) < _USB_FRAME_HEADER_SIZE + 2:
        raise ValueError(f"Truncated USB-C transducer frame: {len(raw)} bytes")
    magic, code, seq, length = struct.unpack(_USB_FRAME_HEADER_FMT, raw[:_USB_FRAME_HEADER_SIZE])
    if magic != _USB_FRAME_MAGIC:
        raise ValueError(f"Invalid USB-C frame magic: 0x{magic:04X}")
    if code not in _WIRE_CODE_TO_MODALITY:
        raise ValueError(f"Unknown transducer modality wire code: {code}")
    if len(raw) != _USB_FRAME_HEADER_SIZE + length + 2:
        raise ValueError("Frame length mismatch")
    (rx_crc,) = struct.unpack(">H", raw[-2:])
    calc_crc = crc16_ccitt(raw[:-2])
    if rx_crc != calc_crc:
        raise ValueError(f"CRC-16-CCITT mismatch: received 0x{rx_crc:04X}, computed 0x{calc_crc:04X}")
    return _WIRE_CODE_TO_MODALITY[code], int(seq), raw[_USB_FRAME_HEADER_SIZE:-2]


def encode_spad_dtof_frame(zones_mm: Sequence[int], *, seq: int = 1, ambient_kcps: int = 42, peak_photons: int = 1850) -> bytes:
    if len(zones_mm) != 64:
        raise ValueError(f"8x8 SPAD frame requires exactly 64 zones, got {len(zones_mm)}")
    return _pack_usb_frame("spad_dtof_8x8", seq, struct.pack(">64HHH", *[int(z) for z in zones_mm], int(ambient_kcps), int(peak_photons)))


def encode_tmr_mag_frame(bx_nt: int, by_nt: int, bz_nt: int, *, seq: int = 1, die_temp_c_x100: int = 2510) -> bytes:
    return _pack_usb_frame("tmr_magnetometer_3axis", seq, struct.pack(">iiih", int(bx_nt), int(by_nt), int(bz_nt), int(die_temp_c_x100)))


def encode_ultrasonic_iq_frame(iq_pairs: Sequence[tuple[int, int]], *, seq: int = 1, tof_ns: int = 2021200, temp_c_x100: int = 2480) -> bytes:
    if len(iq_pairs) != 16:
        raise ValueError(f"Ultrasonic I/Q frame requires 16 quadrature pairs, got {len(iq_pairs)}")
    flat = [int(v) for pair in iq_pairs for v in pair]
    return _pack_usb_frame("ultrasonic_iq_85khz", seq, struct.pack(">32hIh", *flat, int(tof_ns), int(temp_c_x100)))


def encode_capacitive_cdc_frame(delta_c_ff: float, *, seq: int = 1, span_mm: int = 640, ptat_temp_c_x100: int = 2505) -> bytes:
    code_24 = int(round(delta_c_ff * 100.0)) + (1 << 23)
    if not (0 <= code_24 <= 0xFFFFFF):
        raise ValueError(f"Capacitive reading out of 24-bit range: {delta_c_ff} fF")
    return _pack_usb_frame("capacitive_cdc_24bit", seq, code_24.to_bytes(3, "big") + struct.pack(">Hh", int(span_mm), int(ptat_temp_c_x100)))


def parse_usb_transducer_frame(raw: bytes) -> dict[str, Any]:
    modality, seq, payload = _unpack_usb_frame(raw)
    if modality == "spad_dtof_8x8":
        vals = struct.unpack(">64HHH", payload)
        zones = list(vals[:64])
        return {"modality": modality, "seq": seq, "zones_mm": zones, "mean_distance_mm": round(sum(zones) / 64.0, 3), "ambient_kcps": int(vals[64]), "peak_photons": int(vals[65])}
    if modality == "tmr_magnetometer_3axis":
        bx_nt, by_nt, bz_nt, temp_x100 = struct.unpack(">iiih", payload)
        bx_ut, by_ut, bz_ut = bx_nt / 1000.0, by_nt / 1000.0, bz_nt / 1000.0
        return {"modality": modality, "seq": seq, "bx_ut": round(bx_ut, 4), "by_ut": round(by_ut, 4), "bz_ut": round(bz_ut, 4), "norm_ut": round(math.sqrt(bx_ut**2 + by_ut**2 + bz_ut**2), 4), "die_temp_c": round(temp_x100 / 100.0, 2)}
    if modality == "ultrasonic_iq_85khz":
        unpacked = struct.unpack(">32hIh", payload)
        pairs = [(int(unpacked[i]), int(unpacked[i + 1])) for i in range(0, 32, 2)]
        tof_ns, temp_c = int(unpacked[32]), unpacked[33] / 100.0
        one_way_mm = 0.5 * (tof_ns * 1e-9) * (331.3 + 0.606 * temp_c) * 1000.0
        return {"modality": modality, "seq": seq, "iq_pairs": pairs, "tof_ns": tof_ns, "temp_c": round(temp_c, 2), "peak_envelope": round(max(math.hypot(iv, qv) for iv, qv in pairs), 3), "estimated_range_mm": round(one_way_mm, 3)}
    code_24 = int.from_bytes(payload[:3], "big")
    span_mm, temp_x100 = struct.unpack(">Hh", payload[3:])
    return {"modality": modality, "seq": seq, "code_24bit": int(code_24), "delta_c_ff": round((code_24 - (1 << 23)) / 100.0, 3), "span_mm": int(span_mm), "ptat_temp_c": round(temp_x100 / 100.0, 2)}


class TransducerAssimilationHarness:
    """Hermetic HIL calibration assay unlocking RES-104_UNOBSERVED_THERMAL_DRIFT on USB-C attachment."""

    def run_calibration_assays(self) -> dict[str, Any]:
        spad_pkt = parse_usb_transducer_frame(encode_spad_dtof_frame([500 + ((i % 3) - 1) for i in range(64)], seq=1))
        spad_err = abs(float(spad_pkt["mean_distance_mm"]) - 500.0)
        tmr_pkt = parse_usb_transducer_frame(encode_tmr_mag_frame(30000, 40000, 0, seq=2))
        tmr_err = abs(float(tmr_pkt["norm_ut"]) - 50.0)
        c_air = 331.3 + 0.606 * 24.8
        tof_ns = int(round((2.0 * 0.350 / c_air) * 1e9))
        iq = [(int(round(600.0 * math.cos(0.35 * k))), int(round(600.0 * math.sin(0.35 * k)))) for k in range(16)]
        us_pkt = parse_usb_transducer_frame(encode_ultrasonic_iq_frame(iq, seq=3, tof_ns=tof_ns))
        us_err = abs(float(us_pkt["estimated_range_mm"]) - 350.0)
        cdc_z = parse_usb_transducer_frame(encode_capacitive_cdc_frame(0.0, seq=4, span_mm=0))
        cdc_r = parse_usb_transducer_frame(encode_capacitive_cdc_frame(120.0, seq=5, span_mm=960))
        cdc_err = max(abs(float(cdc_z["delta_c_ff"])), abs(float(cdc_r["delta_c_ff"]) - 120.0))
        modalities = {
            "spad_dtof_8x8": {"passed": spad_err <= 2.0, "reference_mm": 500.0, "measured_mm": spad_pkt["mean_distance_mm"], "error": round(spad_err, 4)},
            "tmr_magnetometer_3axis": {"passed": tmr_err <= 0.50, "reference_ut": 50.0, "measured_ut": tmr_pkt["norm_ut"], "error": round(tmr_err, 4)},
            "ultrasonic_iq_85khz": {"passed": us_err <= 1.50, "reference_mm": 350.0, "measured_mm": us_pkt["estimated_range_mm"], "error": round(us_err, 4)},
            "capacitive_cdc_24bit": {"passed": cdc_err <= 0.10, "reference_ff": [0.0, 120.0], "measured_ff": [cdc_z["delta_c_ff"], cdc_r["delta_c_ff"]], "error": round(cdc_err, 4)},
        }
        return {"calibration_passed": all(m["passed"] for m in modalities.values()), "modalities": modalities}

    def run_full_assimilation_assay(
        self,
        interoceptor: SiliconInteroceptor | None = None,
        *,
        total_immediate_cash_usd: float = 226.15,
        seed: int = 42,
    ) -> dict[str, Any]:
        sensor = interoceptor if interoceptor is not None else SiliconInteroceptor()
        calib = self.run_calibration_assays()
        if not calib["calibration_passed"]:
            raise RuntimeError(f"Transducer calibration failed: {calib}")

        # 1. Pre-attachment quarantine of RES-104_UNOBSERVED_THERMAL_DRIFT
        pre_task = ResidualTask(
            residual_id="RES-104_UNOBSERVED_THERMAL_DRIFT",
            var_names=["span_mm"],
            precondition_expr="span_mm > 0",
            fn_name="thermal_drift_unobserved",
            reference_source="""
            def thermal_drift_unobserved(span_mm: int, ext_drift: int = 0) -> int:
                limit_mm = 1440 if ext_drift > 0 else 320
                if span_mm >= limit_mm:
                    return 1
                return 0
            """,
            wake_anchors=[{"span_mm": 640}, {"span_mm": 960}],
            tension=2.8,
            is_empirical_expectation=True,
        )
        pre_outcome = PFOSandboxEngine().run_task(pre_task, BiTemporalChronosLedger())
        if pre_outcome.status != "QUARANTINED_EMPIRICAL":
            raise RuntimeError(f"Expected pre-attachment quarantine, got {pre_outcome.status}")

        gate_report = DirectFieldTransducerGate().evaluate_regimes(sensor, seed=seed)

        # 2. Stream parsed USB-C AD7746 frames rendering hidden thermal-dielectric drift observable
        stream = [
            encode_capacitive_cdc_frame(40.0, seq=10, span_mm=320),
            encode_capacitive_cdc_frame(80.0, seq=11, span_mm=640),
            encode_capacitive_cdc_frame(85.0, seq=12, span_mm=640),
            encode_capacitive_cdc_frame(120.0, seq=13, span_mm=960),
            encode_capacitive_cdc_frame(130.0, seq=14, span_mm=960),
        ]
        anchors = [
            {"dt_c": int(round(float(p["delta_c_ff"]))), "span_mm": int(p["span_mm"])}
            for p in (parse_usb_transducer_frame(raw) for raw in stream)
        ]

        post_task = ResidualTask(
            residual_id="RES-104_UNOBSERVED_THERMAL_DRIFT",
            var_names=["dt_c", "span_mm"],
            precondition_expr="(dt_c >= 0) and (span_mm > 0)",
            fn_name="thermal_drift_observed",
            reference_source="""
            def thermal_drift_observed(dt_c: int, span_mm: int, ext_drift: int = 0) -> int:
                if dt_c < 0:
                    return 0
                if span_mm <= 0:
                    return 0
                cap_val = 180
                slope_k = 8
                if dt_c > cap_val:
                    return 0
                scaled = dt_c * slope_k
                if scaled <= span_mm:
                    return 1
                return 0
            """,
            wake_anchors=anchors,
            tension=2.8,
            is_empirical_expectation=False,
        )
        post_outcome = PFOSandboxEngine().run_task(post_task, BiTemporalChronosLedger())
        if post_outcome.status != "CONSOLIDATED" or not post_outcome.synthesized_expr:
            raise RuntimeError(f"Expected CONSOLIDATED unlocked law, got {post_outcome.status}")

        ledger_tpl: dict[str, Any] = {
            "entry_id": "LED-2026-WP3-DRM24-RAILA01",
            "entry_type": "RD_EXPENSE",
            "work_package": "WP3",
            "amount_usd": round(float(total_immediate_cash_usd), 2),
            "effective_date": "2026-12-25",
            "vendor_or_source": "Authorized Electronics Distributor (Staged)",
            "invoice_or_award_ref": "REQ-DREAMLAND-V24-RAILA-HOLD",
            "deliverable_id": "DEL-WP3-ORG-RAILA",
            "description": (
                "Staged Rail A USB-C host bridge and electrically closed 3.3V Qwiic / RF / 1-PPS "
                "somatosensory pod materials and supplies; awaiting human fiduciary sign-off."
            ),
        }
        StatutoryProcurementGate.check_item_wp_isolation(
            {
                "mpn": "RAILA-POD-BUNDLE",
                "description": ledger_tpl["description"],
                "work_package": ledger_tpl["work_package"],
                "vendor_channel": ledger_tpl["vendor_or_source"],
                "deliverable_id": ledger_tpl["deliverable_id"],
            }
        )

        report: dict[str, Any] = {
            "quarantined_residual_unlocked": post_outcome.residual_id,
            "pre_attachment_status": pre_outcome.status,
            "post_attachment_status": post_outcome.status,
            "synthesized_physical_law": post_outcome.synthesized_expr,
            "canonical_ast_sha256": post_outcome.canonical_ast_sha256,
            "verified_mdl_gain_bits": post_outcome.verified_mdl_gain_bits,
            "mutation_kill_ratio": post_outcome.mutation_kill_ratio,
            "counterexamples_found": post_outcome.counterexamples_found,
            "round_logs": list(post_outcome.round_logs),
            "calibration_passed": bool(calib["calibration_passed"]),
            "calibration_modalities": calib["modalities"],
            "field_gate_lock": {
                "coupled_vacuum_false_alarm_rate": gate_report["coupled_vacuum_false_alarm_rate"],
                "coupled_fever_false_alarm_rate": gate_report["coupled_fever_false_alarm_rate"],
                "coupled_h1_presence_recall": gate_report["coupled_h1_presence_recall"],
                "post_latch_chatter_flips": gate_report["post_latch_chatter_flips"],
            },
            "parsed_stream_anchor_count": len(anchors),
            "ledger_entry_template": ledger_tpl,
        }
        assert_no_nan_or_inf(report)
        scrub_payload(report)
        return report


# ---------------------------------------------------------------------------
# Five Executable Human-Actionable Organogenesis Artifact Generators
# ---------------------------------------------------------------------------


def _build_kicad_netlist(req: Mapping[str, Any]) -> str:
    raw_ics = req["custom_kicad_netlist_summary"]["integrated_raw_ics"]
    lines = [
        '(export (version "E")',
        '  (design',
        '    (source "dreamland_carrier_v1.kicad_sch")',
        '    (date "2026-12-25")',
        '    (tool "Project Dreamland v2.4 Rail-D Synthesizer"))',
        '  (components',
        '    (comp (ref "J1") (value "USB_C_Receptacle_16P") (footprint "Connector_USB:USB_C_Receptacle_GCT_USB4105"))',
        '    (comp (ref "U1") (value "RP2350A") (footprint "Package_DFN_QFN:QFN-60-1EP_7x7mm"))',
        '    (comp (ref "U2") (value "AP2112K-3.3") (footprint "Package_TO_SOT_SMD:SOT-23-5"))',
        '    (comp (ref "U3") (value "TPS7A2018") (footprint "Package_TO_SOT_SMD:SOT-23-5"))',
        '    (comp (ref "U4") (value "PCA9306DCUR") (footprint "Package_SO:VSSOP-8_2.4x2.1mm"))',
        '    (comp (ref "J2") (value "QWIIC_I2C_4PIN") (footprint "Connector_JST:JST_SH_SM04B-SRSS-TB"))',
        '    (comp (ref "J3") (value "SHUTTLE_3_0_28PIN") (footprint "Connector_PinSocket_1.27mm:PinSocket_2x14_P1.27mm"))',
        '    (comp (ref "J4") (value "CH201_1V8_ZIF16") (footprint "Connector_FFC-FPC:Hirose_FH12-16S-0.5SH"))',
        '    (comp (ref "J5") (value "PPS_TIMING_HDR") (footprint "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm"))',
    ]
    for idx, mpn in enumerate(raw_ics, start=5):
        if mpn == "RP2350A":
            continue
        lines.append(f'    (comp (ref "U{idx}") (value "{mpn}") (footprint "Dreamland_SMD:{mpn.replace("/", "_")}"))')
    lines.extend(
        [
            '  )',
            '  (nets',
            '    (net (code "1") (name "GND") (node (ref "J1") (pin "A1")) (node (ref "U1") (pin "61")) (node (ref "U2") (pin "2")) (node (ref "U3") (pin "2")) (node (ref "U4") (pin "1")) (node (ref "J2") (pin "1")) (node (ref "J3") (pin "2")) (node (ref "J4") (pin "1")) (node (ref "J5") (pin "2")))',
            '    (net (code "2") (name "+5V_USB") (node (ref "J1") (pin "A4")) (node (ref "U2") (pin "1")) (node (ref "U3") (pin "1")))',
            '    (net (code "3") (name "+3V3_REG") (node (ref "U2") (pin "5")) (node (ref "U1") (pin "1")) (node (ref "U4") (pin "7")) (node (ref "J2") (pin "2")))',
            '    (net (code "4") (name "+1V8_LDO") (node (ref "U3") (pin "5")) (node (ref "U4") (pin "2")) (node (ref "J3") (pin "1")) (node (ref "J4") (pin "2")))',
            '    (net (code "5") (name "I2C_3V3_SDA") (node (ref "U1") (pin "16")) (node (ref "U4") (pin "6")) (node (ref "J2") (pin "3")))',
            '    (net (code "6") (name "I2C_3V3_SCL") (node (ref "U1") (pin "17")) (node (ref "U4") (pin "5")) (node (ref "J2") (pin "4")))',
            '    (net (code "7") (name "I2C_1V8_SDA") (node (ref "U4") (pin "3")) (node (ref "J3") (pin "3")) (node (ref "J4") (pin "3")))',
            '    (net (code "8") (name "I2C_1V8_SCL") (node (ref "U4") (pin "4")) (node (ref "J3") (pin "4")) (node (ref "J4") (pin "4")))',
            '    (net (code "9") (name "PPS_TIMING_IN") (node (ref "U1") (pin "22")) (node (ref "J5") (pin "1")))',
            '  ))',
        ]
    )
    out = "\n".join(lines) + "\n"
    scrub_text(out, "dreamland_carrier_v1.net")
    return out


def _build_openscad_sled() -> str:
    scad = """// Project Dreamland v2.4 — Parametric Quad-Modal Somatosensory Pod Sled
sled_length_mm = 96.0;
sled_width_mm = 62.0;
base_thickness_mm = 4.0;
wall_height_mm = 11.0;
standoff_h_mm = 5.0;
m25_bore_d = 2.7;
usbc_slot_w = 10.5;
usbc_slot_h = 4.5;

module m25_standoff(x, y) {
    translate([x, y, base_thickness_mm])
    difference() {
        cylinder(h = standoff_h_mm, d = 6.2, $fn = 32);
        translate([0, 0, -0.5]) cylinder(h = standoff_h_mm + 1.0, d = m25_bore_d, $fn = 24);
    }
}

module dreamland_pod_sled() {
    union() {
        difference() {
            cube([sled_length_mm, sled_width_mm, base_thickness_mm + wall_height_mm]);
            translate([3.0, 3.0, base_thickness_mm])
                cube([sled_length_mm - 6.0, sled_width_mm - 6.0, wall_height_mm + 1.0]);
            // USB-C host receptacle cutout
            translate([-0.5, (sled_width_mm - usbc_slot_w) / 2, base_thickness_mm + 1.5])
                cube([5.0, usbc_slot_w, usbc_slot_h]);
            // Optical SPAD / thermal aperture
            translate([66.0, 22.0, -0.5]) cylinder(h = base_thickness_mm + 1.0, d = 14.0, $fn = 36);
            // Acoustic / barometric vent aperture
            translate([42.0, 42.0, -0.5]) cylinder(h = base_thickness_mm + 1.0, d = 11.0, $fn = 36);
            // Capacitive electrode guard window
            translate([16.0, 12.0, -0.5]) cube([20.0, 18.0, base_thickness_mm + 1.0]);
        }
        m25_standoff(8.0, 8.0);
        m25_standoff(sled_length_mm - 8.0, 8.0);
        m25_standoff(8.0, sled_width_mm - 8.0);
        m25_standoff(sled_length_mm - 8.0, sled_width_mm - 8.0);
    }
}

dreamland_pod_sled();
"""
    scrub_text(scad, "dreamland_pod_sled.scad")
    return scad


def emit_organogenesis_artifacts(
    output_dir: str | Path,
    solver_result: Mapping[str, Any],
    assimilation_report: Mapping[str, Any],
    *,
    cycle_id: str = "CYCLE-V2.4-ORGANOGENESIS",
    conj_auto_08: Mapping[str, Any] | None = None,
) -> dict[str, str]:
    """Write all 5 human-actionable organogenesis artifacts and verify Track A scrubber hygiene."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    req = solver_result["self_selected_requisition"]
    refs = solver_result["bus_closure_refutations"]

    # 1. digikey_fastadd_requisition.json
    buf = io.StringIO()
    writer = csv.DictWriter(
        buf,
        fieldnames=["quantity", "distributor_part_number", "manufacturer_part_number", "customer_reference", "unit_price_usd", "description"],
    )
    writer.writeheader()
    writer.writerows(req["fastadd_csv_rows"])
    fastadd_doc = {
        "schema": "goldrater.dreamland.digikey_fastadd.v24",
        "cycle_id": cycle_id,
        "entity": "Project Dreamland Research Lab",
        "work_package": "WP3",
        "human_fiduciary_signoff_required": True,
        "autonomous_purchase_execution_permitted": False,
        "total_immediate_cash_usd": req["total_immediate_cash_usd"],
        "fastadd_cart_loader_url": req["fastadd_cart_query"],
        "fastadd_pair_spec": req["fastadd_pair_spec"],
        "csv_bom_rows": req["fastadd_csv_rows"],
        "csv_bom_text": buf.getvalue(),
    }
    assert_no_nan_or_inf(fastadd_doc)
    scrub_payload(fastadd_doc)
    (out / "digikey_fastadd_requisition.json").write_text(
        json.dumps(fastadd_doc, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )

    # 2. VENDOR_SEEDING_DISPATCHES.md
    rail_b_organs = [o for o in req["chosen_organs"] if o["acquisition_rail"] == RAIL_B]
    disp_lines = [
        "# Dreamland v2.4 — Zero-Cash Vendor ISV Seeding Dispatches",
        "",
        "- **Reply-To / Entity Contact:** `research@dreamland.local` (Project Dreamland Research Lab)",
        "- **Status:** `DRAFT_STAGE_ONLY — HUMAN APPROVAL REQUIRED PRIOR TO OUTBOUND TRANSMISSION`",
        f"- **Total Zero-Cash Seeded Value Requested:** `${req['zero_cash_seeded_value_usd']:.2f}` USD",
        "",
    ]
    for idx, org in enumerate(rail_b_organs, start=1):
        disp_lines.extend(
            [
                f"## Dispatch {idx}: {org['manufacturer']} — `{org['mpn']}` (`{org['work_package']}`)",
                "",
                f"- **Requested Item:** `{org['mpn']}` (`{org['description']}`)",
                f"- **List Value Offset:** `${org['unit_cost_usd']:.2f}` USD (`$0.00` cash request under evaluation/ISV program)",
                f"- **Subject:** `ISV Hardware / Compute Evaluation Request: {org['mpn']} — Project Dreamland Research Lab`",
                f"- **Body Draft:** Project Dreamland Research Lab requests one `{org['mpn']}` evaluation allocation to validate "
                f"closed-loop calibration and continuous anomaly verification under orthogonal work package `{org['work_package']}`. "
                "Please direct approval notices to `research@dreamland.local`.",
                "",
            ]
        )
    disp_text = "\n".join(disp_lines).strip() + "\n"
    scrub_text(disp_text, "VENDOR_SEEDING_DISPATCHES.md")
    (out / "VENDOR_SEEDING_DISPATCHES.md").write_text(disp_text, encoding="utf-8")

    # 3. dreamland_carrier_v1.net & 4. dreamland_pod_sled.scad
    netlist_text = _build_kicad_netlist(req)
    (out / "dreamland_carrier_v1.net").write_text(netlist_text, encoding="utf-8")
    scad_text = _build_openscad_sled()
    (out / "dreamland_pod_sled.scad").write_text(scad_text, encoding="utf-8")

    # 5. DREAMLAND_REQUISITION_DOSSIER.md
    dlines = [
        "# Dreamland v2.4 — Self-Directed Organogenesis Requisition Dossier",
        "",
        f"- **Cycle ID:** `{cycle_id}`",
        "- **Entity:** Project Dreamland Research Lab (Track A Operations)",
        f"- **Human Fiduciary Switch Required:** `{req['human_fiduciary_signoff_required']}`",
        f"- **Autonomous Purchase / Outbound Transmission:** `False / False`",
        f"- **Immediate Cash (Rail A FastAdd, WP3):** `${req['total_immediate_cash_usd']:.2f}` USD",
        f"- **Zero-Cash Seeded Value (Rail B ISV/Credits):** `${req['zero_cash_seeded_value_usd']:.2f}` USD",
        f"- **Grant-Routed Schedule Value (Rail C Line G.1):** `${req['grant_routed_value_usd']:.2f}` USD",
        f"- **Custom Carrier Raw Silicon Est. (Rail D KiCad):** `${req['custom_kicad_netlist_summary']['estimated_raw_silicon_bom_usd']:.2f}` USD",
        "",
        "## 1. Bus-Closure & Legacy EVM Refutations",
        "",
    ]
    for r in refs:
        codes = ", ".join(f"`{c}`" for c in r["violation_codes"])
        dlines.append(f"- **`{r['topology_id']}`** ({codes}): {r['summary']}")
    dlines.extend(
        [
            "",
            "## 2. Self-Selected 4-Rail Portfolio (Zero Hardcoded Winner Flags)",
            "",
            "| Rail | WP | MPN | Modality | List USD | Cash USD | Value Score |",
            "| :--- | :--- | :--- | :--- | ---: | ---: | ---: |",
        ]
    )
    for o in req["chosen_organs"]:
        dlines.append(
            f"| `{o['acquisition_rail']}` | `{o['work_package']}` | `{o['mpn']}` | `{o['modality']}` | "
            f"`${o['unit_cost_usd']:.2f}` | `${o['immediate_cash_usd']:.2f}` | `{o['computed_value_score']:.2f}` |"
        )
    dlines.extend(["", "## 3. Human-Assistance Checklist (Fiduciary Execution Gate)", ""])
    for step in req["human_assistance_steps"]:
        dlines.append(f"- {step}")
    if conj_auto_08:
        dlines.extend(
            [
                "",
                "## 4. Verified Bivariate Eulerian Recurrence (`CONJ-AUTO-08`)",
                "",
                f"- **Formula:** `{conj_auto_08['formula']}`",
                f"- **7D Predicted Row:** `{conj_auto_08['predicted_7d_weights']}` (`sum={conj_auto_08['predicted_7d_sum']}=6!`, algebraic verified=`{conj_auto_08['predicted_7d_algebraic_verified']}`, mutants=`{conj_auto_08['mutants_killed']}/{conj_auto_08['mutants_total']}`)",
            ]
        )
    dlines.extend(
        [
            "",
            "## 5. Closed-Loop USB-C Assimilation Proof & `@GRA` Ledger Template",
            "",
            f"- **Unlocked Residual:** `{assimilation_report['quarantined_residual_unlocked']}` (`{assimilation_report['pre_attachment_status']}` -> `{assimilation_report['post_attachment_status']}`)",
            f"- **Synthesized Law:** `{assimilation_report['synthesized_physical_law']}` (`counterexamples={assimilation_report['counterexamples_found']}`, `mutant_kill={assimilation_report['mutation_kill_ratio']:.4f}`)",
            f"- **4-Modality Calibration Passed:** `{assimilation_report['calibration_passed']}`",
            "",
            "```json",
            json.dumps(assimilation_report["ledger_entry_template"], indent=2, sort_keys=True),
            "```",
        ]
    )
    dossier_text = "\n".join(dlines).strip() + "\n"
    scrub_text(dossier_text, "DREAMLAND_REQUISITION_DOSSIER.md")
    (out / "DREAMLAND_REQUISITION_DOSSIER.md").write_text(dossier_text, encoding="utf-8")

    return {
        "dossier": str(out / "DREAMLAND_REQUISITION_DOSSIER.md"),
        "digikey_fastadd": str(out / "digikey_fastadd_requisition.json"),
        "vendor_dispatches": str(out / "VENDOR_SEEDING_DISPATCHES.md"),
        "kicad_netlist": str(out / "dreamland_carrier_v1.net"),
        "openscad_sled": str(out / "dreamland_pod_sled.scad"),
    }
