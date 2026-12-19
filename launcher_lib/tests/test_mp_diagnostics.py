import json
import struct
import sys
import types
import pytest

from launcher_lib.core.mp_diagnostics import (
    NP2_SHA256, _decode_np2_state, _np2_snapshot, append_snapshot,
    runtime_snapshot,
)


def test_runtime_snapshot_is_json_safe_and_records_files(tmp_path):
    exe = tmp_path / 'gamemd.exe'
    exe.write_bytes(b'test')
    row = runtime_snapshot(999999, str(tmp_path), '42', [str(exe)])
    assert row['game_id'] == '42'
    assert row['files'][0]['sha256']
    path = tmp_path / 'runtime.jsonl'
    append_snapshot(str(path), row)
    assert json.loads(path.read_text(encoding='utf-8'))['pid'] == 999999


def test_np2_dll_offsets_and_absolute_game_addresses():
    base = 0x60000000
    memory = bytearray(0x70000)
    memory[0x61CC8:0x61CD0] = bytes.fromhex('04d200000a80167a')
    memory[0x61D08:0x61D12] = bytes.fromhex('000100000a80169fc350')
    memory[0x3221C] = 1
    struct.pack_into('<II', memory, 0x6E11C, 0x78563412, 0xABCDEF01)
    globals_ = {0xB779D4: 0x12345678, 0xA8B238: 3, 0xA8ED84: 42}

    def read(address, size):
        if address in globals_:
            return struct.pack('<I', globals_[address])
        assert base <= address < base + len(memory)
        return bytes(memory[address - base:address - base + size])

    state = _decode_np2_state(read, base)
    assert state['raw_game_id'] == 0x12345678
    assert state['key'] == '0xabcdef01'
    assert state['frame'] == 42
    assert state['peers'][0]['ip'] == '10.128.22.122'
    assert state['peers'][0]['port'] == 1234
    assert state['ignore_source_port'] is True


@pytest.mark.parametrize('diagnostic_mode', ['valid', 'denied', 'changed-code', 'short-read'])
def test_np2_snapshot_reads_process_and_closes_handle(monkeypatch, diagnostic_mode):
    base = 0x60000000
    memory = bytearray(0x70000)
    struct.pack_into('<II', memory, 0x6E11C, 0x78563412, 0xABCDEF01)
    globals_ = {0xB779D4: 0x12345678, 0xA8B238: 3, 0xA8ED84: 42}
    closed = []

    class FakeProcess:
        process_handle = 123

        def __init__(self, pid):
            assert pid == 456

        def read_bytes(self, address, size):
            if address == 0x64CC61:
                if diagnostic_mode == 'denied':
                    raise OSError('Access denied for selector')
                if diagnostic_mode == 'changed-code':
                    return b'\x90' * size
                return bytes.fromhex('a08048b00084c07439')
            if address == 0xB04880:
                if diagnostic_mode == 'short-read':
                    return b''
                return b'\x01'
            if address in globals_:
                return struct.pack('<I', globals_[address])
            assert base <= address < base + len(memory)
            return bytes(memory[address - base:address - base + size])

        def close_process(self):
            closed.append(True)

    module = types.SimpleNamespace(lpBaseOfDll=base, filename='NP2.dll')
    pymem = types.ModuleType('pymem')
    pymem.Pymem = FakeProcess
    pymem.process = types.ModuleType('pymem.process')
    pymem.process.module_from_name = lambda handle, name: module
    monkeypatch.setitem(sys.modules, 'pymem', pymem)
    monkeypatch.setitem(sys.modules, 'pymem.process', pymem.process)
    monkeypatch.setattr('launcher_lib.core.mp_diagnostics._sha256',
                        lambda path: {'sha256': NP2_SHA256})

    result = _np2_snapshot(456)
    assert result['available'] is True
    assert result['raw_game_id'] == 0x12345678
    assert result['key'] == '0xabcdef01'
    assert result['frame'] == 42
    if diagnostic_mode == 'valid':
        assert result['sync_diagnostics']['raw_enable_mp_sync_debug'] == 1
        assert result['sync_diagnostics']['selected_report_if_mismatch'] == 'history-slots'
    else:
        diagnostic = result['sync_diagnostics']
        assert diagnostic['available'] is False
        assert 'raw_enable_mp_sync_debug' not in diagnostic
        assert 'selected_report_if_mismatch' not in diagnostic
        assert diagnostic['reason'] == ('selector-bytes-mismatch'
                                         if diagnostic_mode == 'changed-code' else 'read-failed')
    assert closed == [True]
