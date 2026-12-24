"""Optional NPSE #359 rules at native upgrade, bounty and targeting decisions."""
from .native_hooks import Hooks, HookPatch


def _patch(name, section, sites, build, context):
    patch = HookPatch(name, section, sites, context, build)
    patch.NAME = name
    return patch


CLOAK = {
    'upgrade': (0xC2F5F8, bytes.fromhex('8a8ed2030000')),
    'crate': (0x48294F, bytes.fromhex('c682d203000001')),
}


def _cloak(base):
    x = Hooks(base, CLOAK)
    for name, register in [('upgrade', '8bce'), ('crate', '8bca')]:
        x.label(name)
        x.emit(bytes.fromhex('9c60' + register))  # ECX = recipient
        x.call(0xC2E90C)  # same type extension as NPSE's cloak generator
        x.emit(bytes.fromhex('85c0'))
        x.branch(b'\x0f\x84', name + '_grant')
        x.emit(bytes.fromhex('80b8e500000000'))
        x.branch(b'\x0f\x84', name + '_grant')
        x.emit(bytes.fromhex('619d'))
        x.jump(0xC2F60A if name == 'upgrade' else 0x482956)
        x.label(name + '_grant')
        x.emit(bytes.fromhex('619d'))
        x.resume(name)
    return x.build(b'WAW_CLOAK_IMMUNITY_V1\0')


cloak_immunity = _patch('cloak_immunity', b'.clkim', CLOAK, _cloak, {
    0xC2E919: bytes.fromhex('8b80900a0000'),
    0xC31459: bytes.fromhex('8885e5000000'),
})


BOUNTY = {
    'recipient': (0xB95D40, bytes.fromhex('8bbc24e8000000')),
    'civilian': (0xB95E49, bytes.fromhex('3982bc000000')),
}


def _bounty(base):
    x = Hooks(base, BOUNTY)
    # NPSE has already checked the killer's rank-specific GetsBounty.
    # Building shots can arrive without a source house. Resolve it from the
    # actual killer, leaving native victim amounts and payout effects intact.
    x.label('recipient')
    x.emit(BOUNTY['recipient'][1])
    x.emit(bytes.fromhex('8b8424dc000000 8138bc3e7e00'))
    x.branch(b'\x0f\x85', 'native')
    x.emit(bytes.fromhex('8bb81c020000'))
    x.label('native')
    x.resume('recipient', replay=False)

    # At this point ESI is the victim house. The helper saved the victim
    # object on entry. Preserve the earlier same-house and ally exclusions.
    x.label('civilian')
    x.emit(BOUNTY['civilian'][1])
    x.branch(b'\x0f\x85', 'eligible')
    x.emit(bytes.fromhex('60 8b4c2420 8b01 ff9084000000 8b0d48708800 85c9'))
    x.branch(b'\x0f\x84', 'deny')
    x.emit(bytes.fromhex('6a0068'))
    x.address('key')
    x.emit(bytes.fromhex('83c02450'))
    x.call(0x5295F0)
    x.emit(bytes.fromhex('84c0'))
    x.branch(b'\x0f\x84', 'deny')
    x.emit(b'\x61')
    x.label('eligible')
    x.jump(0xB95E51)
    x.label('deny')
    x.emit(b'\x61')
    x.jump(0xB95E55)
    x.label('key')
    x.emit(b'CivilianBounty\0')
    return x.build(b'WAW_BOUNTY_V1\0')


bounty_rules = _patch('bounty_rules', b'.bounty', BOUNTY, _bounty, {
    0xB95E21: bytes.fromhex('5685ff'),
    0xB963FB: bytes.fromhex('8a4755eb088a4756eb038a4757'),
})


STRAFE = {'change': (0x6FCDD2, bytes.fromhex('8b8e94020000'))}


def _strafe(base):
    x = Hooks(base, STRAFE)
    x.label('change')
    # SetTarget has already excluded identical targets. Only restart the
    # attack approach for AircraftClass in strafing states 6..9.
    x.emit(bytes.fromhex('813ea4227e00'))
    x.branch(b'\x0f\x85', 'resume')
    x.emit(bytes.fromhex('83beac00000001'))
    x.branch(b'\x0f\x85', 'resume')
    x.emit(bytes.fromhex('8b8ebc000000 83e906 83f903'))
    x.branch(b'\x0f\x87', 'resume')
    x.emit(bytes.fromhex('c786bc00000000000000'))
    x.label('resume')
    x.resume('change')
    return x.build(b'WAW_STRAFE_RETARGET_V1\0')


strafe_retarget = _patch('strafe_retarget', b'.strafe', STRAFE, _strafe, {
    0x6FCDCA: bytes.fromhex('3bf80f84ba010000'),
    0x417FF1: bytes.fromhex('8b86bc000000'),
})
