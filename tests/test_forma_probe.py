import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from unittest.mock import patch
from forma_probe import sha256, verify_glb, verify_wasm_distribution


class FormaProbeTests(unittest.TestCase):
    def test_glb_header_and_mesh_declaration(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "model.glb"
            payload = json.dumps({"asset": {"version": "2.0"},
                                  "meshes": [{"primitives": [{"attributes": {}}]}]}).encode()
            payload += b" " * (-len(payload) % 4)
            path.write_bytes(struct.pack("<4sII", b"glTF", 2, 20 + len(payload)) +
                             struct.pack("<I4s", len(payload), b"JSON") + payload)
            verify_glb(path)
            path.write_bytes(b"broken")
            with self.assertRaises(ValueError):
                verify_glb(path)


    def test_each_file_in_the_wasm_dependency_chain_is_verified(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            expected = {}
            for name in ("bin/forma.mjs", "lib/index.mjs", "wasm/forma.wasm"):
                p = root / name
                p.parent.mkdir(exist_ok=True)
                p.write_text(name)
                expected[name] = sha256(p)
            pin = {"test": {"files": expected}}
            with patch("forma_probe.PINNED", pin):
                self.assertEqual(verify_wasm_distribution(root / "bin/forma.mjs", "test"),
                                 (root.resolve(), expected))
                (root / "lib/index.mjs").write_text("changed")
                with self.assertRaisesRegex(ValueError, "Checksum mismatch.*index.mjs"):
                    verify_wasm_distribution(root / "bin/forma.mjs", "test")

    def test_symlinked_dependency_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "bin").mkdir()
            executable = root / "bin/forma.mjs"
            executable.write_text("entry")
            other = root / "payload"
            other.write_text("wasm")
            (root / "wasm").mkdir()
            (root / "wasm/forma.wasm").symlink_to(other)
            pin = {"test": {"files": {"bin/forma.mjs": sha256(executable), "wasm/forma.wasm": sha256(other)}}}
            with patch("forma_probe.PINNED", pin):
                with self.assertRaisesRegex(ValueError, "Unexpected symlink"):
                    verify_wasm_distribution(executable, "test")
