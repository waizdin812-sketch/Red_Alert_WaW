from pathlib import Path
from launcher_lib.core.patch import infantry_shield as shield
from launcher_lib.core.patch import infantry_shield_legacy_payload as legacy


def test_verified_installed_payload_can_upgrade(tmp_path, monkeypatch):
    original = shield.payload
    target = tmp_path / 'gamemd.exe'
    target.write_bytes(Path('gamemd.exe').read_bytes())
    # The repository executable already carries the previous shield image.
    monkeypatch.setattr(shield, 'payload', legacy)
    if not shield.is_applied(target):
        result = shield.apply(target)
        assert result['success'], result
    monkeypatch.setattr(shield, 'payload', original)
    result = shield.apply(target)
    assert result['success'], result
    assert shield.is_applied(target)
    assert shield.apply(target)['patches_applied'] == 0
    assert shield.remove(target)['success']
    assert not shield.is_applied(target)
    assert shield.apply(target)['success']
    assert shield.is_applied(target)


def test_payload_contains_new_field_names():
    for key in (b'InfantryShield\0', b'InfantryShieldPercent\0',
                b'InfantryShieldCapacity\0', b'InfantryShieldAnimation\0'):
        assert key in shield.payload.IMAGE
