import struct
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from tools.list_music_mix import list_entries


class ListMusicMixTests(unittest.TestCase):
    def test_lists_all_entries_and_marks_mp3_payloads(self):
        first = b"\xff\xfb" + b"mp3"
        second = b"ini"
        header = struct.pack("<HI", 2, len(first) + len(second))
        index = b"".join(
            struct.pack("<III", hash_value, offset, len(payload))
            for hash_value, offset, payload in (
                (0x12345678, 0, first),
                (0x9ABCDEF0, len(first), second),
            )
        )
        with tempfile.TemporaryDirectory() as directory:
            mix_path = Path(directory) / "music.mix"
            mix_path.write_bytes(header + index + first + second)
            output = StringIO()
            with redirect_stdout(output):
                count = list_entries(mix_path)

        self.assertEqual(count, 2)
        self.assertIn("entries: 2", output.getvalue())
        self.assertIn("1\t<unknown>\t12345678\t30\t5\tmp3", output.getvalue())
        self.assertIn("2\t<unknown>\t9ABCDEF0\t35\t3\tbinary", output.getvalue())


if __name__ == "__main__":
    unittest.main()
