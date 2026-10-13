from pathlib import Path
import sys
import hashlib
import struct

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.mix_ini_editor import (
    decode_ini_bytes, encode_ini_text, list_ini_entries, save_mix_entry,
)
from launcher_lib.utils.basereader import MixReader
from launcher_lib.utils.mix.crypto import BlowfishWW, get_blowfish_key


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


def make_mix(flags):
    payloads = [b"[General]\r\nValue=1\r\n", bytes(range(256)), b"name database"]
    body = b"".join(payloads)
    header = struct.pack("<HI", len(payloads), len(body))
    offset = 0
    for key, payload in enumerate(payloads, 1):
        header += struct.pack("<III", key, offset, len(payload))
        offset += len(payload)
    prefix = b"" if flags is None else struct.pack("<HH", 0, flags)
    if flags is not None and flags & 2:
        key_source = bytes(range(80))
        cipher = BlowfishWW(get_blowfish_key(key_source))
        header += b"\0" * (-len(header) % 8)
        header = cipher.encipher(header)
        prefix += key_source
    checksum = hashlib.sha1(body).digest() if flags is not None and flags & 1 else b""
    return prefix + header + body + checksum


@pytest.mark.parametrize("flags", [None, 0, 1, 2, 3])
def test_save_mix_replaces_only_selected_entry_and_can_save_again(tmp_path, flags):
    path = tmp_path / "test.mix"
    path.write_bytes(make_mix(flags))
    reader = MixReader(path.read_bytes())
    for payload in (b"[General]\r\nValue=123456789\r\n", b"", b"[A]\n"):
        reader = save_mix_entry(path, reader, reader.entries[0], payload)
        reopened = MixReader(path.read_bytes())
        assert [entry.hash for entry in reopened.entries] == [1, 2, 3]
        assert [reopened.read(entry) for entry in reopened.entries] == [
            payload, bytes(range(256)), b"name database",
        ]
        if flags is not None:
            assert path.read_bytes()[:4] == struct.pack("<HH", 0, flags)
        if flags is not None and flags & 1:
            assert path.read_bytes()[-20:] == hashlib.sha1(
                payload + bytes(range(256)) + b"name database"
            ).digest()
    assert list(tmp_path.iterdir()) == [path]


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "gbk"])
def test_save_ini_preserves_encoding_and_windows_newlines(encoding):
    original = "[常规]\r\n值=1\r\n".encode(encoding)
    assert encode_ini_text("[常规]\n值=22\n", original) == "[常规]\r\n值=22\r\n".encode(encoding)
    assert encode_ini_text("[常规]\n值=1\n", original) == original


def test_save_ini_rejects_unrepresentable_characters():
    with pytest.raises(UnicodeEncodeError):
        encode_ini_text("[常规]\n值=😀\n", "[常规]\r\n值=1\r\n".encode("gbk"))


def test_save_mix_rejects_external_changes(tmp_path):
    path = tmp_path / "test.mix"
    reader = MixReader(make_mix(0))
    path.write_bytes(b"external change")
    with pytest.raises(ValueError, match="其他程序"):
        save_mix_entry(path, reader, reader.entries[0], b"changed")
    assert path.read_bytes() == b"external change"
    assert list(tmp_path.iterdir()) == [path]


def test_save_mix_replace_failure_keeps_original(tmp_path, monkeypatch):
    path = tmp_path / "test.mix"
    original = make_mix(0)
    path.write_bytes(original)
    reader = MixReader(original)

    def fail_replace(*args):
        raise PermissionError("locked")

    monkeypatch.setattr("tools.mix_ini_editor.os.replace", fail_replace)
    with pytest.raises(PermissionError):
        save_mix_entry(path, reader, reader.entries[0], b"changed")
    assert path.read_bytes() == original
    assert list(tmp_path.iterdir()) == [path]
