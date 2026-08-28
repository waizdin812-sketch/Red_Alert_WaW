import unittest

from launcher_lib.core.helpers import (
    adapter_has_ipv4,
    nssm_set_app_parameters_command,
    select_available_virtual_adapter,
)


class N2NAdapterBindingTests(unittest.TestCase):
    def test_requires_the_selected_adapter_to_own_the_exact_virtual_ip(self):
        adapters = {
            'TAP-yy': {'ip': '10.140.162.11'},
            'TAP-CC': {'ip': '10.140.162.12'},
        }

        self.assertTrue(adapter_has_ipv4('TAP-yy', '10.140.162.11', adapters))
        self.assertFalse(adapter_has_ipv4('TAP-yy', '10.140.162.12', adapters))

    def test_selects_an_unused_ngnclient_adapter(self):
        adapters = {
            '本地连接': {
                'name': 'TAP-Windows Adapter V9',
                'ip': '10.128.22.178',
            },
            '以太网 4': {'name': 'NGNClient Adapter'},
            'WLAN': {
                'name': 'Intel(R) Wi-Fi 6E AX211 160MHz',
                'ip': '192.168.71.67',
            },
        }

        selected, candidates, occupied = select_available_virtual_adapter(adapters)

        self.assertEqual(selected, '以太网 4')
        self.assertEqual(candidates, ['以太网 4'])
        self.assertEqual(occupied, ['本地连接'])

    def test_prioritizes_tap_then_tun_before_ngnclient(self):
        adapters = {
            '以太网 4': {'name': 'NGNClient Adapter'},
            'TUN-1': {'name': 'TUN Adapter'},
            'TAP-2': {'name': 'TAP-Windows Adapter V9'},
        }

        selected, candidates, occupied = select_available_virtual_adapter(adapters)

        self.assertEqual(selected, 'TAP-2')
        self.assertEqual(candidates, ['TAP-2', 'TUN-1', '以太网 4'])
        self.assertEqual(occupied, [])

    def test_preserves_a_device_name_with_spaces_for_nssm(self):
        parameters = '-c SJZHBCM1 -d "以太网 4" -x 1'

        command = nssm_set_app_parameters_command('WAW2', parameters)

        self.assertEqual(
            command,
            ['nssm', 'set', 'WAW2', 'AppParameters', parameters],
        )


if __name__ == '__main__':
    unittest.main()
