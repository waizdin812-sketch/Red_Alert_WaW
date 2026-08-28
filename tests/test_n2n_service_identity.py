import unittest

from launcher_lib.core.n2n_service_identity import service_instance_suffix


class N2NServiceIdentityTests(unittest.TestCase):
    def test_same_install_directory_has_stable_suffix(self):
        self.assertEqual(
            service_instance_suffix(r'C:\Games\WAW-A'),
            service_instance_suffix(r'C:\Games\WAW-A'),
        )

    def test_different_install_directories_have_distinct_suffixes(self):
        self.assertNotEqual(
            service_instance_suffix(r'C:\Games\WAW-A'),
            service_instance_suffix(r'C:\Games\WAW-B'),
        )

    def test_suffix_is_safe_for_windows_service_names(self):
        suffix = service_instance_suffix(r'C:\Games\WAW A')
        self.assertRegex(suffix, r'^[0-9a-f]{10}$')


if __name__ == '__main__':
    unittest.main()
