import io
import unittest
import wave
from pathlib import Path

from launcher_lib.utils.basereader import MixReader
from launcher_lib.utils.mix_resources import MixAudioLibrary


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
                with wave.open(str(ROOT / 'src' / 'music' / 'sound' / loose_name), 'rb') as wav_file:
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


if __name__ == '__main__':
    unittest.main()
