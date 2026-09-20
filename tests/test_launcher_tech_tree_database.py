import sys
import os
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt5 import QtWidgets


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def test_launcher_database_property_builds_cached_tech_tree(monkeypatch):
    from launcher_lib.core.init_mixin import InitMixin
    import launcher_lib.ui.tech_tree_viewer as viewer

    created = []

    class FakeTechTreeWindow:
        def __init__(self, rules, csf, **kwargs):
            self.rules = rules
            self.csf = csf
            self.kwargs = kwargs
            created.append(self)

    monkeypatch.setattr(viewer, 'TechTreeWindow', FakeTechTreeWindow)
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    launcher = SimpleNamespace(
        rulesmd_value={'general': {}},
        csf_value={'name:test': {'text': 'Test'}},
        artmd_value={'test': {'image': 'testicon'}},
        mix95=object(),
        mix_cameo=object(),
        mix_cameomd=object(),
        mix_local=object(),
        mix_localmd=object(),
        mix_conquer=object(),
        mix_conqmd=object(),
        mix_lang=None,
        unittem_pal=b'palette',
        voxels_vpl=b'vpl',
        _waw_database_window=None,
    )
    launcher._init_mix_data = lambda: None

    first = InitMixin.waw_database_window.fget(launcher)
    second = InitMixin.waw_database_window.fget(launcher)

    assert first is second
    assert len(created) == 1
    assert first.rules is launcher.rulesmd_value
    assert first.csf is launcher.csf_value
    context = first.kwargs['database_context']
    assert context.rulesmd_value is launcher.rulesmd_value
    assert context.artmd_value is launcher.artmd_value
    assert context.mix_sequence_list == [
        launcher.mix95, launcher.mix_cameo, launcher.mix_cameomd,
        launcher.mix_local, launcher.mix_localmd,
        launcher.mix_conquer, launcher.mix_conqmd,
    ]
    assert callable(first.kwargs['icon_loader'])


def test_reload_mix_after_download_refreshes_cameo_palette_context(monkeypatch):
    from launcher_lib.core import init_mixin

    calls = []

    class Launcher(init_mixin.InitMixin):
        _mix_local_loaded = True
        _mix_local = object()
        _mix_localmd_loaded = True
        _mix_localmd = object()
        _mix_conquer_loaded = True
        _mix_conquer = object()
        _mix_conqmd_loaded = True
        _mix_conqmd = object()
        _mix_cache_loaded = True
        _mix_cache = object()
        _unittem_pal = object()
        _cameo_pal = object()
        _voxels_vpl = object()
        _waw_database_window = object()

        def _init_mix_data(self):
            self._cameo_pal = object()

    launcher = Launcher()
    monkeypatch.setattr(init_mixin, 'set_context',
                        lambda **kwargs: calls.append(kwargs))
    launcher._reload_mix_after_download()

    assert calls == [{'cameo_pal': launcher.cameo_pal}]
