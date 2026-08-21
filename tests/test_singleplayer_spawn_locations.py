import random
import unittest

from launcher_lib.ui.singleplayer_window import _resolve_spawn_locations


class SpawnLocationsTests(unittest.TestCase):
    def test_keeps_positions_beyond_participant_count(self):
        locations = _resolve_spawn_locations(['4', '2'], 4, random.Random(1))

        self.assertEqual([3, 1], locations)

    def test_random_positions_use_full_map_capacity(self):
        locations = _resolve_spawn_locations(['随机', '随机'], 4, random.Random(1))

        self.assertEqual(2, len(locations))
        self.assertEqual(2, len(set(locations)))
        self.assertTrue(all(0 <= location < 4 for location in locations))


if __name__ == '__main__':
    unittest.main()
