import unittest

from launcher_lib.core.singleplayer_slots import (
    _ai_house_numbers,
    _singleplayer_ai_capacity,
)


class SinglePlayerObserverSlotTests(unittest.TestCase):
    def test_active_player_reserves_one_map_slot(self):
        self.assertEqual(_singleplayer_ai_capacity(2, is_spectator=False), 1)
        self.assertEqual(_ai_house_numbers(1, is_spectator=False), [2])

    def test_observer_releases_slot_and_ai_starts_at_multi1(self):
        self.assertEqual(_singleplayer_ai_capacity(2, is_spectator=True), 2)
        self.assertEqual(_ai_house_numbers(2, is_spectator=True), [1, 2])

    def test_capacity_is_clamped_to_supported_house_count(self):
        self.assertEqual(_singleplayer_ai_capacity(99, is_spectator=True), 8)
        self.assertEqual(_singleplayer_ai_capacity(0, is_spectator=False), 0)


if __name__ == '__main__':
    unittest.main()
