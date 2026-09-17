import io
import struct
import wave

from launcher_lib.utils.basereader import MixReader
from launcher_lib.utils.mix_resources import AudioIndexEntry, MixAudioLibrary
from launcher_lib.utils.tech_tree_audio import GameAudioLibrary
from launcher_lib.ui.tech_tree_media import unit_sound_references, unit_sounds


def make_mix(files):
    entries, body = [], bytearray()
    for name, data in files.items():
        entries.append(struct.pack('<III', MixReader.filename_to_key(None, name), len(body), len(data)))
        body.extend(data)
    return struct.pack('<HI', len(entries), len(body)) + b''.join(entries) + body


def make_bank(name, pcm):
    index = struct.pack('<4sII', b'GABA', 2, 1)
    index += name.encode().ljust(16, b'\0') + struct.pack('<IIIII', 0, len(pcm), 22050, 6, 0)
    return {'audio.idx': index, 'audio.bag': pcm}


def test_audio_lookup_mod_bank_base_nested_wav_and_loose_override(tmp_path):
    base = make_mix(make_bank('select', b'\x01\x00'))
    (tmp_path / 'langmd.mix').write_bytes(make_mix({'audiomd.mix': base}))
    (tmp_path / 'language.mix').write_bytes(make_mix({
        'audio.mix': make_mix(make_bank('original', b'\x04\x00')),
    }))
    (tmp_path / 'expandmd98.mix').write_bytes(make_mix(make_bank('select', b'\x02\x00')))
    wav = MixAudioLibrary._build_wav(b'\x03\x00', 22050, 1, 2)
    (tmp_path / 'expandmd99.mix').write_bytes(make_mix({
        'soundmd.ini': b'[Select]\nSounds=$select #extra\n',
        'sound.mix': make_mix({'extra.wav': wav}),
    }))
    library = GameAudioLibrary(tmp_path)
    assert library.sound_rules['select']['sounds'] == '$select #extra'
    with wave.open(io.BytesIO(library.wav_bytes('SELECT.wav'))) as audio:
        assert audio.readframes(1) == b'\x02\x00'
    assert 'extra' in library
    with wave.open(io.BytesIO(library.wav_bytes('original'))) as audio:
        assert audio.readframes(1) == b'\x04\x00'
    assert library.wav_bytes('extra') == wav
    assert 'absent' not in library
    (tmp_path / 'select.wav').write_bytes(wav)
    library._wav_cache.clear()
    assert library.wav_bytes('select') == wav


def test_unit_sound_references_include_undeploy_crush_and_weapon_reports():
    info = {'voiceselect': 'Select', 'undeploysound': 'Undeploy',
            'crushsound': 'Squish', 'primary': 'Rifle'}
    definitions = {'select': {'sounds': '$one #two.wav one'},
                   'undeploy': {'sounds': 'three'}, 'squish': {'sounds': 'missing'},
                   'shot': {'sounds': 'bang'}}
    rules = {'rifle': {'report': 'Shot'}}
    references = unit_sound_references(info, definitions, rules)
    assert [name for _, name in references] == ['one', 'two', 'three', 'missing', 'bang']
    assert [name for _, name in unit_sounds(info, definitions, {'one', 'three', 'bang'}, rules)] == [
        'one', 'three', 'bang']


def test_stereo_adpcm_preserves_channels_and_block_boundaries():
    block = struct.pack('<hBBhBB', 100, 0, 0, -100, 0, 0) + bytes(8)
    entry = AudioIndexEntry('stereo', 0, len(block) * 2, 22050, 13, len(block))
    pcm, channels, width = MixAudioLibrary._decode_sample(entry, block * 2)
    assert (channels, width) == (2, 2)
    assert struct.unpack('<36h', pcm) == (100, -100) * 18
    padded_entry = AudioIndexEntry('padded', 0, len(block) + 4, 22050, 13, len(block) + 4)
    assert MixAudioLibrary._decode_sample(padded_entry, block + bytes(4))[0] == pcm[:36]
