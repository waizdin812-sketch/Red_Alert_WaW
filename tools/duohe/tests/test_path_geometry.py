from dataclasses import dataclass


@dataclass
class S:
    x: int; y: int; ox: int; oy: int; lm: int; um: int; ue: int; enabled: int = 0; adjust: int = 0


def legal(s):
    a = s.adjust
    if s.enabled:
        if s.x + s.y >= s.ox + s.oy * 2 + 4 + a:
            return False
        a += 1
    d = s.x + s.y
    if d <= s.ox + s.oy * 2 + a:
        return False
    if d > s.ox + (s.oy + s.ue) * 2 + 2 + a:
        return False
    if s.x - s.y >= (s.lm + s.um) * 2 - s.ox:
        return False
    if s.y - s.x >= s.ox - s.lm * 2:
        return False
    return True


def test_snapshot_predicate_boundaries_and_adjustment():
    base = S(8, 8, 4, 4, 0, 20, 4)
    assert legal(base)
    assert not legal(S(4, 4, 4, 4, 0, 20, 4))
    assert not legal(S(100, 8, 4, 4, 0, 20, 4))
    assert legal(S(8, 8, 4, 4, 0, 20, 4, 1, 2))


def test_snapshot_is_value_only():
    before = S(8, 8, 4, 4, 0, 20, 4)
    copy = S(**before.__dict__)
    legal(copy)
    assert copy == before
