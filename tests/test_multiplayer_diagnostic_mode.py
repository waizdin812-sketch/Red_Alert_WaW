"""Exercise real patch installers against simulated remote process memory."""
import ctypes
import importlib.util
from pathlib import Path
from unittest.mock import MagicMock

import pytest

ROOT = Path(__file__).resolve().parents[1]
FLAG = 'WAW_DIAGNOSTIC_NO_CODE_PATCHES'


def load_module(monkeypatch, filename):
    # Only the Windows API boundary is unavailable on the Linux test host.
    monkeypatch.setattr(ctypes, 'WinDLL', MagicMock(), raising=False)
    spec = importlib.util.spec_from_file_location(
        filename, ROOT / 'launcher_lib' / 'utils' / (filename + '.py'))
    module = importlib.util.module_from_spec(spec)
    import sys
    monkeypatch.setitem(sys.modules, filename, module)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize('enabled', [False, True])
def test_direct_hook_diagnostic_mode_prevents_remote_writes(monkeypatch, enabled):
    module = load_module(monkeypatch, 'direct_kill_hook')
    monkeypatch.setenv(FLAG, '1' if enabled else '0')
    memory = {module.HOOK_ADDRESS: module.EXPECTED_BYTES}
    allocations = []
    def allocate(handle, size):
        address = 0x20000000 + len(allocations) * 0x100000
        allocations.append(address)
        return address
    def write(handle, address, data):
        memory[address] = data
        return True
    monkeypatch.setattr(module, 'read_memory', lambda h, a, n: memory[a][:n])
    monkeypatch.setattr(module, 'write_memory', write)
    monkeypatch.setattr(module, '_alloc_memory', allocate)
    monkeypatch.setattr(module, '_protect_memory', lambda *args: 0x20)
    monkeypatch.setattr(module, '_flush_instruction_cache', lambda *args: None)
    hook = module.DirectKillHook(1, slots=256)
    if enabled:
        with pytest.raises(RuntimeError, match='diagnostic'):
            hook.install()
        assert memory == {module.HOOK_ADDRESS: module.EXPECTED_BYTES}
        assert allocations == []
    else:
        hook.install()
        assert hook.installed
        assert memory[module.HOOK_ADDRESS][:1] == b'\xe9'


@pytest.mark.parametrize('enabled', [False, True])
def test_score_hook_diagnostic_mode_prevents_remote_writes(monkeypatch, enabled):
    module = load_module(monkeypatch, 'score_breakdown_monitor')
    monkeypatch.setenv(FLAG, '1' if enabled else '0')
    memory = {spec.rva: spec.original for spec in module.PATCHES}
    original = memory.copy()
    allocations = []
    def allocate(handle, size):
        address = 0x20000000 + len(allocations) * 0x100000
        allocations.append(address)
        return address
    monkeypatch.setattr(module, 'read_mem', lambda h, a, n: memory[a][:n])
    monkeypatch.setattr(module, 'write_mem', lambda h, a, data: memory.__setitem__(a, data))
    monkeypatch.setattr(module, 'alloc', allocate)
    hook = module.ScoreLedgerHook(1, module.IMAGE_BASE)
    if enabled:
        with pytest.raises(RuntimeError, match='diagnostic'):
            hook.install()
        assert memory == original
        assert allocations == []
    else:
        hook.install()
        assert all(memory[address][:1] == b'\xe9' for address in original)


def test_diagnostic_mode_does_not_recover_stale_score_hooks(monkeypatch):
    module = load_module(monkeypatch, 'score_breakdown_monitor')
    monkeypatch.setenv(FLAG, '1')
    hook = module.ScoreLedgerHook(1, module.IMAGE_BASE)
    # Recovery can itself overwrite game code; no remote access is allowed here.
    def unexpected_read(*args):
        pytest.fail('diagnostic mode reached stale hook recovery')
    monkeypatch.setattr(module, 'read_mem', unexpected_read)
    with pytest.raises(RuntimeError, match='diagnostic'):
        hook.install()


@pytest.mark.parametrize('value,disabled', [('1', True), ('0', False), ('', False)])
def test_random_score_patch_diagnostic_mode(monkeypatch, value, disabled):
    module = load_module(monkeypatch, 'jizhiduqu3')
    monkeypatch.setenv(FLAG, value)
    reader = module.GameMemoryReader.__new__(module.GameMemoryReader)
    reader.random_set = False
    writes = []
    class Memory:
        base_address = 0x400000
        def write_bytes(self, address, data, size):
            writes.append((address, data, size))
    reader.pm = Memory()
    reader._check_pymem = lambda: True
    result = reader.set_score_no_random()
    if disabled:
        assert writes == []
        assert not reader.random_set
        assert result is None
    else:
        assert writes == [(0x5C9A2A, b'\x90' * 6, 6)]
        assert reader.random_set
        assert result == 1
