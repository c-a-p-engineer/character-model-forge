import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]/"scripts"
sys.path.insert(0,str(SCRIPTS))
ASSET_DEPS = all(importlib.util.find_spec(k) for k in ("numpy","cv2","PIL"))


class FullBodyTimelineTest(unittest.TestCase):
    def test_time_order_and_both_arms_share_raising_sign(self):
        from fullbody_2d.timeline import channels

        neutral = channels(0)
        arms = channels(21)
        self.assertEqual(neutral["ParamEyeLOpen"],1)
        self.assertGreater(arms["ParamArmLA"],0)
        self.assertGreater(arms["ParamArmRA"],0)
        self.assertGreater(arms["ParamArmLB"],0)
        self.assertGreater(arms["ParamArmRB"],0)

    def test_voice_has_distinct_vowel_targets_and_closed_consonant(self):
        from fullbody_2d.timeline import channels, VOICE_START

        timing={"phonemes":[{"phoneme":v,"start":i,"end":i+.4} for i,v in enumerate("aiueok")]}
        frames = [channels(VOICE_START+i+.15,timing) for i in range(6)]
        mouth = [(p["ParamMouthOpenY"],p["ParamMouthForm"]) for p in frames]
        self.assertEqual(len(set(mouth)),6)
        self.assertEqual(mouth[-1],(0,0))

    def test_seek_replay_matches_frame_after_previous_physics_steps(self):
        from fullbody_2d.timeline import timeline

        param = SimpleNamespace(id="ParamAngleX",min=-30,max=30)
        output = SimpleNamespace(id="hair",min=-1,max=1)
        spring = SimpleNamespace(all_drivers=lambda:["ParamAngleX"],output_param="hair",length=.75,drag=.2)
        model = SimpleNamespace(parameters=[param,output],physics=[spring])
        all_frames = list(timeline(model,120,seed=4))
        self.assertEqual(all_frames[60],list(timeline(model,61,seed=4))[-1])
        self.assertNotEqual(all_frames[60],list(timeline(model,61,seed=7))[-1])
        self.assertGreater(max(abs(f["hair"]) for f in all_frames),.01)


@unittest.skipUnless(ASSET_DEPS,"optional full-body image dependencies")
class FullBodyAssetTest(unittest.TestCase):
    def test_fallback_mask_never_overrides_a_lower_z_visible_limb(self):
        from PIL import Image
        from fullbody_2d.assets import ownership

        source = Image.new("RGBA",(3,2),(90,50,30,133))
        limb = Image.new("L",(3,2))
        limb.putpixel((1,0),255)
        owner=ownership(source,[{"mask":limb},{"base":True,"mask":Image.new("L",(3,2),255)}])
        self.assertEqual(owner.tolist(),[[1,0,1],[1,1,1]])

    def test_unmatched_psd_coverage_fails_explicitly(self):
        from PIL import Image
        from fullbody_2d.assets import ownership

        source = Image.new("RGBA",(3,2),(10,30,50,128))
        with self.assertRaisesRegex(ValueError,"unassigned"):
            ownership(source,[{"mask":Image.new("L",(3,2),0)}])
