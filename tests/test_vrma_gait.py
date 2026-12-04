"""Check IK recovery and the planted interval from the serialized animation."""

import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from importlib.util import find_spec

if find_spec("numpy") is None:
    raise unittest.SkipTest("Optional numpy dependency for vrma_gait")
if find_spec("scipy") is None:
    raise unittest.SkipTest("Optional scipy dependency for vrma_gait")

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from vrma_gait import build, solve_leg


class GaitTest(unittest.TestCase):
    def test_two_bone_reach(self):
        up = np.array([0.01, -0.34, 0.02])
        low = np.array([0.02, -0.30, -0.01])
        target = np.array([-0.05, -0.55, 0.15])
        a, b = solve_leg(up, low, target)
        np.testing.assert_allclose(a.apply(up + b.apply(low)), target, atol=1e-8)

    def test_contacts_after_serialization(self):
        rest = {
            key: np.array([0, y, 0.003])
            for key, y in [
                ("hips", 0.83),
                ("spine", 0.93),
                ("chest", 1.12),
                ("neck", 1.32),
                ("head", 1.4),
            ]
        }
        for side, sign in [("left", 1), ("right", -1)]:
            for part, x, y, z in [
                ("UpperLeg", 0.09, 0.79, 0),
                ("LowerLeg", 0.10, 0.43, 0.01),
                ("Foot", 0.10, 0.07, 0),
                ("Shoulder", 0.08, 1.24, 0),
                ("UpperArm", 0.17, 1.24, 0),
                ("LowerArm", 0.39, 1.23, 0),
                ("Hand", 0.61, 1.22, 0),
            ]:
                rest[side + part] = np.array([sign * x, y, z])
        with tempfile.TemporaryDirectory() as folder:
            for kind in ["walk", "run"]:
                path = Path(folder) / (kind + ".vrma")
                meta = build(rest, kind, path)
                raw = path.read_bytes()
                n = struct.unpack_from("<I", raw, 12)[0]
                d = json.loads(raw[20 : 20 + n])
                binbuf = raw[28 + n :]
                tracks = {}

                def values(idx):
                    a = d["accessors"][idx]
                    view = d["bufferViews"][a["bufferView"]]
                    return np.frombuffer(
                        binbuf,
                        dtype="<f4",
                        count=view["byteLength"] // 4,
                        offset=view["byteOffset"],
                    ).reshape(a["count"], -1)

                anim = d["animations"][0]
                for channel in anim["channels"]:
                    target = channel["target"]
                    sampler = anim["samplers"][channel["sampler"]]
                    tracks[d["nodes"][target["node"]]["name"], target["path"]] = values(
                        sampler["output"]
                    )
                clocks = values(sampler["input"]).ravel()
                for side, offset in [("left", 0), ("right", 0.5)]:
                    positions = {}
                    for i, t in enumerate(clocks[:-1]):
                        phase = t / meta["period"] + offset
                        if phase % 1 >= meta["stanceFraction"]:
                            continue
                        point = tracks["hips", "translation"][i].copy()
                        rot = Rotation.from_quat(tracks["hips", "rotation"][i])
                        prev = "hips"
                        for part in ("UpperLeg", "LowerLeg", "Foot"):
                            key = side + part
                            point += rot.apply(rest[key] - rest[prev])
                            rot = rot * Rotation.from_quat(tracks[key, "rotation"][i])
                            prev = key
                        point[2] += t * meta["treadmillSpeedMps"]
                        positions.setdefault(int(phase), []).append(point)
                    for group in positions.values():
                        self.assertLess(np.max(np.ptp(group, axis=0)), 0.001)


if __name__ == "__main__":
    unittest.main()
