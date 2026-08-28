import unittest

from launcher_lib.core.helpers import adapter_has_ipv4


class N2NAdapterBindingTests(unittest.TestCase):
    def test_requires_the_selected_adapter_to_own_the_exact_virtual_ip(self):
        adapters = {
            'TAP-yy': {'ip': '10.140.162.11'},
            'TAP-CC': {'ip': '10.140.162.12'},
        }

        self.assertTrue(adapter_has_ipv4('TAP-yy', '10.140.162.11', adapters))
        self.assertFalse(adapter_has_ipv4('TAP-yy', '10.140.162.12', adapters))


if __name__ == '__main__':
    unittest.main()
