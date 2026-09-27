import struct
import unittest

from launcher_lib.utils.mix.names import (
    filename_to_key,
    parse_global_mix_database,
    parse_local_mix_database,
)


class MixNameDatabaseTests(unittest.TestCase):
    def test_parse_local_mix_database_returns_hash_to_name_map(self):
        names = ['联合王国.mp3', 'local mix database.dat']
        body = b''.join(name.encode('gbk') + b'\0' for name in names)
        header = (
            b"XCC by Olaf van der Spek\x1a\x04\x17\x27\x10\x19\x80\x00"
            + struct.pack('<III', 44 + 8 + len(body), 0, 0)
            + struct.pack('<II', 5, len(names))
        )
        parsed = parse_local_mix_database(header + body)
        self.assertEqual(parsed[filename_to_key('联合王国.mp3')], '联合王国.mp3')
        self.assertEqual(parsed[filename_to_key('local mix database.dat')], 'local mix database.dat')

    def test_parse_local_mix_database_accepts_original_ra_game_id(self):
        name = 'track.mp3'
        body = name.encode('gbk') + b'\0'
        header = (
            b"XCC by Olaf van der Spek\x1a\x04\x17\x27\x10\x19\x80\x00"
            + struct.pack('<III', 44 + 8 + len(body), 0, 0)
            + struct.pack('<II', 2, 1)
        )
        parsed = parse_local_mix_database(header + body)
        self.assertEqual(parsed[filename_to_key(name)], name)

    def test_parse_global_mix_database_returns_ra2_names(self):
        sections = [[], [], [], [('诺曼诺夫国际.mp3', 'track')]]
        data = bytearray()
        for section in sections:
            data += struct.pack('<I', len(section))
            for name, description in section:
                data += name.encode('gbk') + b'\0'
                data += description.encode('gbk') + b'\0'
        parsed = parse_global_mix_database(bytes(data))
        self.assertEqual(parsed[filename_to_key('诺曼诺夫国际.mp3')], '诺曼诺夫国际.mp3')


if __name__ == '__main__':
    unittest.main()
