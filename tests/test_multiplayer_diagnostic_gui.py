"""Pure generation checks for the standalone diagnostic GUI."""

import importlib.util
import struct
from pathlib import Path

import pytest


SPEC = importlib.util.spec_from_file_location(
    "multiplayer_diagnostic_gui",
    Path(__file__).resolve().parents[1] / "tools/multiplayer_diagnostic_gui.py",
)
GUI = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GUI)


MAP = "[Basic]\nName=Diagnostic\n[Waypoints]\n0=1\n1=2\n2=3\n3=4\n"


def prepare_map(tmp_path):
    maps = tmp_path / "maps"
    maps.mkdir()
    (maps / "test.map").write_text(MAP, encoding="utf-8")


def test_host_and_client_share_spawn_order_and_game_id(tmp_path):
    prepare_map(tmp_path)
    host_dir = tmp_path / "host"
    client_dir = tmp_path / "client"
    host_dir.mkdir()
    client_dir.mkdir()
    for target in (host_dir, client_dir):
        (target / "maps").mkdir()
        (target / "maps" / "test.map").write_text(MAP, encoding="utf-8")

    GUI.generate_spawn(host_dir, "Host", "10.0.0.1", "10.0.0.2",
                       "test.map", "0", "1", "1234", "777", True,
                       peer_name="Client")
    GUI.generate_spawn(client_dir, "Client", "10.0.0.2", "10.0.0.1",
                       "test.map", "0", "1", "1234", "777", False,
                       peer_name="Host")
    host = (host_dir / "spawn.ini").read_text(encoding="utf-8")
    client = (client_dir / "spawn.ini").read_text(encoding="utf-8")
    expected = "[SpawnLocations]\nMulti1=0\nMulti2=1\nMulti3=2"
    assert expected in host and expected in client
    assert "PlayerCount=3" in host and "PlayerCount=3" in client
    assert "GameID=777" in host and "GameID=777" in client
    # The host remains shared house 0 in both perspectives. The client is
    # shared house 1 even though it is the local Settings entry on its PC.
    assert "Name=Host" in host and "Color=0" in host
    assert "Name=Client" in client and "Color=1" in client
    assert "[Other1]\nName=Client\nSide=0\nIsSpectator=False\nColor=1\nIp=10.0.0.2" in host
    assert "[Other1]\nName=Host\nSide=0\nIsSpectator=False\nColor=0\nIp=10.0.0.1" in client


def test_generation_rejects_map_without_waypoints(tmp_path):
    maps = tmp_path / "maps"
    maps.mkdir()
    (maps / "bad.map").write_text("[Basic]\nName=Bad\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Waypoints"):
        GUI.generate_spawn(tmp_path, "P", "10.0.0.1", "10.0.0.2",
                           "bad.map", "0", "0", "1234", "1", True)


def test_generation_rejects_same_peer_ip(tmp_path):
    prepare_map(tmp_path)
    with pytest.raises(ValueError, match="不能相同"):
        GUI.generate_spawn(tmp_path, "P", "10.0.0.1", "10.0.0.1",
                           "test.map", "0", "0", "1234", "1", True)


def test_generation_changes_game_ports_but_keeps_tunnel_disabled(tmp_path):
    prepare_map(tmp_path)
    GUI.generate_spawn(tmp_path, "Host", "10.0.0.1", "10.0.0.2",
                       "test.map", "0", "0", "4321", "99", True,
                       peer_name="Client")
    content = (tmp_path / "spawn.ini").read_text(encoding="utf-8")
    assert "[Settings]" in content and "Port=4321" in content
    assert "[Other1]" in content and "Port=4321" in content
    assert "[Tunnel]\nIp=0.0.0.0\nPort=0" in content


def make_mix(entries):
    index = []
    body = bytearray()
    for name, data in entries.items():
        index.append(struct.pack("<III", GUI.SimpleMixReader.filename_to_key(name),
                                 len(body), len(data)))
        body.extend(data)
    # RA/TS unencrypted format: zero marker, flags, count, then index/body.
    return (b"\x00\x00\x00\x00" + struct.pack("<H", len(index)) +
            struct.pack("<I", len(body)) + b"".join(index) + body)


def test_unencrypted_mix_map_is_resolved_and_copied(tmp_path):
    map_bytes = ("[Basic]\nName=Packed\n[Waypoints]\n"
                 "0=1\n1=2\n2=3\n3=4\n").encode("utf-8")
    (tmp_path / "expandmd96.mix").write_bytes(make_mix({"all01t.map": map_bytes}))

    result = GUI.generate_spawn(tmp_path, "Host", "10.0.0.1", "10.0.0.2",
                                "all01t.map [expandmd96.mix]", "0", "0",
                                "1234", "42", True)

    assert result["map_source_type"] == "mix"
    assert result["map_entry_hash"] == GUI.SimpleMixReader.filename_to_key("all01t.map")
    assert result["map_entry_size"] == len(map_bytes)
    assert (tmp_path / "spawnmap.ini").read_bytes() == map_bytes
    assert "UIMapName=all01t.map" in (tmp_path / "spawn.ini").read_text()


def test_mix_reader_uses_project_decryptor_for_encrypted_index(monkeypatch):
    import launcher_lib.utils.mix.crypto as crypto

    map_data = b"packed"
    key = GUI.SimpleMixReader.filename_to_key("all01t.map")
    header = struct.pack("<H", 1) + struct.pack("<I", len(map_data))
    header += struct.pack("<III", key, 0, len(map_data))
    header += b"\0" * (16 - len(header))

    class FakeCipher:
        def __init__(self, _key):
            pass

        def decipher(self, _data):
            return header

    monkeypatch.setattr(crypto, "get_blowfish_key", lambda source: b"key")
    monkeypatch.setattr(crypto, "BlowfishWW", FakeCipher)
    data = b"\0\0\x02\0" + b"K" * 80 + b"X" * 24 + map_data
    reader = GUI.SimpleMixReader(data)
    assert reader.encrypted
    assert reader.read(key) == map_data


def test_encrypted_mix_map_is_decoded_with_real_blowfish(tmp_path):
    """The diagnostic reader must handle the actual Westwood encrypted index."""
    from launcher_lib.utils.mix.crypto import BlowfishWW, get_blowfish_key

    map_data = ("[Basic]\nName=Encrypted\n[Waypoints]\n"
                "0=1\n1=2\n2=3\n3=4\n").encode("ascii")
    entry_key = GUI.SimpleMixReader.filename_to_key("all01t.map")
    key_source = bytes(range(80))
    plain_header = (struct.pack("<H", 1) + struct.pack("<I", len(map_data)) +
                    struct.pack("<III", entry_key, 0, len(map_data)))
    encrypted_header = BlowfishWW(get_blowfish_key(key_source)).encipher(
        plain_header + b"\0" * ((-len(plain_header)) % 8))
    data = b"\0\0\x02\0" + key_source + encrypted_header + map_data
    mix_path = tmp_path / "encrypted.mix"
    mix_path.write_bytes(data)

    reader = GUI.SimpleMixReader(mix_path.read_bytes())
    assert reader.encrypted
    assert reader.read(entry_key) == map_data
