import hashlib
from zizouqi.assets import AssetStore
from zizouqi.presentation import Sprites


def digest(image):
    data = image.bits()
    data.setsize(image.byteCount())
    return hashlib.sha256(bytes(data)).hexdigest()


def test_real_walk_frames_change_and_team_remap_is_distinct():
    store = AssetStore()
    sprites = Sprites(store)
    a = sprites.image('tany', 'walk', 2, .0, 0)
    b = sprites.image('tany', 'walk', 2, .2, 0)
    enemy = sprites.image('tany', 'walk', 2, .0, 1)
    assert not a.isNull() and not b.isNull()
    assert digest(a) != digest(b)
    assert digest(a) != digest(enemy)
    assert any(a.pixelColor(x,y).alpha() > 0
               for y in range(a.height()) for x in range(a.width()))
