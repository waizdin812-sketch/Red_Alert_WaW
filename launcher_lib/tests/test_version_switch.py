"""Regression coverage for versioned split MIX cache handling."""

import json
import shutil
import zipfile
import pytest

from launcher_lib.core.helpers import mergeFile, save_manifest
from launcher_lib.core import game_update_mixin as update_module
from launcher_lib.core.game_update_mixin import GameUpdateMixin


@pytest.fixture(autouse=True)
def isolate_install_destination(tmp_path, monkeypatch):
    # The installer writes relative destinations into the current directory.
    # Never allow synthetic test archives to overwrite the developer's game.
    game_root = tmp_path / 'game_root'
    game_root.mkdir()
    monkeypatch.chdir(game_root)


def test_split_mix_is_materialized_and_can_be_manifested_for_switch(tmp_path):
    cache = tmp_path / "release"
    cache.mkdir()
    version = "1.42.0.0"
    chunks = [b"first", b"second", b"third"]
    for index, data in enumerate(chunks, 1):
        (cache / f"expandmd99_{index}.mix_{version}").write_bytes(data)

    mergeFile(str(cache), "expandmd99", version)
    merged = cache / "expandmd99.mix"
    assert merged.read_bytes() == b"".join(chunks)

    versioned = cache / f"expandmd99.mix_{version}"
    shutil.copyfile(merged, versioned)
    save_manifest(str(cache), ["expandmd99.mix"], version)
    manifest = json.loads((cache / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["files"]["expandmd99.mix"]
    assert versioned.read_bytes() == merged.read_bytes()


def test_update_install_persists_merged_mix_in_version_cache(tmp_path, monkeypatch):
    version = "1.42.0.0"
    for index, data in enumerate((b"a", b"b"), 1):
        (tmp_path / f"expandmd99_{index}.mix_{version}").write_bytes(data)

    class Progress:
        def setProperty(self, *_args):
            pass

    class Label:
        def setText(self, *_args):
            pass

    monkeypatch.setattr(update_module.QApplication, "processEvents", staticmethod(lambda: None))
    game = GameUpdateMixin.__new__(GameUpdateMixin)
    game._run_update_file_work_synchronously = True
    game._game_update_is_updated_music_mix = lambda _source, _destination: False
    game._enable_music_after_mix_update = lambda: None
    game._game_update_install_files(
        ["expandmd99_1.mix", "expandmd99_2.mix"],
        str(tmp_path), version, Progress(), Label(),
        copy_func=shutil.copyfile,
    )

    merged = tmp_path / "expandmd99.mix"
    cached = tmp_path / f"expandmd99.mix_{version}"
    assert merged.read_bytes() == b"ab"
    assert cached.read_bytes() == b"ab"
    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert "expandmd99.mix" in manifest["files"]


def test_update_install_persists_files_extracted_from_zip(tmp_path, monkeypatch):
    version = "1.42.0.0"
    archive_path = tmp_path / f"expandmd99.zip_{version}"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("expandmd99.mix", b"official mix")
        archive.writestr("rules/official.ini", b"official rules")

    class Progress:
        def setProperty(self, *_args):
            pass

    class Label:
        def setText(self, *_args):
            pass

    monkeypatch.setattr(update_module.QApplication, "processEvents", staticmethod(lambda: None))
    game = GameUpdateMixin.__new__(GameUpdateMixin)
    game._run_update_file_work_synchronously = True
    game._game_update_is_updated_music_mix = lambda _source, _destination: False
    game._enable_music_after_mix_update = lambda: None
    game._game_update_install_files(
        ["expandmd99.zip"], str(tmp_path), version, Progress(), Label(),
        copy_func=shutil.copyfile,
    )

    assert (tmp_path / "expandmd99.mix").read_bytes() == b"official mix"
    assert (tmp_path / f"expandmd99.mix_{version}").read_bytes() == b"official mix"
    assert (tmp_path / "rules" / "official.ini").read_bytes() == b"official rules"
    assert (tmp_path / "rules" / f"official.ini_{version}").read_bytes() == b"official rules"
    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert {"expandmd99.mix", "rules/official.ini"}.issubset(manifest["files"])
