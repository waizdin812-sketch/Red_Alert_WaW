import configparser
from pathlib import Path
import random
import unittest

from launcher_lib.core.mp_spawn_config import (build_spawn_ini_contents,
    log_spawn_endpoints, validate_multiplayer_port, validate_peer_routes)
import socket


def parse(text):
    ini = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=(';',))
    ini.read_string(text)
    return ini


def _alliance_groups(text):
    ini = parse(text)
    groups = []
    for section in ini.sections():
        match = __import__('re').fullmatch(r'Multi(\d+)_Alliances', section)
        if not match:
            continue
        members = {int(match.group(1))}
        members.update(int(value) + 1 for value in ini[section].values())
        groups.append(members)
    return groups


class SpawnHouseRegression(unittest.TestCase):
    def test_game_difficulty_labels_and_legacy_labels_keep_handicaps(self):
        players = [dict(player_id='host', name='Host', ip='10.0.0.1', config={})]
        for label, handicap in [('士官：初出茅庐', '2'),
                                 ('中校：久经沙场', '1'),
                                 ('上将：冷酷凶残', '0'),
                                 ('中等：久经沙场', '1'),
                                 ('困难：冷酷凶残', '0'),
                                 ('冷酷：困难上将', '0')]:
            with self.subTest(label=label):
                outputs = build_spawn_ini_contents(
                    players, [{'slot': label}], {'Country': 0}, {'Yellow': 0, 'Red': 1},
                    {'map_maxplayers': 2}, rng=random.Random(1))
                ini = parse(outputs['host'])
                self.assertEqual(ini['HouseHandicaps']['Multi2'], handicap)

    def test_unspecified_humans_follow_the_first_explicit_human_team(self):
        players = [
            dict(player_id=f'p{i}', name=f'Player{i}', ip=f'10.0.0.{i}',
                 config={'team': team, 'position': '随机'})
            for i, team in enumerate(('C', '无', '随机', '无'), 1)
        ]
        ai = [{'team': '无', 'position': '随机'} for _ in range(4)]
        contents = build_spawn_ini_contents(
            players, ai, {}, {f'color{i}': i for i in range(8)},
            {'map_maxplayers': 8}, rng=random.Random(2))

        for content in contents.values():
            groups = {frozenset(group) for group in _alliance_groups(content)}
            self.assertEqual(groups, {frozenset({1, 2, 3, 4}), frozenset({5, 6, 7, 8})})

    def test_unspecified_ai_follow_the_first_explicit_ai_team(self):
        players = [
            dict(player_id=f'p{i}', name=f'Player{i}', ip=f'10.0.0.{i}',
                 config={'team': '无', 'position': '随机'})
            for i in (1, 2)
        ]
        ai = [
            {'team': team, 'position': '随机'}
            for team in ('D', '无', '随机', '无')
        ]
        contents = build_spawn_ini_contents(
            players, ai, {}, {f'color{i}': i for i in range(8)},
            {'map_maxplayers': 6}, rng=random.Random(3))

        for content in contents.values():
            groups = _alliance_groups(content)
            self.assertIn({3, 4, 5, 6}, groups)

    def test_all_unspecified_humans_and_ai_keep_separate_default_teams(self):
        players = [
            dict(player_id=f'p{i}', name=f'Player{i}', ip=f'10.0.0.{i}',
                 config={'team': '无', 'position': '随机'})
            for i in (1, 2)
        ]
        ai = [{'team': '无', 'position': '随机'} for _ in range(2)]
        contents = build_spawn_ini_contents(
            players, ai, {}, {f'color{i}': i for i in range(8)},
            {'map_maxplayers': 4}, rng=random.Random(5))
        for content in contents.values():
            groups = {frozenset(group) for group in _alliance_groups(content)}
            self.assertEqual(groups, {frozenset({1, 2}), frozenset({3, 4})})

    def test_unspecified_members_follow_first_team_without_overriding_other_explicit_choices(self):
        players = [
            dict(player_id=f'p{i}', name=f'Player{i}', ip=f'10.0.0.{i}',
                 config={'team': team, 'position': '随机', 'color': f'color{i}'})
            for i, team in enumerate(('C', '无', 'D', '随机'), 1)
        ]
        contents = build_spawn_ini_contents(
            players, [], {}, {f'color{i}': i for i in range(8)},
            {'map_maxplayers': 4}, rng=random.Random(4))
        for content in contents.values():
            groups = {frozenset(group) for group in _alliance_groups(content)}
            self.assertEqual(groups, {frozenset({1, 2, 4})})

    def test_udp_port_validation_detects_live_listener(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
            self.assertFalse(validate_multiplayer_port(port, '127.0.0.1'))
        finally:
            sock.close()
    def test_missing_remote_virtual_ip_is_rejected(self):
        with self.assertRaisesRegex(ValueError, '缺少 n2n 虚拟 IP'):
            build_spawn_ini_contents(
                [dict(player_id='host', ip='10.0.0.1', config={}),
                 dict(player_id='guest', ip='', config={})], [],
                {'随机': 0}, {'随机': 0}, {'map_maxplayers': 2},
                rng=random.Random(1), game_id=1, seed=1)

    def test_endpoint_log_includes_every_adjacent_peer(self):
        text = '[Settings]\r\nGameID=42\r\nPort=1234\r\n'
        text += ''.join(f'[Other{i}]\r\nIp=10.0.0.{i+1}\r\nPort=1234 ; peer\r\n'
                        for i in range(1,8))
        with self.assertLogs(level='INFO') as logs:
            endpoints = log_spawn_endpoints(text)
        self.assertEqual(endpoints, [(f'Other{i}',f'10.0.0.{i+1}','1234') for i in range(1,8)])
        self.assertIn('game_id=42', logs.output[0])

    def test_peer_route_reports_kernel_selected_interface(self):
        routes = validate_peer_routes([('Other1', '127.0.0.1', 1234)], '127.0.0.1')
        self.assertEqual(len(routes), 1)
        self.assertEqual(routes[0]['local_ip'], '127.0.0.1')
        self.assertTrue(routes[0]['ok'])

    def build(self, observer=False):
        players = [
            dict(player_id='host', name='Host', ip='10.0.0.1',
                 config=dict(color='high', country='a', team='A', position='1')),
            dict(player_id='guest', name='Guest', ip='10.0.0.2',
                 config=dict(color='low', country='b', team='B', position='2')),
        ]
        if observer:
            players.append(dict(player_id='observer', name='Observer', ip='10.0.0.3',
                                config=dict(color='middle', is_spectator=True)))
        ais = [dict(color='aihigh', country='a', position='3', team='A'),
               dict(color='ailow', country='b', position='4', team='B')]
        result = build_spawn_ini_contents(players, ais, {'a':0, 'b':1},
                    {'high':7,'low':1,'middle':4,'aihigh':6,'ailow':2},
                    {'map_maxplayers':4,'host_player_id':'host'},
                    rng=random.Random(7), game_id=12345, seed=34567)
        return {key:parse(value) for key,value in result.items()}

    def test_human_color_order_ai_room_order_and_asymmetric_alliances(self):
        result = self.build()
        host, guest = result['host'], result['guest']
        self.assertEqual(dict(host['SpawnLocations']),
                         {'multi1':'1','multi2':'0','multi3':'2','multi4':'3'})
        self.assertEqual(dict(host['HouseColors']), {'multi3':'6','multi4':'2'})
        self.assertEqual(host['Multi2_Alliances']['HouseAllyOne'], '2')
        self.assertEqual(host['Multi1_Alliances']['HouseAllyOne'], '3')
        for section in host.sections():
            if section not in ('Settings','Other1'):
                self.assertEqual(dict(host[section]), dict(guest[section]))
        self.assertEqual(host['Settings']['PlayerCount'], '2')
        self.assertEqual(host['Settings']['AIPlayers'], '2')
        self.assertEqual(host['Other1']['Ip'], '10.0.0.2')
        self.assertEqual(guest['Other1']['Ip'], '10.0.0.1')
        self.assertEqual(host['Other1']['Port'], guest['Settings']['Port'])
        self.assertEqual(host['Settings']['Color'], '7')
        self.assertEqual(guest['Settings']['Color'], '1')

    def test_observer_keeps_color_sorted_house_without_consuming_waypoint(self):
        result = self.build(observer=True)
        for ini in result.values():
            self.assertEqual(ini['Settings']['PlayerCount'], '3')
            self.assertEqual(dict(ini['IsSpectator']), {'multi2':'True'})
            self.assertEqual(dict(ini['SpawnLocations']),
                {'multi1':'1','multi3':'0','multi4':'2','multi5':'3'})
            self.assertNotIn('Multi2_Alliances', ini)
            self.assertEqual(dict(ini['HouseColors']), {'multi4':'6','multi5':'2'})
        self.assertEqual(result['observer']['Settings']['IsSpectator'], 'True')

    def test_official_two_humans_two_ai_fixture(self):
        root = Path(__file__).resolve().parents[1]
        fixtures = [parse((root/'tools/spawns/DTACNCNET_OFFICAL'/name).read_text(encoding='utf-8-sig'))
                    for name in ('spawn2-CC.ini','spawn2-QQ.ini')]
        colors = {str(i):i for i in range(8)}
        players = [dict(player_id=f['Settings']['Name'], name=f['Settings']['Name'],
                    ip=f'10.0.0.{i+1}', config=dict(color=f['Settings']['Color'],
                    country=f['Settings']['Side'], team='A', position=str(i+1)))
                   for i,f in enumerate(fixtures)]
        ais = [dict(color='3',country='2',team='B',position='3',slot='士官：初出茅庐'),
               dict(color='4',country='3',team='B',position='4',slot='中等：久经沙场')]
        outputs = build_spawn_ini_contents(players, ais, colors, colors,
                    {'map_maxplayers':4}, game_id=1710130, seed=2035862825)
        for fixture in fixtures:
            actual = parse(outputs[fixture['Settings']['Name']])
            for section in ('HouseCountries','HouseColors','HouseHandicaps',
                            'SpawnLocations','Multi1_Alliances','Multi2_Alliances',
                            'Multi3_Alliances','Multi4_Alliances'):
                self.assertEqual(dict(actual[section]), dict(fixture[section]), section)
            self.assertEqual(actual['Settings']['PlayerCount'], fixture['Settings']['PlayerCount'])


if __name__ == '__main__':
    unittest.main()
