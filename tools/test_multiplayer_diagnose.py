"""Tests for recoverable game-attachment errors."""

import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import multiplayer_diagnose as diagnose


class WatchAttachTests(unittest.TestCase):
    def setUp(self):
        self.args = SimpleNamespace(seconds=1, interval=0.01, exe="gamemd.exe")
        self.reader = Mock()
        self.reader.handle = None
        self.reader.entries.side_effect = self.entries
        self.events = []
        self.error = OSError("access denied")
        self.error.winerror = 5
        self.module_calls = 0

    def entries(self, pid=None):
        if pid is None:
            return [SimpleNamespace(pid=123, name="gamemd.exe")]
        self.module_calls += 1
        if self.module_calls == 1:
            raise self.error
        return []

    def emit(self, event, **fields):
        self.events.append((event, fields))

    def test_access_denied_is_logged_and_retried(self):
        with (patch.object(diagnose.sys, "platform", "win32"),
              patch.object(diagnose, "WindowsReader", return_value=self.reader),
              patch.object(diagnose.time, "monotonic", side_effect=[0, 0, 0, 2]),
              patch.object(diagnose.time, "sleep")):
            diagnose.watch(self.args, self.emit)

        self.assertEqual(self.module_calls, 2)
        self.assertEqual([name for name, _ in self.events], ["attach_retry", "timeout"])
        self.assertEqual(self.events[0][1]["winerror"], 5)
        self.assertIn("管理员", self.events[0][1]["hint"])

    def test_unknown_snapshot_error_is_not_hidden(self):
        self.error.winerror = 12345
        with (patch.object(diagnose.sys, "platform", "win32"),
              patch.object(diagnose, "WindowsReader", return_value=self.reader),
              patch.object(diagnose.time, "monotonic", side_effect=[0, 0])):
            with self.assertRaises(OSError):
                diagnose.watch(self.args, self.emit)
        self.assertEqual(self.events, [])


if __name__ == "__main__":
    unittest.main()