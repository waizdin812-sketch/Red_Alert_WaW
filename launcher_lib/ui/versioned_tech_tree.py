"""A stable embedded page with version-scoped, asynchronously loaded resources."""
import copy
import logging
from pathlib import Path
import tempfile
from types import SimpleNamespace

from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
from launcher_lib.core.background_assets import BackgroundAssets


def resource_stamp(root, version=''):
    """Cheap metadata check for the installed version and its MIX archives."""
    root = Path(root)
    version_file = root / 'version.txt'
    try:
        disk_version = version_file.read_text(encoding='utf-8').strip()
    except OSError:
        disk_version = ''
    paths = set(root.glob('*.mix')) | set(root.glob('*.MIX'))
    files = []
    for path in sorted(paths):
        try:
            stat = path.stat()
            files.append((path.name.lower(), stat.st_size, stat.st_mtime_ns,
                          stat.st_ctime_ns))
        except FileNotFoundError:
            files.append((path.name.lower(), None))
    return str(version), disk_version, tuple(files)


def load_database_snapshot(root, paths):
    # An isolated owner preserves the launcher's resource readers
    # without mutating resources already in use by other launcher features.
    from launcher_lib.core.init_mixin import InitMixin
    from launcher_lib.utils.mix_resources import get_mix_audio_library
    source = InitMixin()
    source.realpath = str(root)
    source.paths = copy.copy(paths)
    for attr in ('mixfile', 'langfile', 'mix95file', 'language_mix',
                 'ra2_mix', 'ra2md_mix'):
        path = Path(getattr(source.paths, attr))
        if not path.is_absolute():
            setattr(source.paths, attr, str(Path(root) / path))
    # Version switching may preserve older file timestamps. Never reuse the
    # launcher's mtime-only pickle caches for a version reload, or race startup
    # cache writes; these temporary indexes are discarded after preparation.
    with tempfile.TemporaryDirectory(prefix='waw-tech-tree-') as cache:
        source.paths.temp_dir = cache
        source.paths.cache_file = str(Path(cache) / 'resources.pkl')
        source._init_mix_placeholders()
        # Root INIs/CSFs may be stale exports from another version. The version
        # database describes the installed MIX, not those debugging overrides.
        source._init_mix_data()
        if source.rulesmd_value is None:
            raise RuntimeError('本地游戏资源尚未安装完整')
        sequence = [m for m in (source.mix95, source.mix_cameo, source.mix_cameomd,
                    source.mix_local, source.mix_localmd,
                    source.mix_conquer, source.mix_conqmd) if m is not None]
        context = SimpleNamespace(
            rulesmd_value=source.rulesmd_value, csf_value=source.csf_value,
            artmd_value=source.artmd_value, mix95=source.mix95,
            mix_cameo=source.mix_cameo, mix_cameomd=source.mix_cameomd,
            mix_sequence_list=sequence, unittem_pal=source.unittem_pal,
            cameo_pal=source.cameo_pal, voxels_vpl=source.voxels_vpl,
            _icon_cache={}, _model_cache={})
        try:
            context.audio_library = get_mix_audio_library(source.mix_lang)
            context.sound_rules = source.mix99.findini('soundmd.ini')
        except Exception:
            logging.exception('Tech tree audio unavailable')
            context.audio_library, context.sound_rules = None, {}
        from launcher_lib.ui.ai_trigger_model import parse_ai_ini
        try:
            entry = source.mix99.hash_map[source.mix99.filename_to_key('aimd.ini')]
            ai_rules = parse_ai_ini(bytes(source.mix99.read(entry)))
        except (KeyError, ValueError):
            logging.exception('Tech tree AI rules unavailable')
            ai_rules = {}
        return context, ai_rules


class VersionedTechTreePage(QWidget):
    def __init__(self, owner):
        super().__init__()
        self.setWindowTitle('WAW数据库')
        self.owner = owner
        self.displayed_stamp = None
        self._loading = False
        self._tree_window = None
        self._visual_metrics = None
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self.status = QLabel('正在加载当前版本科技树…', self)
        self._layout.addWidget(self.status)
        self.retry = QPushButton('重新加载', self)
        self.retry.clicked.connect(self.ensure_current)
        self.retry.hide()
        self._layout.addWidget(self.retry)

    def _stamp(self):
        return resource_stamp(self.owner.realpath,
                              getattr(self.owner, 'current_version', ''))

    def ensure_current(self):
        stamp = self._stamp()
        if (not getattr(self.owner, '_version_switch_in_progress', False)
                and stamp == self.displayed_stamp):
            if self._tree_window is not None:
                self._tree_window.show()
            self.status.hide()
            self.retry.hide()
            return
        if self._tree_window is not None:
            self._tree_window.hide()
        self.status.show()
        self.retry.hide()
        if getattr(self.owner, '_version_switch_in_progress', False):
            self.status.setText('版本正在切换，请完成后重新进入科技树。')
            self.retry.show()
            return
        if self._loading:
            return
        self.status.setText('正在加载当前版本科技树…')
        self._loading = True
        root, paths = self.owner.realpath, self.owner.paths
        BackgroundAssets(self, lambda: load_database_snapshot(root, paths),
                         lambda value, error: self._loaded(stamp, value, error),
                         'TechTreeResources')

    def _loaded(self, stamp, value, error):
        self._loading = False
        if (getattr(self.owner, '_version_switch_in_progress', False)
                or stamp != self._stamp()):
            self.ensure_current()
            return
        if error is not None:
            self.status.setText(f'科技树加载失败：{error}')
            self.retry.show()
            return
        from launcher_lib.ui.tech_tree_viewer import TechTreeWindow
        from launcher_lib.ui.waw_database import WAWDatabaseWindow
        from launcher_lib.core.helpers import set_context
        context, ai_rules = value
        try:
            set_context(cameo_pal=context.cameo_pal)
            tree = TechTreeWindow(
                context.rulesmd_value, context.csf_value,
                icon_loader=lambda uid: WAWDatabaseWindow._get_unit_icon(context, uid),
                database_context=context, game_root=self.owner.realpath,
                ai_rules=ai_rules)
        except Exception as exc:
            logging.exception('Tech tree construction failed')
            self.status.setText(f'科技树加载失败：{exc}')
            self.retry.show()
            return
        old = self._tree_window
        self._tree_window = tree
        self._layout.addWidget(tree)
        tree.show()
        self.displayed_stamp = stamp
        self.status.hide()
        self.retry.hide()
        if old is not None:
            self._layout.removeWidget(old)
            old.close()
            old.deleteLater()
        if self._visual_metrics is not None:
            tree.apply_visual_metrics(self._visual_metrics)
        refresh = getattr(self.owner, '_schedule_screen_height_page_visual_scaling', None)
        if callable(refresh):
            refresh()
        logging.info('[TechTree] loaded version=%s', stamp[:2])

    def apply_visual_metrics(self, metrics):
        self._visual_metrics = metrics
        if self._tree_window is not None:
            self._tree_window.apply_visual_metrics(metrics)

    def relayout_for_size(self, size):
        if self._tree_window is not None:
            self._tree_window.relayout_for_size(size)
