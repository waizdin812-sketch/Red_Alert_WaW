"""Resource packing regression checks; no installed game files are modified."""
import struct
import unittest
from tools.install_infantry_shield_resources import set_keys, pack_members
from launcher_lib.utils.basereader import MixReader

class ShieldResourcesTest(unittest.TestCase):
    def test_shield_patch_defaults_disabled_without_ini_opt_in(self):
        from pathlib import Path
        source = (Path(__file__).resolve().parents[1] / "launcher_lib/core/patch/infantry_shield.c").read_text(encoding="utf-8")
        installer = (Path(__file__).resolve().parents[1] / "tools/install_infantry_shield_resources.py").read_text(encoding="utf-8")
        self.assertIn('read_int(t,"InfantryShield.Enabled",0)', source)
        self.assertIn('"InfantryShield.Enabled":0', installer)

    def test_section_with_trailing_comment(self):
        raw = b"[General] ; settings\nKeep=7\n[JumpjetControls] ; defaults\nSpeed=4\n"
        result = set_keys(raw, "General", {"InfantryShield.Capacity": 160})
        self.assertLess(result.index(b"InfantryShield.Capacity"), result.index(b"[JumpjetControls]"))

    def test_keys_are_idempotent(self):
        raw = b"[General]\r\nKeep=7\r\nInfantryShield.Capacity=5\r\n[Other]\r\nValue=9\r\n"
        values = {"InfantryShield.Capacity": 160}
        result = set_keys(raw, "General", values)
        self.assertEqual(result, set_keys(result, "General", values))
        self.assertIn(b"Keep=7", result)
        self.assertIn(b"Value=9", result)
        self.assertEqual(result.count(b"InfantryShield.Capacity="), 1)

    def test_mix_preserves_unrelated_members(self):
        empty = bytes(4) + struct.pack("<HI", 0, 0)
        original = pack_members(empty, {"rulesmd.ini": b"old", "other.bin": b"keep"})
        result = pack_members(original, {"rulesmd.ini": b"new", "WAWSHLD.shp": b"sprite"})
        reader = MixReader(result)
        ids = [entry.hash for entry in reader.entries]
        self.assertEqual(ids, sorted(ids, key=lambda v: v if v < 0x80000000 else v - 0x100000000))
        self.assertEqual(reader.extract_raw("other.bin"), b"keep")
        self.assertEqual(reader.extract_raw("rulesmd.ini"), b"new")
        self.assertEqual(reader.extract_raw("WAWSHLD.shp"), b"sprite")
        self.assertEqual(result, pack_members(result, {"WAWSHLD.shp": b"sprite"}))

if __name__ == "__main__":
    unittest.main()
