import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from forma_probe import verify_glb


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
