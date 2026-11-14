"""Source and frozen builds must resolve and decode the same flag assets."""
import os
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt5.QtWidgets import QApplication
from launcher_lib.ui import tech_tree_viewer as viewer


def test_frozen_prefers_game_root_over_module_directory(monkeypatch, tmp_path):
    flags = tmp_path / 'game/image/flag'
    flags.mkdir(parents=True)
    monkeypatch.setattr(viewer, '__file__', str(tmp_path / '_internal/launcher_lib/ui/tech_tree_viewer.py'))
    monkeypatch.setattr(viewer.sys, 'frozen', True, raising=False)
    monkeypatch.setattr(viewer.sys, 'executable', str(tmp_path / 'game/StartGame.exe'))
    assert viewer.flag_directory(tmp_path / 'game') == flags


def test_frozen_reads_external_flag_and_decodes_background(monkeypatch, tmp_path):
    root = Path(__file__).resolve().parents[1]
    # Model __file__ as PyInstaller's module path; the real project assets stand
    # in for the bundle's image/flag data directory.
    monkeypatch.setattr(viewer.sys, 'frozen', True, raising=False)
    monkeypatch.setattr(viewer.sys, 'executable', str(tmp_path / 'StartGame.exe'))
    import shutil
    expected = tmp_path / 'image/flag'
    expected.mkdir(parents=True)
    original = next((root / 'image/flag').glob('*_large.png'))
    shutil.copy2(original, expected / original.name)
    monkeypatch.setattr(viewer.sys, '_MEIPASS', str(tmp_path / '_internal'), raising=False)
    flags = viewer.flag_directory(tmp_path)
    assert flags == expected
    app = QApplication.instance() or QApplication([])
    flag = next(flags.glob('*_large.png'))
    backdrop = viewer.Backdrop(flag_path=str(flag))
    assert not backdrop._background().isNull()
    backdrop.close()


def test_spec_includes_flags(tmp_path):
    root = Path(__file__).resolve().parents[1]
    # Execute the spec with stubbed build operations, checking the actual data
    # mapping rather than a substring that could be present only in comments.
    captured = {}
    class Analysis:
        def __init__(self, *args, **kwargs):
            captured.update(kwargs)
            self.pure, self.scripts, self.binaries, self.datas = [], [], [], []
    namespace = dict(SPECPATH=str(root), Analysis=Analysis,
                     PYZ=lambda *a, **k: None, EXE=lambda *a, **k: None,
                     COLLECT=lambda *a, **k: type('Collection', (), {'name': str(tmp_path / 'dist')})())
    exec(compile((root / 'WAWlauncher.spec').read_text(encoding='utf-8'),
                 'WAWlauncher.spec', 'exec'), namespace)
    assert not any('startup_intro' in source or source == str(root / 'image/flag')
                   for source, destination in captured['datas'])
    assert (tmp_path / 'dist/image/flag').is_dir()
    assert (tmp_path / 'dist/image/startup_intro.mp4').is_file()
    assert (tmp_path / 'dist/image/startup_intro.png').is_file()
