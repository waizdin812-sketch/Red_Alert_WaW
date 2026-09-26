"""File-level installation tests on disposable copies of the real NPSE image.

No game launch. Run: conda run -n waw2 python -B tests/np2/test_ini_installer.py
"""
from pathlib import Path
import os
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch as mock_patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import pefile
from launcher_lib.core.patch import fix_rng, ini_auto_loading as patch
from launcher_lib.core.patch.patch_exe import PatchExe


class Config:
    def __init__(self, names):
        self.values = {'patch_list': names}
        self.saved = False

    def get(self, key, default=None): return self.values.get(key, default)
    def set(self, key, value): self.values[key] = value
    def save_if_dirty(self): self.saved = True


class InstallerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = (Path(__file__).resolve().parents[2] / 'gamemd_359.exe').read_bytes()

    def setUp(self):
        fd, self.path = tempfile.mkstemp(prefix='autoload-test-', suffix='.bin',
                                         dir=Path(__file__).parent)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(self.original)

    def tearDown(self):
        Path(self.path).unlink()

    def test_install_idempotence_and_checksum(self):
        self.assertFalse(patch.is_applied(self.path))
        self.assertEqual(patch.apply(self.path)['patches_applied'], 1)
        self.assertTrue(patch.is_applied(self.path))
        first = Path(self.path).read_bytes()
        pe = pefile.PE(data=first)
        self.assertEqual(pe.OPTIONAL_HEADER.CheckSum, pe.generate_checksum())
        self.assertEqual(pe.FILE_HEADER.NumberOfSections,
                         pefile.PE(data=self.original).FILE_HEADER.NumberOfSections + 1)
        layout = patch._layout(self.original)
        allowed = set()
        for offset, length in ((layout[0]+6, 2), (layout[5], 4), (layout[0]+24+64, 4),
                               (layout[2]+layout[1]*40, 40),
                               (patch._off(self.original, patch.HOOK_VA), 5)):
            allowed.update(range(offset, offset+length))
        self.assertTrue(all(a == b or i in allowed
                            for i, (a, b) in enumerate(zip(self.original, first))))
        self.assertEqual(patch.apply(self.path)['patches_applied'], 0)
        self.assertEqual(Path(self.path).read_bytes(), first)

    def test_dispatcher_optional_and_composition(self):
        for names in ([], ['ini_auto_loading'], ['fix_rng', 'ini_auto_loading'],
                      ['ini_auto_loading', 'fix_rng']):
            with self.subTest(names=names):
                Path(self.path).write_bytes(self.original)
                cfg = Config(names)
                self.assertTrue(PatchExe(self.path, cfg).ensure())
                self.assertTrue(cfg.saved)
                self.assertEqual(patch.is_applied(self.path), 'ini_auto_loading' in names)
                self.assertEqual(fix_rng.is_applied(self.path), 'fix_rng' in names)
                if not names:
                    self.assertEqual(Path(self.path).read_bytes(), self.original)

    def test_reject_corruption_without_changing_source(self):
        layout = patch._layout(self.original)
        pe, n, table, _, _, _, sections = layout
        cases = {}
        def changed(name, offset, value):
            data = bytearray(self.original)
            data[offset:offset+len(value)] = value
            cases[name] = bytes(data)
        changed('wrong hook', patch._off(self.original, patch.HOOK_VA), b'\x90')
        changed('wrong timestamp', pe+8, b'\0'*4)
        changed('native function changed', patch._off(self.original, 0x4CA1A0), b'\x90')
        changed('wrong architecture', pe+4, b'\x64\x86')
        changed('invalid alignment', pe+24+32, struct.pack('<I', 3))
        changed('occupied header slot', table+n*40, b'occupied')
        changed('raw overlap', sections[1][5]+20, struct.pack('<I', sections[0][4]))
        changed('virtual overlap', sections[1][5]+12, struct.pack('<I', sections[0][2]))
        cases['overlay'] = self.original + b'overlay'
        cases['truncated section'] = self.original[:-1]
        cases['truncated header'] = self.original[:70]
        for name, data in cases.items():
            with self.subTest(name=name):
                Path(self.path).write_bytes(data)
                self.assertFalse(patch.apply(self.path)['success'])
                self.assertEqual(Path(self.path).read_bytes(), data)

    def test_damaged_payload_not_detected_or_overwritten(self):
        self.assertTrue(patch.apply(self.path)['success'])
        data = bytearray(Path(self.path).read_bytes())
        section = patch._layout(data)[6][-1]
        data[section[4]+10] ^= 1
        Path(self.path).write_bytes(data)
        self.assertFalse(patch.is_applied(self.path))
        self.assertFalse(patch.apply(self.path)['success'])
        self.assertEqual(Path(self.path).read_bytes(), data)

    def test_failed_replace_keeps_source_and_cleans_own_temporary(self):
        directory = Path(self.path).parent
        before = set(directory.glob('.autoload-*.tmp'))
        with mock_patch.object(patch.os, 'replace', side_effect=OSError('injected replace failure')):
            self.assertFalse(patch.apply(self.path)['success'])
        self.assertEqual(Path(self.path).read_bytes(), self.original)
        self.assertEqual(set(directory.glob('.autoload-*.tmp')), before)


if __name__ == '__main__':
    unittest.main()
