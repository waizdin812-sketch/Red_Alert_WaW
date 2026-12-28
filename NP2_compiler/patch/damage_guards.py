"""Keep the normal damage/credit paths. Filter mutation and retaliation separately."""
from .native_hooks import Hooks, HookPatch

RAD = {
    'start': (0x4DA61A, bytes.fromhex('8b066a0153')),
    'finish': (0x4DA62F, bytes.fromhex('389e90000000')),
    'unit': (0x702A31, bytes.fromhex('8bbc24d4000000')),
    'team': (0x4D7446, bytes.fromhex('8b8ed4050000')),
}


def _quiet(base):
    x = Hooks(base, RAD)
    # Scope to this exact int* damage argument, not the warhead or attacker.
    # A death explosion nested in the call has a different damage argument.
    x.label('start')
    x.emit(bytes.fromhex('8d442414 a3'))
    x.address('damage')
    x.resume('start')
    x.label('finish')
    x.emit(bytes.fromhex('c705'))
    x.address('damage')
    x.emit(bytes(4))
    x.resume('finish')
    # Include the saved EAX in both stack offsets.
    for name, load, skip in [('unit', '8b8424cc000000', 0x702BFE),
                             ('team', '8b442424', 0x4D7458)]:
        x.label(name)
        x.emit(bytes.fromhex('50' + load + '3b05'))
        x.address('damage')
        x.emit(b'\x58')
        x.branch(b'\x0f\x85', name + '_native')
        x.jump(skip)
        x.label(name + '_native')
        x.resume(name)
    x.label('damage')
    x.emit(bytes(4))
    return x.build(b'WAW_RAD_QUIET_1\0')


quiet_radiation = HookPatch('辐射不引发反击', b'.radcalm', RAD, {
    0x4DA61F: bytes.fromhex('53578d542424'),
    0x4D7453: bytes.fromhex('e8283f2100'),
    0x702A43: bytes.fromhex('e8785d0000'),
}, _quiet, writable=True)
quiet_radiation.NAME = 'quiet_radiation'

PARA = {'guard': (0x517FA0, bytes.fromhex('81ecc0000000'))}


def _parachute(base):
    x = Hooks(base, PARA)
    x.label('guard')
    # Infantry::ReceiveDamage, before modifiers or a death animation. Either
    # parachuting or still falling. Do not block jumpjets, bridge units or
    # other warheads just because they also spawn infantry.
    x.emit(bytes.fromhex('80b98400000000'))
    x.branch(b'\x0f\x85', 'check')
    x.emit(bytes.fromhex('80b98d00000000'))
    x.branch(b'\x0f\x84', 'native')
    x.label('check')
    x.emit(bytes.fromhex('8b44240c 85c0'))
    x.branch(b'\x0f\x84', 'native')
    x.emit(bytes.fromhex('83b82001000009'))  # InfDeath=Mutate
    x.branch(b'\x0f\x85', 'native')
    x.emit(bytes.fromhex('31c0 c21c00'))  # DamageState::Unaffected
    x.label('native')
    x.resume('guard')
    return x.build(b'WAW_PARA_MUTATION_1\0')


parachute_mutation = HookPatch('空降途中免疫突变', b'.paraimm', PARA, {
    0x517FF9: bytes.fromhex('83bd2001000009'),
}, _parachute)
parachute_mutation.NAME = 'parachute_mutation'
