import io
import unittest
import wave
from pathlib import Path

from PIL import Image

from launcher_lib.utils.basereader import MixReader
from launcher_lib.utils.mix_resources import (
    MixAudioLibrary,
    get_achievement_rewards_background_path,
    get_custom_match_lobby_background_path,
    get_database_background_path,
    get_global_data_background_path,
    get_mix_image_path,
    get_multiplayer_room_background_path,
    get_record_system_background_path,
    get_record_system_commander_background_path,
)
from launcher_lib.core.config import (
    MIX_CUSTOM_MATCH_LOBBY_BACKGROUND_CROP_TOP,
    MIX_MULTIPLAYER_ROOM_BACKGROUND_CROP_TOP,
)


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless((ROOT / 'langmd.mix').exists(), 'langmd.mix is not available')
class MixAudioLibraryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        mix_lang = MixReader((ROOT / 'langmd.mix').read_bytes())
        cls.library = MixAudioLibrary(mix_lang)

    @staticmethod
    def _read_wav(data):
        with wave.open(io.BytesIO(data), 'rb') as wav_file:
            metadata = (
                wav_file.getnchannels(),
                wav_file.getsampwidth(),
                wav_file.getframerate(),
                wav_file.getnframes(),
            )
            return metadata, wav_file.readframes(wav_file.getnframes())

    def test_existing_ui_sounds_decode_exactly(self):
        loose_names = {
            'uacbopen': 'dropdown.wav',
            'utab': 'utab.wav',
            'umenucl1': 'umenucl1.wav',
            'umenscol': 'umenscol.wav',
        }
        for name, loose_name in loose_names.items():
            with self.subTest(name=name):
                generated = self._read_wav(self.library.wav_bytes(name))
                loose_path = ROOT / 'src' / 'music' / 'sound' / loose_name
                if not loose_path.exists():
                    self.skipTest(f'loose sound file is not available: {loose_path.name}')
                with wave.open(str(loose_path), 'rb') as wav_file:
                    existing_metadata = (
                        wav_file.getnchannels(),
                        wav_file.getsampwidth(),
                        wav_file.getframerate(),
                        wav_file.getnframes(),
                    )
                    existing_pcm = wav_file.readframes(wav_file.getnframes())
                self.assertEqual(generated, (existing_metadata, existing_pcm))

    def test_uacbopen_is_standard_mono_wav(self):
        metadata, pcm = self._read_wav(self.library.wav_bytes('uacbopen'))
        self.assertEqual(metadata, (1, 2, 22050, 2963))
        self.assertEqual(len(pcm), 5926)

    def test_decoded_wav_is_cached(self):
        self.assertIs(
            self.library.wav_bytes('uacbopen'),
            self.library.wav_bytes('uacbopen'),
        )


@unittest.skipUnless((ROOT / 'ra2md.mix').exists(), 'ra2md.mix is not available')
class MixImageResourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ra2md_mix = MixReader((ROOT / 'ra2md.mix').read_bytes())
        cls.local_mix = ra2md_mix.findmix('localmd.mix')

    def test_dnarrowr_pcx_converts_to_png(self):
        self.assertIsNotNone(self.local_mix)
        image_path = get_mix_image_path(self.local_mix, 'dnarrowr.pcx')
        self.assertIsNotNone(image_path)
        self.assertTrue(Path(image_path).is_file())
        with Image.open(image_path) as image:
            self.assertEqual(image.format, 'PNG')
            self.assertEqual(image.size, (18, 22))

    def test_skirmish_control_images_convert_to_png(self):
        expected_sizes = {
            'cce_i.pcx': (18, 18),
            'cue_i.pcx': (18, 18),
            'trakgrip.pcx': (12, 22),
            'trofnew.pcx': (48, 22),
        }
        for resource_name, expected_size in expected_sizes.items():
            with self.subTest(resource_name=resource_name):
                image_path = get_mix_image_path(self.local_mix, resource_name)
                self.assertIsNotNone(image_path)
                with Image.open(image_path) as image:
                    self.assertEqual(image.format, 'PNG')
                    self.assertEqual(image.size, expected_size)


@unittest.skipUnless(
    (ROOT / 'ra2.mix').exists() and (ROOT / 'ra2md.mix').exists(),
    'ra2.mix and ra2md.mix are not available')
class MixShpResourceTests(unittest.TestCase):
    def test_custom_match_lobby_background_converts_to_png(self):
        image_path = get_custom_match_lobby_background_path()
        self.assertIsNotNone(image_path)
        with Image.open(image_path) as image:
            self.assertEqual(image.format, 'PNG')
            self.assertEqual(image.size, (632, 568 - MIX_CUSTOM_MATCH_LOBBY_BACKGROUND_CROP_TOP))

    def test_additional_menu_backgrounds_convert_to_png(self):
        backgrounds = (
            (get_multiplayer_room_background_path,
             (632, 568 - MIX_MULTIPLAYER_ROOM_BACKGROUND_CROP_TOP)),
            (get_record_system_background_path, (632, 568)),
            (get_record_system_commander_background_path, (632, 568)),
            (get_achievement_rewards_background_path, (632, 568)),
            (get_database_background_path, (632, 568)),
            (get_global_data_background_path, (632, 568)),
        )
        for background_loader, expected_size in backgrounds:
            with self.subTest(background_loader=background_loader.__name__):
                image_path = background_loader()
                self.assertIsNotNone(image_path)
                with Image.open(image_path) as image:
                    self.assertEqual(image.format, 'PNG')
                    self.assertEqual(image.size, expected_size)


if __name__ == '__main__':
    unittest.main()
