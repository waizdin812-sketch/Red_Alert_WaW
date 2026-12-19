import ctypes
import os
import pytest
import struct

from tools.collect_np2_runtime import (decode_state, ReadOnlyProcess, READ_ACCESS,
                                       read_process_identity, read_spawn_ini_evidence,
                                       read_sync_diagnostic_state)


@pytest.mark.parametrize('flag,report', [(0, 'current-player'), (1, 'history-slots'),
                                      (255, 'history-slots')])
def test_sync_diagnostic_selector(flag, report):
    memory = {0x64CC61: bytes.fromhex('a08048b00084c07439'),
              0xA8ED84: struct.pack('<I', 123), 0xB04880: bytes([flag])}
    result = read_sync_diagnostic_state(lambda address, size: memory[address][:size])
    assert result['available'] and result['same_frame']
    assert result['raw_enable_mp_sync_debug'] == flag
    assert result['selected_report_if_mismatch'] == report


def test_sync_diagnostic_rejects_unknown_selector_before_flag_read():
    reads = []
    def read(address, size):
        reads.append(address)
        return bytes(size)
    assert read_sync_diagnostic_state(read)['reason'] == 'selector-bytes-mismatch'
    assert reads == [0x64CC61]


def test_sync_diagnostic_partial_read_is_not_zero_flag():
    def read(address, size):
        return bytes.fromhex('a08048b00084c07439') if address == 0x64CC61 else b''
    assert read_sync_diagnostic_state(read)['reason'] == 'read-failed'


def test_sync_diagnostic_exposes_frame_change_during_sample():
    frames = iter((123, 124))
    def read(address, size):
        if address == 0x64CC61:
            return bytes.fromhex('a08048b00084c07439')
        if address == 0xA8ED84:
            return struct.pack('<I', next(frames))
        return b'\x00'
    result = read_sync_diagnostic_state(read)
    assert result['available'] and not result['same_frame']
    assert (result['frame_before'], result['frame_after']) == (123, 124)


class FakeProcess:
    pid = None

    def cmdline(self):
        return ['Syringe.exe', 'gamemd.exe', '-SPAWN', '-LOG']

    def ppid(self):
        return 1234

    def memory_maps(self):
        return [type('Map', (), {'path': 'C:/gamemd.exe'})(),
                type('Map', (), {'path': 'C:/gamemd.exe'})(),
                type('Map', (), {'path': 'C:/CnCNet-Spawner-NP2.dll'})()]

    def name(self):
        return 'gamemd.exe'

    def exe(self):
        return 'C:/gamemd.exe'


def test_sync_only_cli_without_np2_closes_handle(monkeypatch, tmp_path):
    import json
    import sys
    from pathlib import Path
    import pymem.process
    import tools.collect_np2_runtime as collector
    class Runtime(FakeProcess):
        info = dict(pid=4321, name='gamemd.exe', status='running')
        def is_running(self): return True
        def status(self): return 'running'
        def cwd(self): return str(tmp_path)
        def exe(self): return str(Path(__file__).resolve().parents[1] / 'gamemd.exe')
    class Handle:
        handle = 123
        closed = False
        def __init__(self, pid): assert pid == 4321
        def ensure_alive(self): pass
        def close(self): Handle.closed = True
        def read(self, address, size):
            return {0x64CC61: bytes.fromhex('a08048b00084c07439'),
                    0xB04880: b'\0', 0xA8ED84: struct.pack('<I', 9)}[address]
    def module_lookup(handle, name):
        assert name == 'gamemd.exe'  # No NP2 lookup in this mode.
        return type('Module', (), dict(lpBaseOfDll=0x400000))()
    monkeypatch.setattr(collector.psutil, 'process_iter', lambda fields: [Runtime()])
    monkeypatch.setattr(collector.psutil, 'Process', lambda pid: Runtime())
    monkeypatch.setattr(collector, 'ReadOnlyProcess', Handle)
    monkeypatch.setattr(pymem.process, 'module_from_name', module_lookup)
    output = tmp_path / 'sync.json'
    monkeypatch.setattr(sys, 'argv', ['collector', '--sync-only', '--output', str(output)])
    collector.main()
    result = json.loads(output.read_text(encoding='utf-8'))
    assert result['mode'] == 'sync-only'
    assert result['sync_diagnostics']['selected_report_if_mismatch'] == 'current-player'
    assert Handle.closed


def test_process_identity_records_launch_path_and_unique_modules():
    assert read_process_identity(FakeProcess()) == {
        'command_line': ['Syringe.exe', 'gamemd.exe', '-SPAWN', '-LOG'],
        'parent_pid': 1234,
        'ancestry': [],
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
