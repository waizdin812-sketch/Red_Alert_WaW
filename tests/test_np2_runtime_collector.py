import ctypes
import os
import pytest
import struct

from tools.collect_np2_runtime import (decode_state, ReadOnlyProcess, READ_ACCESS,
                                       read_process_identity, read_spawn_ini_evidence)


class FakeProcess:
    def cmdline(self):
        return ['Syringe.exe', 'gamemd.exe', '-SPAWN', '-LOG']

    def ppid(self):
        return 1234

    def memory_maps(self):
        return [type('Map', (), {'path': 'C:/gamemd.exe'})(),
                type('Map', (), {'path': 'C:/gamemd.exe'})(),
                type('Map', (), {'path': 'C:/CnCNet-Spawner-NP2.dll'})()]


def test_process_identity_records_launch_path_and_unique_modules():
    assert read_process_identity(FakeProcess()) == {
        'command_line': ['Syringe.exe', 'gamemd.exe', '-SPAWN', '-LOG'],
        'parent_pid': 1234,
        'modules': ['C:/gamemd.exe', 'C:/CnCNet-Spawner-NP2.dll'],
    }


def test_spawn_ini_evidence_records_protocol_and_hash(tmp_path):
    config = tmp_path / 'spawn.ini'
    config.write_text('[Settings]\nProtocol=0 ; legacy\n', encoding='utf-8')
    evidence = read_spawn_ini_evidence(config)
    assert evidence['exists'] is True
    assert evidence['protocol'] == '0'
    assert len(evidence['sha256']) == 64


def test_spawn_ini_evidence_handles_missing_file(tmp_path):
    evidence = read_spawn_ini_evidence(tmp_path / 'missing.ini')
    assert evidence == {
        'path': str(tmp_path / 'missing.ini'),
        'exists': False,
        'sha256': None,
        'protocol': None,
    }


def test_layout_network_order_and_distinct_fields():
    base = 0x10000000
    memory = bytearray(0x70000)
    memory[0x61CC8:0x61CD0] = bytes.fromhex('04d200000a8ca297')
    memory[0x61D08:0x61D12] = bytes.fromhex('fedc00002d4c661fc350')
    memory[0x3221C] = 1
    memory[0x6E118] = 247
    struct.pack_into('<II', memory, 0x6E11C, 0x78123456, 0xABCDEF01)
    struct.pack_into('<I', memory, 0x6DD38 + 247*4, 0xDEADBEEF)
    globals_ = {0xB779D4: 0x12345678, 0xA8B238: 3, 0xA8ED84: 123}
    def read(address, size):
        if address in globals_:
            return struct.pack('<I', globals_[address])
        return bytes(memory[address-base:address-base+size])
    result = decode_state(read, base)
    assert result['peers'][0] == dict(slot=0, port=1234, ip='10.140.162.151', active=True)
    assert result['peers'][7]['active'] is False
    assert result['tunnel_id'] == 65244
    assert result['tunnel_port'] == 50000
    assert result['tunnel_ip'] == '45.76.102.31'
    assert result['raw_game_id'] == 0x12345678
    assert result['rotated_game_id'] == '0x78123456'
    assert result['key'] == '0xabcdef01'
    assert result['ignore_source_port'] is True
    assert result['crc_cursor'] == 247
    assert len(result['crc_baseline']) == 248
    assert result['crc_baseline'][-1] == 0xDEADBEEF


@pytest.mark.skipif(os.name != 'nt', reason='ReadOnlyProcess uses the Windows process API')
def test_real_read_handle_on_owned_process():
    assert READ_ACCESS == 0x410
    payload = ctypes.create_string_buffer(b'NP2 read only')
    process = ReadOnlyProcess(os.getpid())
    try:
        process.ensure_alive()
        assert process.read(ctypes.addressof(payload), 13) == b'NP2 read only'
    finally:
        process.close()
    assert process.handle is None


@pytest.mark.skipif(os.name != 'nt', reason='ReadOnlyProcess uses the Windows process API')
def test_exited_process_is_rejected_before_module_lookup():
    import subprocess
    import sys
    child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'])
    process = None
    try:
        process = ReadOnlyProcess(child.pid)
        process.ensure_alive()
        child.terminate()
        child.wait(timeout=5)
        with pytest.raises(RuntimeError, match='process has exited'):
            process.ensure_alive()
    finally:
        if child.poll() is None:
            child.kill()
            child.wait(timeout=5)
        if process is not None:
            process.close()
