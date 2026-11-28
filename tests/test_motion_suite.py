import tempfile
import unittest
from pathlib import Path
import wave

from motion_suite import key_pose, plan_audio, scene_lengths, speech_pose


class MotionSuiteTest(unittest.TestCase):
    def test_interpolates_and_releases_omitted_controls(self):
        keys = [{"at": 0, "angles": {"head": 8}, "blink": 1},
                {"at": 1, "angles": {"hair_tuft": -10}}]
        self.assertEqual(key_pose(keys, .5),
                         {"angles": {"head": 4, "hair_tuft": -5}, "blink": .5, "mouth": 0, "gaze": 0})
        self.assertEqual(key_pose(keys, 1)["angles"]["head"], 0)

    def test_speech_opens_on_vowel_and_closes_in_pause(self):
        timing = {"phonemes": [{"start": .10, "end": .20, "phoneme": "a"},
                              {"start": .20, "end": .40, "phoneme": "pau"}]}
        self.assertEqual([speech_pose(t, timing)["mouth"] for t in (0, .11, .30, .60)], [0, 1, 0, 0])

    def test_requires_speech_as_final_scene(self):
        with self.assertRaises(ValueError):
            scene_lengths({"fps": 24, "scenes": [{"id": "idle"}]}, 5, set())


    def test_narration_and_speech_use_separate_frame_aligned_spans(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def write(path, data):
                with wave.open(str(path), "wb") as file:
                    file.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
                    file.writeframes(data)

            cue = b"\x12\x01" * 2400
            speech = b"\x24\x02" * 4800
            write(root / "idle.wav", cue)
            write(root / "speech.wav", cue)
            write(root / "line.wav", speech)
            scenes = [{"id": "idle"}, {"id": "speech", "lead": .3}]
            prefixes, offset, _, data = plan_audio(root / "line.wav", root, scenes, [24, 24], 24)
            self.assertEqual(prefixes, [6, 6])
            self.assertEqual(data[:len(cue)], cue)
            self.assertEqual(data[60000:60000 + len(cue)], cue)
            start = round(offset * 24000) * 2
            self.assertEqual(data[start:start + len(speech)], speech)
