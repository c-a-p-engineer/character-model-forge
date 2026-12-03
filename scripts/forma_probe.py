#!/usr/bin/env python3
"""Opt-in Forma geometry probe; not a character reconstruction or VRM exporter."""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import subprocess
import time
from pathlib import Path

from PIL import Image

VERSION = "forma 0.4.0"
SOURCE = "https://github.com/wrong-nebula/forma/tree/4bbf2e2c2a538f0525b4f04617d4bcae69854d07"
CASES = {
    "head": "head = sphere(0.25) | scale(0.90, 0.80, 1.0)\n",
    "prop": "prop = box(0.30, 0.20, 0.10) | cut(cyl(0.04, 0.20))\n",
}


def verify_glb(path):
    data = path.read_bytes()
    if len(data) < 20 or struct.unpack_from("<4sII", data) != (b"glTF", 2, len(data)):
        raise ValueError("Invalid GLB header")
    size, kind = struct.unpack_from("<I4s", data, 12)
    if kind != b"JSON" or size == 0 or size % 4 or 20 + size > len(data):
        raise ValueError("Invalid GLB JSON chunk")
    document = json.loads(data[20:20 + size])
    if document.get("asset", {}).get("version") != "2.0" or not any(
        mesh.get("primitives") for mesh in document.get("meshes", [])
    ):
        raise ValueError("GLB has no declared mesh geometry")


def run_probe(executable, case, output):
    executable = executable.resolve(strict=True)
    if not executable.is_file():
        raise ValueError("Use an explicitly reviewed local Forma executable")
    digest = hashlib.sha256(executable.read_bytes()).hexdigest()
    version = subprocess.run([str(executable), "--version"], check=True,
                             capture_output=True, text=True, timeout=15).stdout.strip()
    if version != VERSION:
        raise ValueError(f"Expected {VERSION}, got {version!r}")
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    source = output / "model.forma"
    source.write_text(CASES[case], encoding="utf-8")
    glb, png = output / "model.glb", output / "preview.png"
    start = time.monotonic()
    result = subprocess.run(
        [str(executable), "eval", "--strict", "--json", "--out", str(glb),
         "--render", str(png), str(source)],
        cwd=output, capture_output=True, text=True, timeout=60,
    )
    (output / "stdout.txt").write_text(result.stdout, encoding="utf-8")
    (output / "stderr.txt").write_text(result.stderr, encoding="utf-8")
    result.check_returncode()
    observation = json.loads(result.stdout)
    if observation.get("ok") is not True:
        raise ValueError("Forma strict evaluation did not report success")
    verify_glb(glb)
    with Image.open(png) as image:
        if image.format != "PNG":
            raise ValueError("Preview is not a PNG")
        dimensions = image.size
        image.verify()
    with Image.open(png) as image:
        image.load()
    report = {
        "backend": "forma", "status": "smoke_checks_passed", "case": case,
        "expected_source": SOURCE, "version": version, "binary_sha256": digest,
        "seconds": round(time.monotonic() - start, 4), "preview_size": dimensions,
        "observation": observation, "visual_review": "pending",
        "independent_topology_review": "pending", "vrm_validation": "not_applicable",
    }
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forma", type=Path, required=True,
                        help="Explicit path to a reviewed local Forma executable")
    parser.add_argument("--case", choices=CASES, default="head")
    parser.add_argument("output", type=Path, help="New output directory")
    args = parser.parse_args()
    run_probe(args.forma, args.case, args.output)


if __name__ == "__main__":
    main()
