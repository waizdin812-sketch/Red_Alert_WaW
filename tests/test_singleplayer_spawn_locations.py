import random
import unittest
from types import SimpleNamespace

from PyQt5 import QtWidgets

from launcher_lib.ui.singleplayer_window import (
    SinglePlayerWindow,
    _map_supports_player_count,
    _resolve_spawn_locations,
)


def test_player_count_filter_does_not_accept_out_of_range_maps():
    maps = [
        {'name': '双倍反射器', 'minplayers': 4, 'maxplayers': 4},
        {'name': '标准双人图', 'minplayers': 2, 'maxplayers': 2},
    ]
    candidates = [entry for entry in maps if _map_supports_player_count(entry, 2)]
    assert [entry['name'] for entry in candidates] == ['标准双人图']


def test_competition_map_uses_referee_slot_offset():
    five_position_map = {'minplayers': 5, 'maxplayers': 5}
    assert not _map_supports_player_count(five_position_map, 5, player_offset=1)
    assert _map_supports_player_count(five_position_map, 4, player_offset=1)
    assert not _map_supports_player_count(five_position_map, 4)


def test_two_player_selector_only_lists_two_player_capacity_maps():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    host = SimpleNamespace(
        map_list_widget=QtWidgets.QListWidget(),
        map_list=[
            {'section': 'duel', 'name': 'Duel', 'minplayers': 2, 'maxplayers': 2},
            {'section': 'pve', 'name': 'PVE', 'minplayers': 2, 'maxplayers': 3},
            {'section': 'large', 'name': 'Large', 'minplayers': 4, 'maxplayers': 4},
        ],
        battle_modes={},
    )

    SinglePlayerWindow._populate_map_list_widget(host, player_filter=2)

    assert [entry['section'] for entry in host.filtered_maps] == ['duel']
    assert [host.map_list_widget.item(i).text()
            for i in range(host.map_list_widget.count())] == ['Duel']


class SpawnLocationsTests(unittest.TestCase):
    def test_keeps_positions_beyond_participant_count(self):
        locations = _resolve_spawn_locations(['4', '2'], 4, random.Random(1))

        self.assertEqual([3, 1], locations)

    def test_random_positions_use_full_map_capacity(self):
        locations = _resolve_spawn_locations(['随机', '随机'], 4, random.Random(1))

        self.assertEqual(2, len(locations))
        self.assertEqual(2, len(set(locations)))
        self.assertTrue(all(0 <= location < 4 for location in locations))


class MapPlayerFilterTests(unittest.TestCase):
    def test_pve_map_uses_min_max_player_range(self):
        pve_map = {'minplayers': 2, 'maxplayers': 3}

        self.assertTrue(_map_supports_player_count(pve_map, 3))
        self.assertFalse(_map_supports_player_count(pve_map, 2))
        self.assertFalse(_map_supports_player_count(pve_map, 4))

    def test_fixed_player_map_stays_exact(self):
        standard_map = {'maxplayers': 2}

        self.assertTrue(_map_supports_player_count(standard_map, 2))
        self.assertFalse(_map_supports_player_count(standard_map, 3))


if __name__ == '__main__':
    unittest.main()
