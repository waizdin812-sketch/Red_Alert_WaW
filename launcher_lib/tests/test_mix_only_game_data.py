"""Loose root exports must never become launcher game data."""
from launcher_lib.core.config import PathConfig
from launcher_lib.core.init_mixin import InitMixin


def test_loose_root_ini_cannot_replace_missing_mix(tmp_path):
    (tmp_path / 'rulesmd.ini').write_text('[FakeUnit]\nTechLevel=99\n')
    (tmp_path / 'artmd.ini').write_text('[FakeArt]\nImage=wrong\n')
    (tmp_path / 'aimd.ini').write_text('[FakeAI]\n0=wrong\n')
    source = InitMixin()
    source.realpath = str(tmp_path)
    source.paths = PathConfig()
    for attr in ('mixfile', 'langfile', 'mix95file'):
        setattr(source.paths, attr, str(tmp_path / getattr(source.paths, attr)))
    source.paths.temp_dir = str(tmp_path / 'cache')
    source.paths.cache_file = str(tmp_path / 'cache' / 'mix.pkl')
    source._init_mix_placeholders()
    source._init_mix_data()
    assert source.rulesmd_value is None
    assert source.artmd_value is None
    assert source.csf_value is None
    assert (tmp_path / 'rulesmd.ini').read_text() == '[FakeUnit]\nTechLevel=99\n'
