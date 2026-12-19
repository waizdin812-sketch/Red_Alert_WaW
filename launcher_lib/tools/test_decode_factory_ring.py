"""Data-format checks including wrap ordering and failed/partial dump rejection."""
import struct
import unittest

from decode_factory_ring import decode


def fixture(capacity, count, sequence=None):
    sequence = count if sequence is None else sequence
    retained = min(count, capacity)
    nxt = sequence & (capacity - 1)
    roff = 80
    total = roff + capacity * 32
    data = bytearray(total)
    data[:64] = struct.pack('<8s6I32s', b'WAWFRNG\0', 1, capacity, 32, 64, roff, total, bytes(32))
    struct.pack_into('<III', data, 64, nxt, sequence, retained)
    for i in range(retained):
        seq = (sequence - retained + 1 + i) & 0xFFFFFFFF
        slot = (nxt - retained + i) & (capacity - 1)
        struct.pack_into('<8I', data, roff + slot * 32, seq, i, 1, 123, 0, i, 456, 0)
    return data


class DecoderTests(unittest.TestCase):
    def test_unimplemented_crc_schema_rejected(self):
        data = fixture(8, 1)
        struct.pack_into('<I', data, 88, 7)
        with self.assertRaises(ValueError): decode(data)

    def test_observed_lifetimes_require_constructor(self):
        data = fixture(8, 7)
        for index, kind in enumerate((2, 6, 3, 4, 2, 6, 3)):
            struct.pack_into('<I', data, 80 + index * 32 + 8, kind)
        rows = decode(data)['records']
        self.assertIsNone(rows[0]['observed_lifetime'])
        self.assertEqual(rows[1]['observed_lifetime'], rows[4]['observed_lifetime'])
        self.assertTrue(rows[4]['destructor_entry_seen'])
        self.assertNotEqual(rows[4]['observed_lifetime'], rows[5]['observed_lifetime'])
        self.assertFalse(rows[6]['destructor_entry_seen'])

    def test_selftest_requires_explicit_opt_in(self):
        data = fixture(8, 3)
        data[:8] = b'WAWFTST\0'
        with self.assertRaises(ValueError): decode(data)
        self.assertTrue(decode(data, allow_selftest=True)['selftest'])

    def test_empty_partial_full_and_wrapped(self):
        for capacity, count, seq in ((8, 0, 0), (8, 3, 3), (8, 8, 8),
                                     (8, 29, 29), (8, 10, 2), (8, 8, 0)):
            with self.subTest(capacity=capacity, count=count, sequence=seq):
                result = decode(fixture(capacity, count, seq))
                n = min(count, capacity)
                self.assertEqual([r['sequence'] for r in result['records']],
                    [(seq - n + 1 + i) & 0xFFFFFFFF for i in range(n)])

    def test_truncated_or_extended_rejected(self):
        data = fixture(8, 3)
        for length in (0, 63, 64, 79, len(data) - 1):
            with self.subTest(length=length), self.assertRaises(ValueError):
                decode(data[:length])
        with self.assertRaises(ValueError): decode(data + b'x')

    def test_layout_and_runtime_corruption_rejected(self):
        for offset, value in ((8, 2), (12, 3), (16, 16), (20, 0),
                              (24, 64), (28, 1), (64, 9), (68, 19), (72, 9),
                              (80, 99)):
            with self.subTest(offset=offset, value=value):
                data = fixture(8, 3)
                struct.pack_into('<I', data, offset, value)
                with self.assertRaises(ValueError): decode(data)


if __name__ == '__main__':
    unittest.main()
