import configparser
import io
import random
import unittest

from launcher_lib.core.mp_spawn_config import (
    apply_map_directives,
    build_spawn_ini_contents,
    process_monitor_state,
)


def parse_ini(content):
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    parser.optionxform = str
    parser.read_file(io.StringIO(content))
    return parser


class MultiplayerMapDirectiveTests(unittest.TestCase):
    def test_applies_auto_repair_and_mode_rules_without_synthetic_pve_sections(self):
        source = b'[IQ]\r\nRepairSell=1\r\n\r\n[MAPPVE1]\r\nAIBuildThis=yes\r\n'
        mode = b'[General]\r\nTeamDelays=600,1000,1000\r\n'

        result = apply_map_directives(source, auto_repair=True, mode_ini_bytes=mode)
        text = result.decode('utf-8')

        self.assertIn('RepairSell=0', text)
        self.assertEqual(1, text.count('[MAPPVE1]'))
        self.assertIn('[General]', text)
        self.assertIn('TeamDelays=600,1000,1000', text)

    def test_pve_mode_does_not_create_flag_sections(self):
        result = apply_map_directives(b'[Header]\n', pve_mode=True)
        text = result.decode('utf-8')
        self.assertNotIn('[MAPPVE1]', text)
        self.assertNotIn('[MAPPVE2]', text)
        self.assertNotIn('[MAPPVE3]', text)

    def test_preserves_unmodified_map_bytes(self):
        source = b'\x00\xffbinary-map-data'

        self.assertIs(source, apply_map_directives(source, False, False))


class MultiplayerSpawnConfigTests(unittest.TestCase):
    def setUp(self):
        self.players = [
            {
                'player_id': 'host', 'name': 'Host', 'ip': '10.10.0.1',
                'config': {'country': '盟军', 'color': '红色', 'team': 'A', 'position': '8'},
            },
            {
                'player_id': 'client', 'name': 'Client', 'ip': '10.10.0.2',
                'config': {'country': '苏军', 'color': '蓝色', 'team': 'A', 'position': '7'},
            },
        ]
        self.ai_players = [
            {'slot': '中校：久经沙场', 'country': '盟军', 'color': '绿色',
             'team': 'B', 'position': '随机'},
        ]
        self.country_ids = {'盟军': 0, '苏军': 1}
        self.color_ids = {'红色': 0, '蓝色': 1, '绿色': 2, '黄色': 3}
        self.settings = {
            'scenario': 'spawnmap.ini',
            'map_name': '测试地图',
            'map_section': 'TESTMAP',
            'map_maxplayers': 8,
            'game_mode': 3,
            'mode_display': '标准',
            'host_ip': '10.10.0.1',
        }

    def test_builds_ai_shared_game_id_positions_and_alliances(self):
        contents = build_spawn_ini_contents(
            self.players, self.ai_players, self.country_ids, self.color_ids,
            self.settings, rng=random.Random(7), game_id=45678, seed=123,
        )

        self.assertEqual({'host', 'client'}, set(contents))
        host = parse_ini(contents['host'])
        client = parse_ini(contents['client'])
        for parser in (host, client):
            self.assertEqual('spawnmap.ini', parser['Settings']['Scenario'])
            self.assertEqual('1', parser['Settings']['AIPlayers'])
            self.assertEqual('45678', parser['Settings']['GameID'])
            locations = {
                parser['SpawnLocations'][key]
                for key in parser['SpawnLocations']
            }
            self.assertEqual(3, len(locations))
            self.assertTrue({'6', '7'} <= locations)
            self.assertTrue(all(0 <= int(value) < 8 for value in locations))
            self.assertEqual('1', parser['Multi1_Alliances']['HouseAllyOne'])
            self.assertEqual('0', parser['Multi2_Alliances']['HouseAllyOne'])

        self.assertEqual('Host', host['Settings']['Name'])
        self.assertEqual('Client', host['Other1']['Name'])
        self.assertEqual('Client', client['Settings']['Name'])
        self.assertEqual('Host', client['Other1']['Name'])

        # House numbering is perspective-specific: Multi1 is local.
        self.assertEqual('7', host['SpawnLocations']['Multi1'])
        self.assertEqual('6', client['SpawnLocations']['Multi1'])
        self.assertNotIn('Multi2', host['HouseHandicaps'])
        self.assertEqual('1', host['HouseHandicaps']['Multi3'])

    def test_ai_mode_defaults_humans_and_ai_to_separate_teams(self):
        players = [
            dict(player, config=dict(player['config'], team='无'))
            for player in self.players
        ]
        ai_players = [
            dict(self.ai_players[0], team='无'),
            dict(self.ai_players[0], team='无', position='随机'),
        ]

        contents = build_spawn_ini_contents(
            players, ai_players, self.country_ids, self.color_ids,
            self.settings, rng=random.Random(7), game_id=1, seed=1,
        )
        parser = parse_ini(contents['host'])

        self.assertEqual('1', parser['Multi1_Alliances']['HouseAllyOne'])
        self.assertEqual('0', parser['Multi2_Alliances']['HouseAllyOne'])
        self.assertEqual('3', parser['Multi3_Alliances']['HouseAllyOne'])
        self.assertEqual('2', parser['Multi4_Alliances']['HouseAllyOne'])

    def test_pvp_without_ai_defaults_to_free_for_all(self):
        players = [
            dict(player, config=dict(player['config'], team='无'))
            for player in self.players
        ]

        contents = build_spawn_ini_contents(
            players, [], self.country_ids, self.color_ids,
            self.settings, rng=random.Random(7), game_id=1, seed=1,
        )
        parser = parse_ini(contents['host'])

        self.assertFalse(any(section.endswith('_Alliances')
                             for section in parser.sections()))

    def test_rejects_duplicate_explicit_spawn_positions(self):
        self.players[1]['config']['position'] = '8'

        with self.assertRaisesRegex(ValueError, '出生点 8 重复'):
            build_spawn_ini_contents(
                self.players, [], self.country_ids, self.color_ids,
                self.settings, rng=random.Random(1), game_id=1, seed=1,
            )

    def test_shared_spawn_assignments_for_two_to_eight_players(self):
        for count in range(2, 9):
            players = [
                {'player_id': f'p{i}', 'name': f'Player{i}',
                 'ip': f'10.10.0.{i + 1}',
                 'config': {'position': str(count - i)}}
                for i in range(count)
            ]
            expected = {f'Multi{i + 1}': str(count - i - 1)
                        for i in range(count)}
            for host in players:
                with self.subTest(count=count, host=host['player_id']):
                    contents = build_spawn_ini_contents(
                        players, [], self.country_ids, self.color_ids,
                        dict(self.settings, host_player_id=host['player_id']),
                        rng=random.Random(7),
                    )
                    for player in players:
                        actual = dict(parse_ini(contents[player['player_id']])['SpawnLocations'])
                        local_index = next(i for i, item in enumerate(players)
                                           if item['player_id'] == player['player_id'])
                        expected_order = [local_index] + [i for i in range(count)
                                                          if i != local_index]
                        expected_local = {
                            f'Multi{i + 1}': str(count - participant - 1)
                            for i, participant in enumerate(expected_order)
                        }
                        self.assertEqual(expected_local, actual)
                    self.assert_direct_peer_endpoints(players, contents, host['player_id'])

    def test_shared_random_spawns_with_ai_and_observer(self):
        for with_observer in (False, True):
            with self.subTest(observer=with_observer):
                players = [dict(player, config=dict(player['config'], position='随机'))
                           for player in self.players]
                if with_observer:
                    players.insert(1, {
                        'player_id': 'observer', 'name': 'Observer', 'ip': '10.10.0.3',
                        'config': {'is_spectator': True},
                    })
                contents = build_spawn_ini_contents(
                    players, self.ai_players, self.country_ids, self.color_ids,
                    self.settings, rng=random.Random(7),
                )
                expected = dict(parse_ini(contents['host'])['SpawnLocations'])
                offset = int(with_observer)
                self.assertEqual({f'Multi{i + offset}' for i in range(1, 4)}, set(expected))
                self.assertEqual(3, len(set(expected.values())))
                for player in players:
                    actual = dict(parse_ini(contents[player['player_id']])['SpawnLocations'])
                    self.assertEqual(set(expected.values()), set(actual.values()))

    def assert_direct_peer_endpoints(self, players, contents, host_id):
        parsed = {pid: parse_ini(content) for pid, content in contents.items()}
        for local in players:
            ini = parsed[local['player_id']]
            self.assertEqual('1234', ini['Settings']['Port'])
            self.assertEqual('0', ini['Tunnel']['Port'])
            self.assertEqual('0.0.0.0', ini['Tunnel']['Ip'])
            self.assertEqual(str(local['player_id'] == host_id), ini['Settings']['Host'])
            others = [p for p in players if p['player_id'] != local['player_id']]
            sections = [s for s in ini.sections() if s.startswith('Other')]
            self.assertEqual(len(others), len(sections))
            for index, peer in enumerate(others, 1):
                remote = parsed[peer['player_id']]['Settings']
                endpoint = ini[f'Other{index}']
                self.assertEqual(peer['ip'], endpoint['Ip'])
                self.assertEqual(remote['Name'], endpoint['Name'])
                self.assertEqual(remote['Port'], endpoint['Port'])
                self.assertEqual(remote['GameID'], ini['Settings']['GameID'])
                self.assertEqual(remote['Seed'], ini['Settings']['Seed'])

    def test_direct_udp_endpoints_for_two_to_eight_players_and_each_host(self):
        for count in range(2, 9):
            players = [
                {'player_id': f'p{i}', 'name': f'Player{i}',
                 'ip': f'10.231.81.{119 + i}', 'config': {}}
                for i in range(count)
            ]
            for host in players:
                with self.subTest(count=count, host=host['player_id']):
                    settings = dict(self.settings, host_ip=host['ip'],
                                    host_player_id=host['player_id'])
                    contents = build_spawn_ini_contents(
                        players, [], self.country_ids, self.color_ids, settings,
                        rng=random.Random(7),
                    )
                    self.assert_direct_peer_endpoints(players, contents, host['player_id'])

    def test_observer_has_udp_endpoint_but_ai_does_not(self):
        players = self.players + [
            {'player_id': 'observer', 'name': 'Observer', 'ip': '10.10.0.3',
             'config': {'is_spectator': True}},
        ]
        contents = build_spawn_ini_contents(
            players, self.ai_players, self.country_ids, self.color_ids,
            self.settings, rng=random.Random(7),
        )
        self.assert_direct_peer_endpoints(players, contents, 'host')

    def test_allows_two_observers(self):
        for player in self.players:
            player['config']['is_spectator'] = True

        contents = build_spawn_ini_contents(
            self.players, [], self.country_ids, self.color_ids,
            self.settings, rng=random.Random(1), game_id=1, seed=1,
        )

        self.assertEqual({'host', 'client'}, set(contents))
        for content in contents.values():
            settings = parse_ini(content)['Settings']
            self.assertEqual('0', settings['PlayerCount'])
            self.assertEqual('True', settings['IsSpectator'])

    def test_rejects_more_participants_than_map_capacity(self):
        self.settings['map_maxplayers'] = 2

        with self.assertRaisesRegex(ValueError, '地图最多支持 2 名参与者'):
            build_spawn_ini_contents(
                self.players, self.ai_players, self.country_ids, self.color_ids,
                self.settings, rng=random.Random(1), game_id=1, seed=1,
            )


class MultiplayerProcessMonitorTests(unittest.TestCase):
    def test_waits_for_slow_process_before_declaring_launch_failed(self):
        self.assertEqual('waiting', process_monitor_state(False, False, 5))
        self.assertEqual('failed', process_monitor_state(False, False, 16))

    def test_only_ends_after_process_was_seen(self):
        self.assertEqual('running', process_monitor_state(True, False, 2))
        self.assertEqual('ended', process_monitor_state(False, True, 3))


if __name__ == '__main__':
    unittest.main()
