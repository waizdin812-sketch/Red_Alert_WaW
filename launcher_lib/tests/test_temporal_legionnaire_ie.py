from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_ECX, UC_X86_REG_EDI, UC_X86_REG_ESP

from launcher_lib.core.patch import temporal_legionnaire_ie as patch


def _run_stub(ecx_value):
    emu = Uc(UC_ARCH_X86, UC_MODE_32)
    emu.mem_map(0x400000, 0x400000)
    emu.mem_map(0x900000, 0x10000)
    stub_va = 0x500000
    stack = 0x90FFF0
    edi_value = 0x12345678
    emu.mem_write(stub_va, patch.build_payload(stub_va))
    # TemporalClass::Fire is __thiscall and returns with ret 4 for its
    # TechnoClass argument, which was pushed before the hooked call site.
    emu.mem_write(patch.FIRE, b"\xc2\x04\x00")
    emu.mem_write(stack, edi_value.to_bytes(4, "little"))
    emu.mem_write(stack + 4, (0xDEADC0DE).to_bytes(4, "little"))
    emu.reg_write(UC_X86_REG_ESP, stack)
    emu.reg_write(UC_X86_REG_ECX, ecx_value)
    emu.reg_write(UC_X86_REG_EDI, edi_value)
    calls = []
    continuation = []

    def observe(machine, address, size, _user_data):
        if address == patch.FIRE:
            sp = machine.reg_read(UC_X86_REG_ESP)
            calls.append((machine.reg_read(UC_X86_REG_ECX),
                          int.from_bytes(machine.mem_read(sp + 4, 4), "little")))
        elif address == patch.CONTINUE:
            continuation.append(machine.reg_read(UC_X86_REG_ESP))
            machine.emu_stop()

    emu.hook_add(UC_HOOK_CODE, observe)
    emu.emu_start(stub_va, 0, count=100)
    return calls, continuation, emu.reg_read(UC_X86_REG_ESP), stack, edi_value


def test_non_null_temporal_calls_fire_once_with_original_argument_and_stack():
    calls, continuation, final_esp, initial_esp, edi_value = _run_stub(0xCAFEBABE)
    assert calls == [(0xCAFEBABE, edi_value)]
    assert continuation == [initial_esp + 4]
    assert final_esp == initial_esp + 4


def test_null_temporal_skips_fire_and_discards_pushed_edi_argument():
    calls, continuation, final_esp, initial_esp, _ = _run_stub(0)
    assert calls == []
    assert continuation == [initial_esp + 4]
    assert final_esp == initial_esp + 4
