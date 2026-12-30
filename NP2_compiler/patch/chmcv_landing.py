"""Keep CHMCV's existing landing reservation across local self-deploy previews."""
from .native_hooks import HookPatch, Hooks

NAME = 'chmcv_landing'
_LOAD_LOCO = bytes.fromhex('8b8674060000')  # mov eax, [esi+674h]
SITES = {'save': (0x73FF76, _LOAD_LOCO), 'restore': (0x73FFC2, _LOAD_LOCO)}


def _build(base):
    x = Hooks(base, SITES)

    def skip_if(opcode, label):
        x.branch(bytes.fromhex(opcode), label)

    # Both sites are in the same UnitClass::What_Action invocation. The XYZ
    # scratch space at ESP+14h is dead after the conversion to CellStruct.
    # Save the interface pointer there only for a real, active reservation.
    x.label('save')
    x.emit(_LOAD_LOCO)
    x.emit(bytes.fromhex('c7442414 00000000 85c0'))
    skip_if('0f84', 'saved')
    x.emit(bytes.fromhex('8138 68cd7e00'))         # Jumpjet ILocomotion
    skip_if('0f85', 'saved')
    x.emit(bytes.fromhex('83784c 00'))              # non-ground state
    skip_if('0f84', 'saved')
    x.emit(bytes.fromhex('80b88c000000 01'))        # Jumpjet +90h, interface +8Ch
    skip_if('0f85', 'saved')
    x.emit(bytes.fromhex('8b96c4060000 85d2'))      # UnitTypeClass
    skip_if('0f84', 'saved')
    x.emit(bytes.fromhex('817a24 43484d43'))
    skip_if('0f85', 'saved')
    x.emit(bytes.fromhex('66817a28 5600'))          # exact CHMCV ID
    skip_if('0f85', 'saved')
    x.emit(bytes.fromhex('89442414'))
    x.label('saved')
    x.resume('save', replay=False)

    # Run after the legality query, including the rejected placement path.
    # Replay the native reservation operation at 54C727 with the same target
    # and bridge handling. The original Mark_All_Occupation_Bits(Down) is
    # a no-op for Jumpjet. Leave both original Down calls in place.
    x.label('restore')
    x.emit(_LOAD_LOCO)
    x.emit(bytes.fromhex('85c0'))
    skip_if('0f84', 'restored')
    x.emit(bytes.fromhex('3b442414'))               # same non-null interface
    skip_if('0f85', 'restored')
    x.emit(bytes.fromhex('80b88c000000 00'))
    skip_if('0f85', 'restored')
    x.emit(bytes.fromhex('c6808c000000 01'))
    x.emit(bytes.fromhex('8d503c 52 8bce 8b01'))    # &Destination, this=unit
    x.emit(bytes.fromhex('ff90f0000000'))           # Mark_Occupation_Bits
    x.label('restored')
    x.resume('restore')
    return x.build(b'NP2_CHMCV_LANDING_V1\0')


_patch = HookPatch(NAME, b'.chland', SITES, {
    0x73FD50: bytes.fromhex('83ec10 8b442418 53 56 57'),
    0x73FEFC: bytes.fromhex('8b4c2410 894c2424'),
    0x73FF7C: bytes.fromhex(
        '6a00508b08ff919c000000 8b96c4060000 6a00 8b8a04040000 8d542428 52 8b01 '
        'ff90a8000000 84c07508 c74424281e000000 8b8674060000 85c0750a 6803400080 e85ec70900'),
    0x73FFC8: bytes.fromhex('6a01508b08ff919c000000 8b166a018bceff9224010000'),
    0x54D99C: bytes.fromhex('c6868c00000000 5e83c418c20800'),
    0x54C727: bytes.fromhex('c6869000000001 55 8b11 ff92f0000000'),
}, _build)
apply, remove, is_applied = _patch.apply, _patch.remove, _patch.is_applied
