"""Version-scoped asynchronous database loading, including stale completions."""
import os
import threading
import time
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt5 import QtCore, QtWidgets

from launcher_lib.ui import versioned_tech_tree as db


def pump(app, predicate):
    deadline = time.monotonic() + 4
    while not predicate() and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.005)
    assert predicate()


def test_stamp_detects_version_files_and_same_version_resource_changes(tmp_path):
    (tmp_path / 'version.txt').write_text('A')
    mix = tmp_path / 'expandmd99.mix'
    mix.write_bytes(b'old')
    before = db.resource_stamp(tmp_path, 'A')
    assert before == db.resource_stamp(tmp_path, 'A')
    mix.write_bytes(b'new-version')
    assert db.resource_stamp(tmp_path, 'A') != before
    before = db.resource_stamp(tmp_path, 'A')
    (tmp_path / 'version.txt').write_text('B')
    assert db.resource_stamp(tmp_path, 'A') != before


def test_page_reloads_on_entry_and_discards_old_worker(monkeypatch, tmp_path):
    from launcher_lib.ui import tech_tree_viewer
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    owner = SimpleNamespace(realpath=str(tmp_path), paths=object(), current_version='A')
    entered, release = threading.Event(), threading.Event()
    calls, built = [], []
    def load(root, paths):
        calls.append(threading.get_ident())
        if len(calls) == 1:
            entered.set()
            assert release.wait(4)
        context = SimpleNamespace(rulesmd_value={'generation': len(calls)},
                                  csf_value={}, cameo_pal=None)
        return context, {}
    class Tree(QtWidgets.QWidget):
        def __init__(self, rules, csf, **kwargs):
            super().__init__()
            self.rules = rules
            built.append(rules)
        def apply_visual_metrics(self, metrics):
            pass
    monkeypatch.setattr(db, 'load_database_snapshot', load)
    monkeypatch.setattr(tech_tree_viewer, 'TechTreeWindow', Tree)
    page = db.VersionedTechTreePage(owner)
    page.show()
    heartbeat = []
    timer = QtCore.QTimer()
    timer.timeout.connect(lambda: heartbeat.append(True))
    timer.start(5)
    try:
        page.ensure_current()
        pump(app, lambda: entered.is_set() and len(heartbeat) >= 3)
        assert page.displayed_stamp is None
        owner.current_version = 'B'
        page.ensure_current()
        release.set()
        pump(app, lambda: page.displayed_stamp is not None)
        assert page.displayed_stamp[0] == 'B'
        assert len(calls) == 2 and len(built) == 1
        assert all(ident != threading.get_ident() for ident in calls)
        page.ensure_current()
        assert len(calls) == 2
        owner.current_version = 'C'
        page.ensure_current()
        pump(app, lambda: page.displayed_stamp[0] == 'C')
        assert len(calls) == 3 and len(built) == 2
        assert page._tree_window.rules['generation'] == 3
    finally:
        release.set()
        timer.stop()
        page.close()


def test_failed_reload_does_not_mark_new_version_as_displayed(monkeypatch, tmp_path):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    owner = SimpleNamespace(realpath=str(tmp_path), paths=None, current_version='B')
    page = db.VersionedTechTreePage(owner)
    stamp = page._stamp()
    page._loading = True
    page._loaded(stamp, None, RuntimeError('bad MIX'))
    assert page.displayed_stamp is None
    assert 'bad MIX' in page.status.text()
    assert not page.retry.isHidden()
    page.close()
