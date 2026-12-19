import ast
import io
import logging
from pathlib import Path
from types import SimpleNamespace

import pytest

from launcher_lib.core.session_log import RoutineDiagnosticFilter


@pytest.mark.parametrize('path', ['', 'C:/music/custom.mp3'])
def test_custom_music_dialog_logs_without_formatting_errors(tmp_path, path):
    source = Path('launcher_lib/core/music_mixin.py').read_text(encoding='utf-8-sig')
    method = next(node for node in ast.walk(ast.parse(source))
                  if isinstance(node, ast.FunctionDef) and node.name == 'switch_muisc')
    stream = io.StringIO()
    logger = logging.Logger('custom-music-regression', logging.INFO)
    handler = logging.StreamHandler(stream)
    handler.addFilter(RoutineDiagnosticFilter())
    logger.addHandler(handler)
    errors = []
    calls = []
    playlist = SimpleNamespace(
        addMedia=lambda value: calls.append(('add', value)),
        setPlaybackMode=lambda value: None,
        currentMedia=lambda: 'custom-media',
        mediaCount=lambda: 1,
        setCurrentIndex=lambda value: calls.append(('index', value)))
    player = SimpleNamespace(playlist=lambda: playlist, play=lambda: calls.append('play'))
    owner = SimpleNamespace(
        playerlist=playlist, player=player, music_state=0,
        music_state_path=tmp_path / 'music_state',
        user_config=SimpleNamespace(set=lambda *args: None, save_if_dirty=lambda: None))
    namespace = dict(
        logging=logger, log_info=lambda *args, **kwargs: None,
        log_warning=lambda *args: None, log_error=lambda *args: None,
        error_msg=errors.append,
        QtWidgets=SimpleNamespace(QFileDialog=SimpleNamespace(
            getOpenFileName=lambda *args: (path, ''))),
        QUrl=SimpleNamespace(fromLocalFile=lambda value: value),
        QtMultimedia=SimpleNamespace(QMediaContent=lambda value: value,
                                    QMediaPlaylist=SimpleNamespace(Loop=1)))
    exec(compile(ast.Module(body=[method], type_ignores=[]), '<custom music>', 'exec'), namespace)
    namespace['switch_muisc'](owner)
    assert errors == []
    if path:
        assert 'play' in calls
        assert path in stream.getvalue()
        assert owner.music_state_path.read_text() == '1'
    else:
        assert calls == []
        assert owner.music_state == 0
        assert not owner.music_state_path.exists()
