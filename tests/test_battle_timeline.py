import unittest

from launcher_lib.ui.battle_timeline import _aggregate_timeline_events, build_timeline_model


def _unit(name, instances):
    return {
        'name': name,
        'all_keys': instances,
    }


class BattleTimelineModelTests(unittest.TestCase):
    def test_events_with_shared_icon_are_grouped(self):
        events = [
            {'kind': 'build', 'time': 60, 'icon_id': 'ggi', 'label': 'GGI'},
            {'kind': 'build', 'time': 60, 'icon_id': 'ggi1', 'label': 'GGI1'},
            {'kind': 'build', 'time': 60, 'icon_id': 'ggi2', 'label': 'GGI2'},
        ]
        grouped = _aggregate_timeline_events(
            events,
            0,
            600,
            icon_key_fn=lambda icon_id: 'shared-cameo',
        )

        self.assertEqual(1, len(grouped))
        self.assertEqual(3, grouped[0]['count'])

    def test_builds_events_economy_and_score(self):
        data = {
            'start_time': 100,
            'end_time': 1000,
            'money_trend': [[100, 10000], [400, 7500]],
            'score_trend': [[100, 0], [700, 1200]],
            'vehicle': {
                'mtnk': _unit('中型坦克', {
                    'a': {'health_trend': [[100, 400]], 'kill_trend': [[100, 0]]},
                    'b': {'health_trend': [[400, 400]], 'kill_trend': [[400, 0]]},
                }),
            },
            'infantry': {},
            'aircraft': {},
            'building': {},
            'kill_events': [{
                'time': 700,
                'attacker_id': 'mtnk',
                'attacker_name': '中型坦克',
                'victim_id': 'e1',
                'victim_name': '动员兵',
                'kill_value': 100,
            }],
            'player_records': {
                'me': {'is_current_player_controlled': True, 'player_name': 'CC'},
            },
            'gameover_player_info': {'CC': {'score': 1500}},
        }

        model = build_timeline_model(data)

        self.assertEqual((100.0, 10000.0), model['money'][0])
        self.assertEqual((1000.0, 1500.0), model['score'][-1])
        self.assertTrue(any(event['label'].startswith('初始：') for event in model['events']))
        self.assertTrue(any(event['label'] == '中型坦克' for event in model['events']))
        kill = next(event for event in model['events'] if event['kind'] == 'kill')
        self.assertEqual('e1', kill['icon_id'])
        self.assertIn('动员兵', kill['label'])
        self.assertIn('$100', kill['tooltip'])

    def test_old_kill_trend_degrades_without_victim_name(self):
        data = {
            'start_time': 100,
            'end_time': 500,
            'money_trend': [],
            'vehicle': {
                'mtnk': _unit('中型坦克', {
                    'a': {
                        'health_trend': [[100, 400]],
                        'kill_trend': [[100, 0], [300, 500]],
                    },
                }),
            },
            'infantry': {},
            'aircraft': {},
            'building': {},
        }

        model = build_timeline_model(data)
        kill = next(event for event in model['events'] if event['kind'] == 'kill')

        self.assertEqual('击杀 +$500', kill['label'])
        self.assertEqual('', kill['icon_id'])
        self.assertIn('旧战绩未记录', kill['tooltip'])

    def test_exact_kill_never_falls_back_to_attacker_icon(self):
        data = {
            'start_time': 100,
            'end_time': 500,
            'money_trend': [],
            'vehicle': {},
            'infantry': {},
            'aircraft': {},
            'building': {},
            'kill_events': [{
                'time': 300,
                'attacker_id': 'mtnk',
                'attacker_name': '中型坦克',
                'victim_id': '',
                'victim_name': '未知单位',
                'kill_value': 100,
            }],
        }

        model = build_timeline_model(data)
        kill = next(event for event in model['events'] if event['kind'] == 'kill')

        self.assertEqual('', kill['icon_id'])

    def test_slim_record_has_no_timeline(self):
        self.assertIsNone(build_timeline_model({'_is_slim': True}))


if __name__ == '__main__':
    unittest.main()
