import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from launcher_lib.core.music_mixin import MusicMixin


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless((ROOT / 'music.mix').exists(), 'music.mix is not available')
class MusicMixTests(unittest.TestCase):
    def test_music_mix_is_extracted_as_mp3_and_reused(self):
        with tempfile.TemporaryDirectory() as temporary_dir:
            player = SimpleNamespace(
                realpath=str(ROOT),
                paths=SimpleNamespace(temp_dir=temporary_dir),
            )
            files = MusicMixin._discover_today_music_files(player)
            self.assertEqual(len(files), 32)
            self.assertTrue(all(Path(path).suffix == '.mp3' for path in files))
            self.assertTrue(all(
                (Path(path).read_bytes()[0] == 0xff
                 and Path(path).read_bytes()[1] & 0xe0 == 0xe0)
                for path in files))
            self.assertEqual(files, MusicMixin._discover_today_music_files(player))

