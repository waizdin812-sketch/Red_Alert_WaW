"""NPSE #359 combat and production hooks. Keep local UI state outside simulation."""
from .field_rules import append_function
from .native_hooks import Hooks, HookPatch

H = bytes.fromhex
Z, NZ = H('0f84'), H('0f85')
FEATURES = {}


def feature(name, section, sites, writable=False):
    def register(fn):
        def build(base):
            x = Hooks(base, spans)
            fn(x)
            return x.build(b'WAW_' + name.encode() + b'_1\0')
        spans = {k: (va, H(data)) for k, (va, data) in sites.items()}
        p = HookPatch(name, section, spans, {}, build, writable=writable)
        p.NAME = name
        FEATURES[name] = p
        return p
    return register


@feature('rocker_owner', b'.rocker', {
    'blast': (0x489DFF, 'ff90d8030000'), 'edge': (0x489E3E, 'ff90d8030000'),
    'direct': (0x4699A1, 'ff92d8030000'), 'flip': (0x70BC9E, 'ff926c010000'),
}, True)
def rocker_owner(x):
    fn = append_function(x, 'rocker')
    for name in x.sites:
        x.label(name)
        x.emit(H('9c60'))
        if name == 'flip':
            x.emit(H('8d442424 50 6a00 6a00'))
        elif name == 'direct':
            x.emit(H('6a00 ffb628010000 ffb6b0000000'))
        else:
            x.emit(H('6a00 ff750c ff7508'))
        x.emit(H('51 68'))
        x.address('hits')
        x.call(fn)
        x.emit(H('83c414 619d'))
        x.resume(name)
    x.label('hits')
    x.emit(bytes(4096*16))


@feature('team_sensor', b'.psiteam', {
    'begin': (0x6D46F4, 'a188eca800'), 'draw': (0xC2FA3D, '8bcee8fcc88aff'),
}, True)
def team_sensor(x):
    x.label('begin')
    x.emit(H('c705'))
    x.address('count')
    x.emit(bytes(4))
    x.resume('begin')
    x.label('draw')
    # Native sensor radius, mission, visibility and per-type checks already passed.
    x.emit(H('60 8b8e1c020000'))
    x.call(0x50b730)
    x.emit(H('84c0'))
    x.branch(NZ, 'show')
    x.emit(H('8b96d4050000 85d2'))
    x.branch(Z, 'show')
    x.emit(H('bf'))
    x.address('count')
    x.emit(H('8b0f 83c704 8bc2 85c9'))
    x.branch(Z, 'new')
    x.emit(H('fc f2af'))
    x.branch(Z, 'skip')
    x.label('new')
    x.emit(H('81ff'))
    x.address('end')
    x.branch(H('0f83'), 'show')
    x.emit(H('8907 ff05'))
    x.address('count')
    x.label('show')
    x.emit(H('61 8bce'))
    x.call(0x4dc340)
    x.resume('draw', replay=False)
    x.label('skip')
    x.emit(H('61'))
    x.resume('draw', replay=False)
    x.label('count')
    x.emit(bytes(4+4096*4))
    x.label('end')


@feature('spawn_cloak', b'.spcloak', {
    'owner': (0x7077FD, '899ed4020000'),
    'manager': (0x707B23, '55e83701fbff'),
})
def spawn_cloak(x):
    # Detach(false) is a visibility change. Real deletion must still unlink.
    x.label('owner')
    x.emit(H('807c242800'))
    x.branch(Z, 'keep')
    x.resume('owner')
    x.label('keep')
    x.resume('owner', replay=False)
    x.label('manager')
    x.emit(H('807c242800'))
    x.branch(NZ, 'unlink')
    # The owner's own visibility notification reaches its manager too.
    # UnlinkPointer(owner) destroys even docked aircraft and resets the attack.
    x.emit(H('396924'))
    x.branch(Z, 'preserve')
    x.emit(H('60 8b4148 8b513c'))
    x.label('loop')
    x.emit(H('48'))
    x.branch(H('0f88'), 'other')
    x.emit(H('8b1c82 392b'))
    x.branch(NZ, 'loop')
    x.emit(H('61'))
    x.label('preserve')
    x.jump(0x707b29)
    x.label('other')
    x.emit(H('61'))
    x.label('unlink')
    x.emit(H('55'))
    x.call(0x6b7c60)
    x.jump(0x707b29)


@feature('missile_waypoint', b'.mslcell', {'order': (0x6b7b90,'8b4424048b5168')})
def missile_waypoint(x):
    # Freeze the current cell for mobile air targets, never their destination.
    x.label('order')
    x.emit(H('60 8b4128 85c0'))
    x.branch(Z, 'done')
    x.emit(H('80b8680d000000'))
    x.branch(Z, 'done')
    x.emit(H('8b742424 85f6'))
    x.branch(Z, 'done')
    x.emit(H('f6461404'))
    x.branch(Z, 'done')
    # Only grounded targets can be used to redirect a surface attack.
    x.emit(H('8b06 8bce ff5054 84c0'))
    x.branch(NZ, 'done')
    x.emit(H('8b06 8bce ff502c 83f802'))
    x.branch(Z, 'cell')
    # Non-AircraftClass jumpjets use the Jumpjet locomotor.
    x.emit(H('8b8674060000 3d00000100'))
    x.branch(H('0f82'), 'done')
    x.emit(H('813868cd7e00'))
    x.branch(NZ, 'done')
    x.label('cell')
    x.emit(H('8b06 8bce ff90bc010000 85c0'))
    x.branch(Z, 'done')
    x.emit(H('89442424'))
    x.label('done')
    x.emit(H('61'))
    x.resume('order')


@feature('ai_airstrike_stop', b'.aistop', {'check': (0x6fc356,'8a8742010000')})
def ai_airstrike_stop(x):
    fn = append_function(x, 'airstrike')
    x.label('check')
    x.emit(H('60 57 56'))
    x.call(fn)
    x.emit(H('83c408 85c0 61'))
    x.branch(Z, 'native')
    x.jump(0x6fc0df)
    x.label('native')
    x.resume('check')


@feature('shift_limit', b'.shlimit', {'count': (0x50b3cb, '89442410 8bd8')})
def shift_limit(x):
    # Factory::Count includes the current object, which already contributes
    # to the house's live count. Remove exactly that one duplicate.
    x.label('count')
    x.emit(H('85c0'))
    x.branch(H('0f8e'), 'done')
    x.emit(H('83beb803000000'))
    x.branch(H('0f8e'), 'done')
    x.emit(H('8b4f58 85c9'))
    x.branch(Z, 'done')
    x.emit(H('80b9cc03000000'))  # Techno::CountedAsOwned
    x.branch(Z, 'done')
    x.emit(H('50 8b11 ff9284000000 3bc6 58'))
    x.branch(NZ, 'done')
    x.emit(H('48'))
    x.label('done')
    x.resume('count')


@feature('upgrade_limit', b'.uplimit', {
    'menu': (0x4f820a,'e8d178faff'), 'queue': (0x50b564,'50 8d8d00550000'),
})
def upgrade_limit(x):
    fn = append_function(x, 'upgrade')
    for name, reg in [('menu','57'), ('queue','56')]:
        x.label(name)
        if name == 'queue':
            x.emit(x.sites[name][1])
        x.call(0x49fae0)
        x.emit(H('60 50'+reg+'55'))
        x.call(fn)
        x.emit(H('83c40c 8944241c 61'))
        x.jump(0x4f820f if name=='menu' else 0x50b648)


@feature('super_limits', b'.swlimit', {
    'icon': (0x6a99ac,'e82f2502008944243832db'),
    'grant': (0x6cb583,'8b51603ac3'),
    'init': (0x6cafb8,'895e38 895e48'), 'lost': (0x6cb7ba,'88416f88416d'),
    'ready': (0x6cc360,'8a417084c0'), 'click': (0x6cb920,'83ec105356'),
    'launch': (0x6cc390,'81ecd4010000'),
})
def super_limits(x):
    fn = append_function(x, 'limits')
    # Grant copies Type+60 into +3c. Only replace this unused value for
    # weapons that have a per-grant limit. Leave the lifetime counter alone.
    x.label('grant')
    x.emit(H('60 6a02 56'))
    x.call(fn)
    x.emit(H('83c408 85c0 61'))
    x.branch(Z, 'original_grant')
    x.emit(H('33d2 3ac3'))
    x.resume('grant', replay=False)
    x.label('original_grant')
    x.resume('grant')
    # The sidebar has its own ready/clock path separate from CanFire.
    x.label('icon')
    x.emit(H('60 6a00 51'))
    x.call(fn)
    x.emit(H('83c408 85c0 61'))
    x.branch(Z, 'dark')
    x.call(0x6cbee0)
    x.emit(H('89442438 32db'))
    x.resume('icon', replay=False)
    x.label('dark')
    x.emit(H('33c0 89442438 89442440 88442414 b301'))
    x.resume('icon', replay=False)
    x.label('init')
    x.emit(H('895e3c 895e44'))
    x.resume('init')
    x.label('lost')
    x.emit(H('c7413c00000000'))
    x.resume('lost')
    for name in ('ready','click','launch'):
        x.label(name)
        x.emit(H('60 6a01 51' if name=='launch' else '60 6a00 51'))
        x.call(fn)
        x.emit(H('83c408 85c0 61'))
        x.branch(NZ, name+'_ok')
        x.emit(H('33c0 c3' if name=='ready' else '33c0 c20800'))
        x.label(name+'_ok')
        x.resume(name)
