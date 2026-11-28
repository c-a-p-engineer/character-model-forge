import unittest

from motion_suite import key_pose, scene_lengths, speech_pose


class MotionSuiteTest(unittest.TestCase):
    def test_interpolates_and_releases_omitted_controls(self):
        keys = [{"at": 0, "angles": {"head": 8}, "blink": 1},
                {"at": 1, "angles": {"hair_tuft": -10}}]
        self.assertEqual(key_pose(keys, .5),
                         {"angles": {"head": 4, "hair_tuft": -5}, "blink": .5, "mouth": 0})
        self.assertEqual(key_pose(keys, 1)["angles"]["head"], 0)

    def test_speech_opens_on_vowel_and_closes_in_pause(self):
        timing = {"phonemes": [{"start": .10, "end": .20, "phoneme": "a"},
                              {"start": .20, "end": .40, "phoneme": "pau"}]}
        self.assertEqual([speech_pose(t, timing)["mouth"] for t in (0, .11, .30, .60)], [0, 1, 0, 0])

    def test_requires_speech_as_final_scene(self):
        with self.assertRaises(ValueError):
            scene_lengths({"fps": 24, "scenes": [{"id": "idle"}]}, 5, set())
