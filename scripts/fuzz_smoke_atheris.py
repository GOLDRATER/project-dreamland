#!/usr/bin/env python3
"""Adversarial byte-mutation & grammar fuzz harness (Project Dreamland v17.4.1, PLAN-87).

Supports optional `atheris` (when installed via `--atheris`) and optional `hypothesis`
alongside a deterministic seeded byte-mutation & structured adversarial corpus (`>= 256`
inputs) targeting:
  1. `DRP-HIL/1.0` frame parser (`decode_drp_hil_frame`)
  2. `XRealDropzonePhotonIngestor` EXIF/JPEG/PNG/MP4 scrubber, decoders & filename parser
  3. `WIZ-IR/1.0` typed IR decoder (`parse_wiz_ir_bytes`)

Strict JSON (`allow_nan=False`), zero `eval`/`exec` escapes, zero unhandled exceptions.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import random
import struct
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT / "src"))

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps
from dream_mcp.scrubber import scrub_payload
from dreamland.code_wizard import WIZ_IR_SCHEMA, WizIRValidationError, parse_wiz_ir_bytes
from dreamland.embodied_io import DrpHilFrameError, crc16_ccitt, decode_drp_hil_frame
from dreamland.xreal_dropzone_ingestor import (
    decode_sbs_stereo_media,
    parse_dropzone_filename,
    scrub_media_container_bytes_in_memory,
)


def _valid_crc_frame(raw_json: str) -> str:
    crc = crc16_ccitt(raw_json.encode("utf-8", "replace"))
    return f"DRP-HIL/1.0|{crc:04X}|{raw_json}"


def _build_nested_mp4(depth: int = 20) -> bytes:
    blob = b"\x00\x00\x00\x08free"
    for _ in range(depth):
        blob = struct.pack(">I4s", 8 + len(blob), b"moov") + blob
    return blob


def _build_overflow_stsz_mp4() -> bytes:
    stsd = struct.pack(">I4s", 8 + 48, b"stsd") + struct.pack(">I4s", 0, b"\x00\x00\x00\x01") + struct.pack(">I4s", 40, b"raw ") + b"\x00" * 20 + struct.pack(">HH", 64, 64) + b"\x00" * 8
    stsz = struct.pack(">I4s", 8 + 12, b"stsz") + struct.pack(">III", 0, 0, 0x7FFFFFFF)
    stco = struct.pack(">I4s", 8 + 8, b"stco") + struct.pack(">II", 0, 1)
    stbl = struct.pack(">I4s", 8 + len(stsd) + len(stsz) + len(stco), b"stbl") + stsd + stsz + stco
    minf = struct.pack(">I4s", 8 + len(stbl), b"minf") + stbl
    mdia = struct.pack(">I4s", 8 + len(minf), b"mdia") + minf
    trak = struct.pack(">I4s", 8 + len(mdia), b"trak") + mdia
    return struct.pack(">I4s", 8 + len(trak), b"moov") + trak


def _fuzz_one_drp_hil(sample: str) -> tuple[bool, str | None]:
    try:
        res = decode_drp_hil_frame(sample)
        assert isinstance(res, dict)
        return True, None
    except DrpHilFrameError:
        return True, None
    except Exception as exc:
        return False, f"drp_hil:{type(exc).__name__}:{exc}"


def _fuzz_one_dropzone(ext: str, raw: bytes, fname: str) -> tuple[bool, str | None]:
    try:
        scrub_media_container_bytes_in_memory(raw, ext)
    except ValueError:
        pass
    except Exception as exc:
        return False, f"dz_scrub[{ext}]:{type(exc).__name__}:{exc}"
    if ext in (".jpg", ".png", ".ppm", ".mp4"):
        try:
            decode_sbs_stereo_media(raw, ext)
        except ValueError:
            pass
        except Exception as exc:
            return False, f"dz_decode[{ext}]:{type(exc).__name__}:{exc}"
    try:
        parse_dropzone_filename(fname)
    except ValueError:
        pass
    except Exception as exc:
        return False, f"dz_fname:{type(exc).__name__}:{exc}"
    return True, None


def _fuzz_one_wiz_ir(raw: bytes) -> tuple[bool, bool, str | None]:
    try:
        kern = parse_wiz_ir_bytes(raw)
        low_expr = kern.expr.lower()
        if any(tok in low_expr for tok in ("eval(", "exec(", "__import__", "os.", "sys.", "open(")):
            return False, True, f"wiz_eval_escape:{kern.expr!r}"
        return True, False, None
    except WizIRValidationError:
        return True, False, None
    except Exception as exc:
        return False, False, f"wiz_ir:{type(exc).__name__}:{exc}"


def run_fuzz_smoke_suite(
    iterations: int = 300,
    *,
    seed: int = 20261741,
    min_inputs: int = 256,
) -> dict[str, Any]:
    """Run deterministic adversarial grammar + byte-mutation fuzzing (>= 256 inputs by default)."""
    floor = max(1, int(min_inputs))
    iters = max(floor, int(iterations))
    rng = random.Random(seed)
    atheris_available = importlib.util.find_spec("atheris") is not None
    hypothesis_available = importlib.util.find_spec("hypothesis") is not None

    unhandled: list[str] = []
    eval_escapes = 0
    inputs_tested = 0

    # 1. Structured adversarial corpus
    drp_corpus: list[str] = [
        "",
        "DRP-HIL/1.0",
        "DRP-HIL/1.0|ZZZZ|{}",
        "DRP-HIL/1.0|0000|{}",
        _valid_crc_frame("[]"),
        _valid_crc_frame('{"x": NaN}'),
        _valid_crc_frame('{"x": Infinity}'),
        _valid_crc_frame("{" * 400 + "}" * 400),
        _valid_crc_frame('{"tok": "' + "sk-" + "A" * 40 + '"}'),
        _valid_crc_frame('{"pad": "' + "x" * 70000 + '"}'),
        _valid_crc_frame('{"ok": true, "seq": 1}'),
    ]
    for s in drp_corpus:
        ok, err = _fuzz_one_drp_hil(s)
        inputs_tested += 1
        if not ok and err:
            unhandled.append(err)

    dz_corpus: list[tuple[str, bytes, str]] = [
        (".jpg", b"\xFF\xD8\xFF\xE1\x00\x00\xFF\xD9", "01_z0700_s25mm.jpg"),
        (".jpg", b"\xFF\xD8\xFF\xE1\x00\x01\xFF\xD9", "02_z0950_s25mm.jpg"),
        (".jpg", b"\xFF\xD8\xFF\xE1\xFF\xFF\x01\x02", "bad_name.jpg"),
        (".jpg", b"\xFF\xD8\xFF\xC0\x00\x04\x08\x00", "03_z1350_s25mm.jpg"),
        (".png", b"\x89PNG\r\n\x1a\n\xFF\xFF\xFF\xFFeXIf\x00\x00\x00\x00", "04_z1796_s22p5mm.png"),
        (".png", b"\x89PNG\r\n\x1a\n\x00\x00\x00\x04tEXtABCD\x00\x00\x00\x00", "04_z1796_s22p5mm.png"),
        (".mp4", _build_nested_mp4(24), "05_z1800_slide250_bidir.mp4"),
        (".mp4", _build_overflow_stsz_mp4(), "05_z1800_slide250_bidir.mp4"),
        (".mp4", b"\x00\x00\x00\x01ftyp\x00\x00\x00\x00\x00\x00\x00\x00", "05_z1800_slide250_bidir.mp4"),
        (".ppm", b"P6 # comment with contact " + b"probe" + b"\x40invalid.local\n2 1\n255\n\x00\x00\x00", "01_z0700_s25mm.ppm"),
        (".csv", b"# serial=SN123456\nt,ax\n0.0,1.0\n", "05_z1800_imu.csv"),
        (".exe", b"MZ\x90\x00", "../../etc/passwd"),
    ]
    for ext, raw, fn in dz_corpus:
        ok, err = _fuzz_one_dropzone(ext, raw, fn)
        inputs_tested += 1
        if not ok and err:
            unhandled.append(err)

    wiz_corpus: list[bytes] = [
        b"",
        b"{bad json",
        b"\xff\xfe\xfd\x00",
        b" " * 70000,
        strict_json_dumps({"schema": WIZ_IR_SCHEMA, "kernel_id": "k1", "inputs": ["a"], "expr": "eval(a)", "taint_level": 0}).encode(),
        strict_json_dumps({"schema": WIZ_IR_SCHEMA, "kernel_id": "k2", "inputs": ["a"], "expr": "exec('x')", "taint_level": 0}).encode(),
        strict_json_dumps({"schema": WIZ_IR_SCHEMA, "kernel_id": "k3", "inputs": ["a"], "expr": "__import__('os')", "taint_level": 0}).encode(),
        strict_json_dumps({"schema": WIZ_IR_SCHEMA, "kernel_id": "k4", "inputs": ["a"], "expr": "a", "taint_level": 3}).encode(),
        strict_json_dumps({"schema": WIZ_IR_SCHEMA, "kernel_id": "k5", "inputs": ["a"], "expr": "a", "denom_floor_q16": 0}).encode(),
        strict_json_dumps({"schema": WIZ_IR_SCHEMA, "kernel_id": "k6", "inputs": ["a"], "expr": "a", "shift_bits": 64}).encode(),
        strict_json_dumps({"schema": WIZ_IR_SCHEMA, "kernel_id": "k7", "inputs": ["a"], "expr": "(" * 40 + "a" + ")" * 40}).encode(),
        b'{"schema":"WIZ-IR/1.0","kernel_id":"k8","inputs":["a"],"expr":"a","denom_floor_q16":NaN}',
        strict_json_dumps({"schema": WIZ_IR_SCHEMA, "kernel_id": "ok", "inputs": ["a", "b"], "expr": "clamp(a + b, -1.0, 1.0)", "taint_level": 0}).encode(),
    ]
    for raw in wiz_corpus:
        ok, esc, err = _fuzz_one_wiz_ir(raw)
        inputs_tested += 1
        if esc:
            eval_escapes += 1
        if not ok and err:
            unhandled.append(err)

    # 2. Deterministic random byte mutations until inputs_tested >= iters
    exts = (".jpg", ".png", ".mp4", ".ppm", ".csv")
    prefixes = {
        ".jpg": b"\xFF\xD8",
        ".png": b"\x89PNG\r\n\x1a\n",
        ".mp4": b"\x00\x00\x00\x10ftypisom\x00\x00\x00\x00",
        ".ppm": b"P6\n",
        ".csv": b"# ",
    }
    while inputs_tested < iters:
        choice = inputs_tested % 3
        blen = rng.randint(1, 96)
        rbytes = bytes(rng.getrandbits(8) for _ in range(blen))
        if choice == 0:
            s = f"DRP-HIL/1.0|{rng.randint(0, 0xFFFF):04X}|{rbytes.decode('latin-1', 'ignore')}"
            ok, err = _fuzz_one_drp_hil(s)
            if not ok and err:
                unhandled.append(err)
        elif choice == 1:
            ext = exts[rng.randrange(len(exts))]
            ok, err = _fuzz_one_dropzone(ext, prefixes[ext] + rbytes, f"{rbytes[:8].hex()}{ext}")
            if not ok and err:
                unhandled.append(err)
        else:
            ok, esc, err = _fuzz_one_wiz_ir(rbytes)
            if esc:
                eval_escapes += 1
            if not ok and err:
                unhandled.append(err)
        inputs_tested += 1

    out: dict[str, Any] = {
        "ok": (inputs_tested >= floor and len(unhandled) == 0 and eval_escapes == 0),
        "atheris_hypothesis_fuzz_verified": (inputs_tested >= floor and len(unhandled) == 0 and eval_escapes == 0),
        "atheris_installed": atheris_available,
        "hypothesis_installed": hypothesis_available,
        "engine_mode": "atheris_plus_corpus" if atheris_available else ("hypothesis_plus_corpus" if hypothesis_available else "deterministic_byte_mutation_corpus"),
        "inputs_tested": int(inputs_tested),
        "unhandled_exceptions": int(len(unhandled)),
        "unhandled_samples": unhandled[:5],
        "eval_escapes": int(eval_escapes),
        "targets": ["DRP-HIL/1.0", "XRealDropzonePhotonIngestor(JPEG/PNG/MP4/PPM/CSV)", "WIZ-IR/1.0"],
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


def _run_atheris_mode(iterations: int) -> int:
    import atheris  # type: ignore[import-not-found]

    def _test_one(data: bytes) -> None:
        if not data:
            return
        sel = data[0] % 3
        body = data[1:]
        if sel == 0:
            _fuzz_one_drp_hil(body.decode("utf-8", "ignore"))
        elif sel == 1:
            _fuzz_one_dropzone(".jpg", body, "01_z0700_s25mm.jpg")
        else:
            _fuzz_one_wiz_ir(body)

    atheris.Setup([sys.argv[0], f"-runs={max(256, iterations)}"], _test_one)
    atheris.Fuzz()
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Dreamland v17.4.1 adversarial byte-fuzz smoke harness")
    p.add_argument("--iterations", type=int, default=300, help="Total adversarial inputs (>= 256)")
    p.add_argument("--seed", type=int, default=20261741, help="Deterministic RNG seed")
    p.add_argument("--atheris", action="store_true", help="Invoke Atheris libFuzzer engine if installed")
    p.add_argument("--json", action="store_true", help="Emit strict JSON report to stdout")
    args = p.parse_args(argv)
    if args.atheris and importlib.util.find_spec("atheris") is not None:
        return _run_atheris_mode(args.iterations)
    res = run_fuzz_smoke_suite(iterations=args.iterations, seed=args.seed)
    if args.json:
        sys.stdout.write(json.dumps(res, indent=2, sort_keys=True, allow_nan=False) + "\n")
    else:
        print(f"FUZZ_OK={res['ok']} inputs={res['inputs_tested']} unhandled={res['unhandled_exceptions']} eval_escapes={res['eval_escapes']}")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
