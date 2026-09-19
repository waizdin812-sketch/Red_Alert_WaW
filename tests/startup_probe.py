"""Manual GUI smoke test: conda run -n waw2 python -m tests.startup_probe.

Run from the repository root. Network/background game services are disabled;
timings are source-run measurements, not packaged cold-start benchmarks.
"""
import json
import time
import cProfile
import pstats
import os
import sys
from contextlib import ExitStack
from unittest.mock import patch

import WAWlauncher as launcher
from PyQt5 import QtCore, QtWidgets


def main():
    QtWidgets.QApplication.setHighDpiScaleFactorRoundingPolicy(
        QtCore.Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling, True)
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps, True)
    app = QtWidgets.QApplication([])
    live = bool(os.environ.get('WAW_PROBE_LIVE'))
    with ExitStack() as patches:
        if not live:
            for method in ('_init_data_and_threads', '_start_deferred_mix_loading', '_ensure_bulletin_loaded'):
                patches.enter_context(patch.object(launcher.Window, method))
        started = time.perf_counter()
        profiler = cProfile.Profile()
        if os.environ.get('WAW_PROFILE_STARTUP'):
            profiler.enable()
        style_costs = {}
        style_starts = {}
        def profile_styles(frame, event, arg):
            if event not in ('c_call', 'c_return'):
                return
            if getattr(arg, '__name__', '') != 'setStyleSheet':
                return
            key = (os.path.basename(frame.f_code.co_filename), frame.f_lineno)
            if event == 'c_call':
                style_starts[key] = time.perf_counter()
            elif event == 'c_return' and key in style_starts:
                style_costs[key] = style_costs.get(key, 0) + time.perf_counter() - style_starts.pop(key)
        if os.environ.get('WAW_PROFILE_STYLES'):
            sys.setprofile(profile_styles)
        window = launcher.Window()
        if os.environ.get('WAW_PROFILE_STYLES'):
            sys.setprofile(None)
            print('STYLE_COSTS', sorted(style_costs.items(), key=lambda item: -item[1])[:15], flush=True)
        profiler.disable()
        if os.environ.get('WAW_PROFILE_STARTUP'):
            pstats.Stats(profiler).strip_dirs().sort_stats('tottime').print_stats(22)
        init_finished = time.perf_counter()
        window.show()
        print('PROBE_INIT', round(init_finished - started, 4), flush=True)
        print('PROBE_SHOW_ONLY', round(time.perf_counter() - init_finished, 4), flush=True)
        print('PROBE_TOTAL_INIT', window._timings['total_init'], flush=True)
        window._timings['show_call'] = time.perf_counter() - init_finished
        window._timings['total_to_show'] = time.perf_counter() - launcher._launch_perf_start
        window.print_timing_stats()
        print('PROBE_SHOW', round(time.perf_counter() - started, 4), flush=True)
        keys = ('0_imports', '0c_application_setup', '5_ui_components',
                '5f_page_controllers', '11_media_and_homepage')
        print('PROBE_TIMINGS', json.dumps({k: window._timings[k] for k in keys}), flush=True)
        print('PROBE_DETAILS', json.dumps({k:v for k,v in window._timings.items()
              if k.startswith(('5.5', '11'))}), flush=True)
        assert not window._native_page_controllers_ready
        assert window._today_music_player_ready
        assert window._homepage_playback_pending

        def inspect_pages():
            try:
                for page in (window.ui.tab_7, window.ui.tab_5, window.ui.tab_4, window.ui.tab_6):
                    window.ui.tabWidget.setCurrentWidget(page)
                    app.processEvents()
                window._cache_update_window_call('modify_switch_version', '1.9.4.1')
                window.ui.tabWidget.setCurrentIndex(window._game_update_tab_index)
                app.processEvents()
                assert '1.9.4.1' in window.update_game_ui.label_9.text()
                window.ui.tabWidget.setCurrentIndex(0)
                print('PROBE_LAZY', sorted(window._native_page_controllers_ready), flush=True)
                print('PROBE_PLAYBACK', window._music_autoplay_ready,
                      bool(getattr(window, '_homepage_frame_player', None)), flush=True)
                print('PROBE_DEFERRED', window._timings.get('post_show_homepage_playback'), flush=True)
            finally:
                window.player.stop()
                media = getattr(window, '_homepage_frame_player', None)
                if media is not None:
                    media.stop()
                if live:
                    window.close()
                else:
                    window.hide()
                app.quit()

        QtCore.QTimer.singleShot(2500, inspect_pages)
        app.exec_()


if __name__ == '__main__':
    main()
