"""Native launcher smoke check using installed resources, without joining a server.

Run with: conda run -n waw2 python tools/check_room_record_ui.py
Screenshots are written to a fresh temporary directory, not the repository.
"""

import json
import logging
from pathlib import Path
import tempfile
import traceback

from PyQt5 import QtCore, QtWidgets

from WAWlauncher import Window
from launcher_lib.core.config import PathConfig
from launcher_lib.ui.multiplayer_window import MultiPlayerWindow


def main():
    QtWidgets.QApplication.setHighDpiScaleFactorRoundingPolicy(
        QtCore.Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling, True)
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps, True)
    app = QtWidgets.QApplication([])
    output = Path(tempfile.mkdtemp(prefix='waw-responsive-'))
    result = {'output': str(output), 'captures': [], 'errors': []}
    window = Window(paths=PathConfig())
    window.show()

    def finish():
        (output / 'result.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
        print(json.dumps(result, ensure_ascii=True), flush=True)
        window.close()
        app.quit()

    def step(index=0):
        try:
            if index == 0:
                mp = MultiPlayerWindow(
                    parent=window, map_value=window.map_value,
                    csf_value=window.csf_value, country_mapping=window.country_mapping,
                    mix_lang=window.mix_lang, mix99=window.mix99,
                    mix_localmd=window.mix_localmd, player_name='Layout check')
                window._multiplayer_window = mp
                mp._is_host = True
                mp._is_in_room = True
                # Rendering does not require discovery, ping or a CPU benchmark.
                mp._start_ping_timer = lambda: None
                mp._run_cpu_benchmark = lambda: None
                mp._populate_room_map_list()
                if mp._room_map_list.count():
                    mp._room_map_list.blockSignals(True)
                    mp._room_map_list.setCurrentRow(0)
                    mp._room_map_list.blockSignals(False)
                    mp._update_room_map_preview(0)
                mp._refresh_player_grid()
                window._embed_multiplayer_room()
            elif index in (1, 3, 5, 7):
                name = {1: 'room-normal', 3: 'room-maximized',
                        5: 'records-normal', 7: 'records-maximized'}[index]
                window.grab().save(str(output / (name + '.png')))
                result['captures'].append(name)
                if name.startswith('room'):
                    mp = window._multiplayer_window
                    def geometry(widget):
                        rect = widget.geometry()
                        return [rect.x(), rect.y(), rect.width(), rect.height()]

                    result[name] = [dict(width=w.width(), minimum=w.minimumWidth(),
                                         maximum=w.maximumWidth(), height=w.height())
                                    for w in (mp._speed_label, mp._funds_label, mp._troops_label)]
                    result[name + '-geometry'] = {
                        'page': geometry(mp._room_page),
                        'columns': geometry(mp._room_splitter),
                        'left-pane': geometry(mp._room_splitter._panes[0]),
                        'right-pane': geometry(mp._room_splitter._panes[1]),
                        'right-sections': geometry(mp._room_right_splitter),
                        'config': geometry(mp._room_config_scroll),
                        'config-header': geometry(mp._room_config_header_widget),
                    }
                    split_sizes = mp._room_right_splitter._splitter.sizes()
                    result[name + '-config-preview'] = split_sizes
                    result[name + '-combo-height'] = (
                        mp._slot_rows[0]['country_combo'].height())
                logging.info('[ResponsiveSmoke] %s window=%s', name, window.size())
            elif index == 2 or index == 6:
                window.showMaximized()
            elif index == 4:
                window.showNormal()
                records = window.record_system_window
                if records is None:
                    raise RuntimeError('Installed record resources unavailable')
                window._create_embed_page(records, window._personal_center_embed_layout,
                                          window._personal_center_embed_page, 'Record check')
                window._main_stack.setCurrentIndex(2)
            else:
                finish()
                return
            QtCore.QTimer.singleShot(1200, lambda: step(index + 1))
        except Exception:
            result['errors'].append(traceback.format_exc())
            finish()

    QtCore.QTimer.singleShot(1000, step)
    app.exec_()
    return int(bool(result['errors']))


if __name__ == '__main__':
    raise SystemExit(main())
