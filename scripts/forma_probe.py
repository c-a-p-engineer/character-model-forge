#!/usr/bin/env python3
"""Opt-in Forma geometry probe; not a character reconstruction or VRM exporter."""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import subprocess
import shutil
import time
from pathlib import Path

from PIL import Image

PINNED = {
    "0.4.5": {
        "source": "https://github.com/wrong-nebula/forma/tree/afa9ca56b33616542f741b6ebda256ad27cc92d1",
        "license": "GPL-3.0-or-later",
        "files": {
            "bin/forma.mjs": "6bb946db59ffbcf6baf19d6da42eca3223b77cfcce70bc42d49443272e9b9966",
            "bin/blend-bridge.mjs": "f9086b01362499d64c8870d808d9160c8cb267c8a836b02af250331e3b687aa0",
            "lib/index.mjs": "23535d265795f11789caf9d6eb39e67676b98e75c3fad3e40128d74baad32e47",
            "lib/edge.mjs": "12f4df8ef1491ba4ab1266e005a61efcdb0c9f6cf5452b26370789303e9ea2c5",
            "package.json": "18a92760ea66b4fd5d0f5aa7889757b4aec0dcc19b3f321b066f9af2889ca56c",
            "wasm/forma.wasm": "a899888f3be36e9f636aae9c8dd52ff0c703d9c8b361ee88929643bcb9f4d2af",
        },
    },
    "0.4.0": {
        "source": "https://github.com/wrong-nebula/forma/tree/4bbf2e2c2a538f0525b4f04617d4bcae69854d07",
        "license": "MIT",
        "files": {
            "bin/forma.mjs": "83665b5d1bd384fc734e70445b37404c20dc2465ff07775896791049bbd62d6f",
            "lib/index.mjs": "b8f5b081f56b473bd539d87243eb0f0b856455061175d4b2ff8ef8a6aeb1b21e",
            "wasm/forma.wasm": "2040379bd0758a91a57480d25c928bf42f6717cc440bd443aefc9461aed2781f",
        },
    },
}
DEFAULT_REVISION = "0.4.5"
CASES = {
    "head": "head = sphere(0.25) | scale(0.90, 0.80, 1.0)\n",
    "prop": "prop = box(0.30, 0.20, 0.10) | cut(cyl(0.04, 0.20))\n",
    "ring": "ring = cyl(0.12, 0.05) | cut(cyl(0.04, 0.10))\n",
    "pixel-pin": (
        "pixel_pin = box(0.025, 0.016, 0.0028)"
        " | add(box(0.006, 0.008, 0.0018) | move(-0.0088, 0.008, 0))"
        " | add(box(0.006, 0.008, 0.0018) | move(0.0088, 0.008, 0))"
        " | cut(box(0.0017, 0.0018, 0.007) | move(-0.0058, -0.0005, 0))"
        " | cut(box(0.0017, 0.0018, 0.007) | move(0.0058, -0.0005, 0))\n"
    ),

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


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_wasm_distribution(executable, revision):
    pin = PINNED[revision]
    executable = executable.resolve(strict=True)
    root = executable.parent.parent
    if executable != root / "bin" / "forma.mjs":
        raise ValueError("Use the explicit pinned checkout's bin/forma.mjs")
    actual = {}
    for relative, expected in pin["files"].items():
        path = root / relative
        if path.resolve(strict=True) != path:
            raise ValueError(f"Unexpected symlink in pinned Forma checkout: {relative}")
        actual[relative] = sha256(path)
        if actual[relative] != expected:
            raise ValueError(f"Checksum mismatch in pinned Forma checkout: {relative}")
    return root, actual


def run_probe(executable, case, output, revision=DEFAULT_REVISION):
    executable = executable.resolve(strict=True)
    root, hashes = verify_wasm_distribution(executable, revision)
    node = shutil.which("node")
    if not node or int(subprocess.check_output([node, "--version"], text=True).strip().split(".")[0][1:]) < 24:
        raise ValueError("Use Node.js 24+ for the restricted local WASM runner")
    pin = PINNED[revision]
    # Start only exact local blobs, on our synthetic geometry. No automatic install,
    # child process permission, external environment secrets or .blend export.
    constrained = [node, "--permission", f"--allow-fs-read={root}"]
    env = {"PATH": str(Path(node).parent)}
    version = subprocess.run([*constrained, str(executable), "--version"], check=True,
                             capture_output=True, text=True, timeout=15, env=env).stdout.strip()
    if version != f"forma {revision}":
        raise ValueError(f"Unexpected Forma version {version!r}")
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    source = output / "model.forma"
    source.write_text(CASES[case], encoding="utf-8")
    glb, png = output / "model.glb", output / "preview.png"
    start = time.monotonic()
    result = subprocess.run(
        [*constrained, f"--allow-fs-read={output}", f"--allow-fs-write={output}",
         str(executable), "eval", "--strict", "--json", "--out", str(glb),
         "--render", str(png), str(source)],
        cwd=output, capture_output=True, text=True, timeout=60, env=env,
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
        "expected_source": pin["source"], "upstream_license": pin["license"],
        "version": version, "binary_sha256": hashes["bin/forma.mjs"], "verified_sha256": hashes,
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
    parser.add_argument("--revision", choices=PINNED, default=DEFAULT_REVISION)
    parser.add_argument("--case", choices=CASES, default="head")
    parser.add_argument("output", type=Path, help="New output directory")
    args = parser.parse_args()
    run_probe(args.forma, args.case, args.output, args.revision)


if __name__ == "__main__":
    main()
