import struct
import unittest
from decode_crc_mismatch_ring import decode, encode


def fixture(capacity=8, count=3, sequence=3):
    roff = 76
    data = bytearray(roff + capacity * 32)
    struct.pack_into('<8s6I32s', data, 0, b'WAWCRNG\0', 1, capacity, 32, 64, roff, len(data), bytes(32))
    struct.pack_into('<III', data, 64, sequence & (capacity - 1), sequence, count)
    for i in range(count):
        seq = sequence - count + 1 + i
        slot = (sequence - count + i) & (capacity - 1)
        aux = 3 | (28 << 8) | (4 << 16)
        struct.pack_into('<8I', data, roff + slot * 32, seq, 100+i, 7, 1, 2, 0x8B4204, 0x1000+i, aux)
    return data


class CrcDecodeTests(unittest.TestCase):
    def test_encode_decode_roundtrip_and_wrap(self):
        rows = [dict(frame=100+i, local_crc=i, remote_crc=i+1,
                     event_address='0x8b4204', event_frame=0xFFFFFFF0+i,
                     sender=2, event_type=28, delay=20) for i in range(10)]
        decoded = decode(encode(rows, capacity=4, source=b'x'*32, sequence=0x10000000))
        self.assertEqual(decoded['retained'], 4)
        self.assertEqual(decoded['source_exe_sha256'], ('78'*32))
        self.assertEqual([row['frame'] for row in decoded['records']], [106,107,108,109])
        self.assertEqual(decoded['records'][-1]['source_frame'], (0xFFFFFFF9-20) & 0xffffffff)

    def test_fields_and_source_frame(self):
        rows = decode(fixture())['records']
        self.assertEqual(rows[0]['source_frame'], 0x1000 - 4)
        self.assertEqual(rows[0]['sender'], 3)
        self.assertEqual(rows[-1]['event_type'], 28)

    def test_bad_kind_and_truncation(self):
        data = fixture()
        struct.pack_into('<I', data, 76 + 8, 1)
        with self.assertRaises(ValueError): decode(data)
        with self.assertRaises(ValueError): decode(data[:-1])


if __name__ == '__main__': unittest.main()
