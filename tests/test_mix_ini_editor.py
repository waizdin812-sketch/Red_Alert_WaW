from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.mix_ini_editor import decode_ini_bytes, list_ini_entries


class FakeEntry:
    def __init__(self, name, data):
        self.hash = name
        self.data = data


class FakeMix:
    entries = [FakeEntry(1, b"[A]\n"), FakeEntry(2, b"sound.mix")]

    @staticmethod
    def read(entry):
        return entry.data


def test_mix_ini_list_contains_only_named_ini_files():
    assert list_ini_entries(FakeMix(), {1: "rulesmd.ini", 2: "sound.mix"}) == [
        ("rulesmd.ini", FakeMix.entries[0])
    ]


def test_ini_bytes_decode_utf8_and_legacy_chinese():
    assert decode_ini_bytes("[常规]".encode("gbk")) == "[常规]"
    assert decode_ini_bytes(b"[General]\nName=Test") == "[General]\nName=Test"
