# -*- coding: utf-8 -*-
"""音乐系统 Mixin

包含音乐播放、暂停、切换等功能。
"""
import os
import filecmp
import json
import logging
import subprocess
import time
import threading
import random
import re
from pathlib import Path

from PyQt5 import QtCore, QtGui, QtWidgets
try:
    from PyQt5 import QtMultimedia
except ImportError:
    QtMultimedia = None
from PyQt5.QtCore import QUrl, QTimer
from PyQt5.QtWidgets import QMessageBox, QLabel

from launcher_lib.core.helpers import error_msg, is_game_process_running
from launcher_lib.core.config import (
    GLOBAL_MIX_DATABASE_URL,
    GLOBAL_MUSIC_BAR_FRAME_BASE_HEIGHT,
    MUSIC_PLAYER_FRAME_BASE_HEIGHT,
    MUSIC_MARQUEE_VIEWPORT_BASE_HEIGHT,
    MUSIC_ICON_BASE_HEIGHT,
    MUSIC_BUTTON_BASE_SIZE,
    MUSIC_FADE_INTERVAL_MS,
)
from launcher_lib.core.logger import log_info, log_error, log_warning
from launcher_lib.utils.mix.names import (
    ensure_global_mix_database,
    resolve_mix_names,
)

_translate = QtCore.QCoreApplication.translate


class _GameProcessProbe(QtCore.QObject):
    finished = QtCore.pyqtSignal(bool)


class _GameProcessProbeJob(QtCore.QRunnable):
    def __init__(self, probe, game_root=None):
        super().__init__()
        self.probe = probe
        self.game_root = game_root

    def run(self):
        game_running = _game_process_running_for_music(self.game_root)
        try:
            self.probe.finished.emit(game_running)
        except (AttributeError, RuntimeError):
            # The window can be destroyed while the process probe is returning.
            pass


def _game_process_running_for_music(game_root=None):
    """Use the shared process detector; callers already run this in a worker."""
    return is_game_process_running(game_root=game_root)


class _HomepageFramePlayer(QtCore.QObject):
    """Loop an MP4 into a QLabel without relying on Qt's DirectShow codecs."""

    def __init__(self, media_path, label):
        super().__init__(label)
        import cv2

        self._cv2 = cv2
        self._label = label
        self._capture = cv2.VideoCapture(os.path.abspath(media_path))
        fps = self._capture.get(cv2.CAP_PROP_FPS) if self._capture.isOpened() else 0
        self._timer = QtCore.QTimer(self)
        self._timer.setTimerType(QtCore.Qt.PreciseTimer)
        self._timer.setInterval(max(1, round(1000 / (fps or 15))))
        self._timer.timeout.connect(self._next_frame)
        self._playing = False
        label.installEventFilter(self)

    def eventFilter(self, watched, event):
        if watched is self._label:
            if event.type() == QtCore.QEvent.Hide:
                self._timer.stop()
            elif event.type() == QtCore.QEvent.Show and self._playing:
                self._timer.start()
        return False

    def is_opened(self):
        return self._capture.isOpened()

    def play(self):
        if self.is_opened() and not self._playing:
            self._playing = True
            if self._label.isVisible() and not self._label.window().isMinimized():
                self._timer.start()
            # Keep the first frame available even before the window is shown.
            self._next_frame()

    def pause(self):
        self._playing = False
        self._timer.stop()

    def stop(self):
        self.pause()
        self._label.removeEventFilter(self)
        if self._capture.isOpened():
            self._capture.release()

    def _next_frame(self):
        ok, frame = self._capture.read()
        if not ok:
            self._capture.set(self._cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame = self._capture.read()
        if not ok:
            self.pause()
            logging.warning('[Homepage] OpenCV 无法继续读取默认 MP4')
            return
        # Qt converts BGR888 to a native pixmap synchronously. Keep the
        # OpenCV buffer alive until fromImage returns (including odd widths).
        fmt = getattr(QtGui.QImage, 'Format_BGR888', None)
        if fmt is None:  # Qt < 5.14
            frame = self._cv2.cvtColor(frame, self._cv2.COLOR_BGR2RGB)
            fmt = QtGui.QImage.Format_RGB888
        height, width = frame.shape[:2]
        image = QtGui.QImage(frame.data, width, height, frame.strides[0], fmt)
        self._label.setPixmap(QtGui.QPixmap.fromImage(image))


class _MarqueeTimer(QTimer):
    """Only move the title while its viewport is on screen."""

    def __init__(self, viewport, tick):
        super().__init__(viewport)
        self.setInterval(40)
        self.timeout.connect(tick)
        viewport.installEventFilter(self)
        if viewport.isVisible() and not viewport.window().isMinimized():
            self.start()

    def eventFilter(self, watched, event):
        if event.type() == QtCore.QEvent.Hide:
            self.stop()
        elif event.type() == QtCore.QEvent.Show:
            self.start()
        return False


class MusicMixin:
    """音乐系统相关方法的 Mixin"""

    @staticmethod
    def _update_game_music_state(self, game_running):
        """Record a game-process transition and return the required action."""
        if game_running == getattr(self, '_game_music_active', False):
            return 'no_change'
        self._game_music_active = game_running
        if game_running:
            self._game_music_user_enabled = bool(getattr(self, 'music_state', 0))
            return 'fade_out' if self._game_music_user_enabled else 'no_change'
        return ('fade_in' if getattr(self, '_game_music_user_enabled', False)
                else 'no_change')

    def _fade_music_volume(self, target, on_finished=None):
        current = int(self.player.volume())
        target = int(target)
        self._music_fade_target = target
        self._music_fade_callback = on_finished
        if not hasattr(self, '_music_fade_timer'):
            self._music_fade_timer = QTimer(self)
            self._music_fade_timer.setInterval(MUSIC_FADE_INTERVAL_MS)
            self._music_fade_timer.timeout.connect(self._music_fade_tick)
        self._music_fade_timer.start()

    def _music_fade_tick(self):
        current = int(self.player.volume())
        target = self._music_fade_target
        step = 5 if target > current else -5
        next_volume = target if abs(target - current) <= abs(step) else current + step
        self.player.setVolume(next_volume)
        if next_volume == target:
            self._music_fade_timer.stop()
            callback = self._music_fade_callback
            self._music_fade_callback = None
            if callback:
                callback()

    def _start_game_music_monitor(self):
        if hasattr(self, '_game_music_timer'):
            self._game_music_timer.stop()
        self._game_music_timer = QTimer(self)
        self._game_music_timer.setInterval(2000)
        self._game_music_timer.timeout.connect(self._check_game_music_state)
        self._game_process_probe = _GameProcessProbe()
        self._game_process_probe.finished.connect(self._apply_game_music_state)
        self._game_process_probe_running = False
        # Give startup media time to begin before the game-process monitor can
        # apply a fade-out based on a stale or unrelated game process.
        self._game_music_monitor_ready_at = time.monotonic() + 8.0
        self._game_music_timer.start()

    def _check_game_music_state(self):
        if time.monotonic() < getattr(self, '_game_music_monitor_ready_at', 0):
            return
        if self._game_process_probe_running:
            return
        self._game_process_probe_running = True
        QtCore.QThreadPool.globalInstance().start(
            _GameProcessProbeJob(
                self._game_process_probe,
                getattr(self, 'realpath', None)))

    def _apply_game_music_state(self, game_running):
        self._game_process_probe_running = False
        action = self._update_game_music_state(self, game_running)
        if action == 'fade_out':
            self._fade_music_volume(0, self.player.pause)
        elif action == 'fade_in':
            self.player.setVolume(0)
            self.player.play()
            self._fade_music_volume(100)

    @staticmethod
    def _music_track_title_from_name(name):
        base = Path(str(name or '')).stem
        return base or '暂无音乐'

    def _country_music_maps(self):
        """Build English/Chinese music maps from the single-player config."""
        mapping = getattr(self, 'country_mapping', {}) or {}
        english_to_chinese = {}
        chinese_to_english = {}
        for chinese, info in mapping.items():
            english = str(info.get('eng', '')).strip()
            if not english:
                continue
            english_to_chinese[english.casefold()] = str(chinese)
            chinese_to_english[str(chinese)] = english
        return english_to_chinese, chinese_to_english

    def _music_track_display_title(self, name):
        """Display the configured Chinese country name and archive suffix."""
        base = self._music_track_title_from_name(name)
        match = re.fullmatch(r'(.+?)(\d+)', base)
        stem, suffix = (match.group(1), match.group(2)) if match else (base, '')
        english_to_chinese, _ = self._country_music_maps()
        return english_to_chinese.get(stem.casefold(), stem) + suffix

    def _find_today_country_track_index(self, tracks, country_name):
        """Pick a random version of today's configured country track."""
        _, chinese_to_english = self._country_music_maps()
        target = chinese_to_english.get(str(country_name), str(country_name))
        if not target:
            return -1
        matching = []
        for index, track in enumerate(tracks):
            stem = self._music_track_title_from_name(track.get('name'))
            if stem.casefold() == target.casefold() or re.fullmatch(
                    re.escape(target) + r'\d+', stem, re.IGNORECASE):
                matching.append(index)
        rng = getattr(self, '_music_random', None)
        if rng is None:
            self._music_random = rng = random.Random(time.time_ns())
        return rng.choice(matching) if matching else -1

    def _is_legacy_default_homepage(self, media_path):
        """Recognize the old copied default GIF without replacing custom GIFs."""
        if not media_path:
            return False
        configured = os.path.abspath(media_path)
        default_gif = os.path.abspath(self.paths.default_page_gif)
        if configured == default_gif:
            return True
        legacy_copy = os.path.abspath(os.path.join(self.paths.src_dir, 'page.gif'))
        if configured != legacy_copy:
            return False
        try:
            return filecmp.cmp(configured, default_gif, shallow=False)
        except OSError:
            return False

    def _start_default_homepage_video_download(self):
        """Download the default MP4 in the background for the next launch."""
        destination = os.path.abspath(self.paths.default_page_mp4)
        if os.path.isfile(destination) or getattr(
                self, '_default_homepage_download_started', False):
            return
        self._default_homepage_download_started = True

        def _download():
            import urllib.request
            temporary_path = destination + '.download'
            try:
                os.makedirs(os.path.dirname(destination), exist_ok=True)
                request = urllib.request.Request(
                    self.paths.default_page_mp4_url,
                    headers={'User-Agent': 'WAWLauncher/1.0'})
                with urllib.request.urlopen(request, timeout=30) as response, \
                        open(temporary_path, 'wb') as output:
                    while True:
                        block = response.read(1024 * 256)
                        if not block:
                            break
                        output.write(block)
                with open(temporary_path, 'rb') as downloaded:
                    header = downloaded.read(32)
                if os.path.getsize(temporary_path) < 1024 * 1024 or b'ftyp' not in header:
                    raise ValueError('下载内容不是有效的 MP4 文件')
                os.replace(temporary_path, destination)
                logging.info(
                    '[Homepage] 默认首页视频下载完成，下次启动生效: %s', destination)
            except Exception as exc:
                logging.warning('[Homepage] 默认首页视频后台下载失败: %s', exc)
                try:
                    if os.path.exists(temporary_path):
                        os.remove(temporary_path)
                except OSError:
                    pass

        threading.Thread(
            target=_download,
            name='HomepageVideoDownload',
            daemon=True,
        ).start()

    def _default_homepage_media_path(self):
        """Return the available default media without delaying startup."""
        mp4_path = os.path.abspath(self.paths.default_page_mp4)
        # Themes 0-14 share the default homepage media. Themes 15+ replace
        # that area with their own full-page static artwork.
        if getattr(self, 'ui_state', 0) < 15 and os.path.isfile(mp4_path):
            return mp4_path
        if getattr(self, 'ui_state', 0) < 15:
            self._start_default_homepage_video_download()
        return self.paths.default_page_gif

    def _show_homepage_media(self, media_path):
        """Show an image/GIF or loop an MP4 using the existing homepage widgets."""
        self._homepage_playback_pending = False
        from PyQt5.QtGui import QMovie

        if getattr(self, 'mp4player', None) is not None:
            self.mp4player.stop()
        frame_player = getattr(self, '_homepage_frame_player', None)
        if frame_player is not None:
            frame_player.stop()
            frame_player.deleteLater()
            self._homepage_frame_player = None
        if hasattr(self, 'movie') and self.movie is not None:
            self.movie.stop()
        self.wgt_video.close()
        self.ui.label.clear()
        self._homepage_active_media_path = os.path.abspath(media_path)

        if str(media_path).lower().endswith('.mp4'):
            self.mp4player = None
            frame_player = _HomepageFramePlayer(media_path, self.ui.label)
            if frame_player.is_opened():
                self._homepage_frame_player = frame_player
                self.ui.label.show()
                frame_player.play()
                logging.info('[Homepage] 正在使用 OpenCV 播放默认 MP4: %s', media_path)
                return
            frame_player.stop()
            frame_player.deleteLater()
            logging.warning('[Homepage] 默认 MP4 无法打开，回退 GIF: %s', media_path)
            media_path = self.paths.default_page_gif
            self._homepage_active_media_path = os.path.abspath(media_path)

        self.mp4player = None
        self.movie = QMovie(media_path)
        self.movie.setScaledSize(
            QtCore.QSize(self.desktop_width - 1000, self.desktop_height))
        self.ui.label.setMovie(self.movie)
        self.movie.start()
        logging.info('[Homepage] 正在播放 GIF 回退: %s', media_path)

    def pause_music_for_game_start(self):
        """Prompt an immediate process check after a game launch request.

        The monitor owns the actual fade so a failed launch does not silence
        the music or overwrite the user's persisted playback preference.
        """
        try:
            self._check_game_music_state()
            log_info(
                '[music_mixin.py] requested game-process check for music fade',
                force=True,
            )
        except Exception as exc:
            log_warning(
                f'[music_mixin.py] failed to request game music check: {exc}')

    def music_pause(self):
        log_info('[music_mixin.py] MusicMixin.music_pause: 音乐播放/暂停切换')
        try:
            text = self.ui.pushButton_52.text()
            # text = self.ui.label_88.text()
            if text == '播放音乐':
                new_text = '关闭音乐'
                self.player.play()
                self.music_state = 1
                log_info('[music_mixin.py] MusicMixin.music_pause: 音乐开始播放', force=True)
                logging.info('音乐开始播放')
            else:
                new_text = '播放音乐'
                self.player.pause()
                self.music_state = 0
                log_info('[music_mixin.py] MusicMixin.music_pause: 音乐已暂停', force=True)
                logging.info('音乐已暂停')
            with open(self.music_state_path, 'w') as f:
                f.write(str(self.music_state))
            self.user_config.set('music_state', self.music_state)
            self.user_config.save_if_dirty()
            self.ui.pushButton_52.setText(_translate("MainWindow", new_text))
            if hasattr(self, '_music_play_button'):
                self._music_play_button.setText('\u23f8' if self.music_state else '\u25b6\ufe0f')
        except Exception as e:
            log_error('[music_mixin.py] MusicMixin.music_pause: 音乐播放/暂停出错')
            logging.error('music_pause error')
            logging.critical(repr(e))
            error_msg(e)

    def _persist_music_state(self):
        """Persist the shared background/player state without showing a dialog."""
        self.user_config.set('music_state', self.music_state)
        self.user_config.save_if_dirty()

    def _enable_music_after_mix_update(self):
        was_enabled = bool(getattr(self, 'music_state', 0))
        self.music_state = 1
        self._persist_music_state()
        self.ui.pushButton_52.setText(_translate("MainWindow", "关闭音乐"))
        play_button = getattr(self, '_music_play_button', None)
        if play_button is not None:
            play_button.setText('⏸')
        if getattr(self, '_game_music_active', False):
            self._game_music_user_enabled = True
        # An already-enabled player keeps its current media and position. The
        # updated archive will be picked up on the next normal playlist load.
        if not was_enabled and getattr(self, '_today_recommendation_loaded', False):
            QtCore.QTimer.singleShot(0, self._refresh_music_after_mix_update)

    def _refresh_music_after_mix_update(self):
        try:
            tracks = self._replace_today_music_playlist()
            if (tracks and getattr(self, '_music_autoplay_ready', False)
                    and not getattr(self, '_game_music_active', False)):
                self.player.play()
        except Exception:
            logging.exception('更新 expandmd93.mix 后刷新音乐播放列表失败')

    def _discover_today_music_files(self):
        """Return paths for the expandmd93 archive playlist or its fallback."""
        # Call through the mixin for lightweight compatibility harnesses that
        # provide only the data attributes used by the extractor.
        tracks = MusicMixin._discover_today_music_tracks(self)
        return [track['path'] for track in tracks]

    def _discover_default_music_tracks(self):
        """Discover one bundled track under ``src/music`` as a last fallback.

        The bundled directory contains the game's country themes (and a
        ``sound`` subdirectory with short UI effects).  UI effects are not
        suitable for the background music player, so that directory is
        intentionally skipped.
        """
        music_dir = Path(self.realpath) / 'src' / 'music'
        if not music_dir.is_dir():
            return []
        tracks = []
        playable = {'.mp3'}
        try:
            files = sorted(
                path for path in music_dir.rglob('*')
                if path.is_file()
                and path.suffix.lower() in playable
                and path.parent.name.lower() != 'sound')
            for path in files:
                name = path.name
                tracks.append({
                    'name': name,
                    'title': self._music_track_display_title(name),
                    'path': str(path),
                })
        except OSError as exc:
            log_warning(f'[music_mixin.py] bundled music scan failed: {exc}')
        # ``src/music`` is retained only for installations without the new
        # archive.  Do not rebuild the old country playlist from this folder.
        if tracks:
            tracks[0]['fallback'] = True
            return tracks[:1]
        return []

    def _discover_today_music_tracks(self):
        """Extract MP3 tracks from the sequential expandmd93 archives."""
        temp_dir = getattr(getattr(self, 'paths', None), 'temp_dir', '.temp')
        cache_dir = os.path.join(self.realpath, temp_dir, 'expandmd93_music')
        manifest_path = os.path.join(cache_dir, 'manifest.json')
        global_db_path = os.path.join(self.realpath, temp_dir, 'global mix database.dat')
        mix_paths = []
        primary = os.path.join(self.realpath, 'expandmd93.mix')
        if not os.path.isfile(primary):
            return self._discover_default_music_tracks()
        mix_paths.append(('93', primary))
        suffix = 2
        while True:
            path = os.path.join(self.realpath, f'expandmd93{suffix}.mix')
            if not os.path.isfile(path):
                break
            mix_paths.append((f'93{suffix}', path))
            suffix += 1
        try:
            sources = []
            for tag, path in mix_paths:
                stat = os.stat(path)
                sources.append({'tag': tag, 'size': stat.st_size, 'mtime_ns': stat.st_mtime_ns})
            if os.path.isfile(manifest_path):
                with open(manifest_path, 'r', encoding='utf-8') as manifest_file:
                    manifest = json.load(manifest_file)
                tracks = manifest.get('tracks', [])
                if (manifest.get('sources') == sources and tracks
                        and all(os.path.isfile(track.get('path', '')) for track in tracks)):
                    for track in tracks:
                        track['title'] = self._music_track_display_title(track.get('name', ''))
                    return tracks

            from launcher_lib.utils.basereader import MixReader
            if not os.path.isfile(global_db_path):
                try:
                    ensure_global_mix_database(global_db_path, GLOBAL_MIX_DATABASE_URL)
                except Exception as exc:
                    log_warning(f'[music_mixin.py] global mix database unavailable: {exc}')
            os.makedirs(cache_dir, exist_ok=True)
            tracks = []
            for tag, path in mix_paths:
                reader = MixReader(open(path, 'rb').read())
                try:
                    resolved_names = resolve_mix_names(reader, Path(global_db_path))
                except (OSError, ValueError, UnicodeError) as exc:
                    log_warning(f'[music_mixin.py] mix name database unavailable: {exc}')
                    resolved_names = {}
                for entry in reader.entries:
                    data = reader.read(entry)
                    is_mp3 = (data.startswith(b'ID3') or
                              (len(data) >= 2 and data[0] == 0xff
                               and data[1] & 0xe0 == 0xe0))
                    if not is_mp3:
                        continue
                    archive_name = resolved_names.get(entry.hash, f'{entry.hash:08X}.mp3')
                    cache_name = f'{tag}_{entry.hash:08X}.mp3'
                    destination = os.path.join(cache_dir, cache_name)
                    temporary = destination + '.part'
                    with open(temporary, 'wb') as output:
                        output.write(data)
                    os.replace(temporary, destination)
                    tracks.append({
                        'hash': f'{entry.hash:08X}', 'archive': tag,
                        'name': archive_name,
                        'title': self._music_track_display_title(archive_name),
                        'path': destination,
                    })
            with open(manifest_path, 'w', encoding='utf-8') as manifest_file:
                json.dump({'sources': sources, 'tracks': tracks}, manifest_file, ensure_ascii=False)
            return tracks or self._discover_default_music_tracks()
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            log_warning(f'[music_mixin.py] expandmd93 music load failed: {exc}')
            return self._discover_default_music_tracks()

    def _replace_today_music_playlist(self):
        tracks = self._discover_today_music_tracks()
        self._today_music_tracks = tracks
        self.player.stop()
        self.playerlist.clear()
        for track in tracks:
            self.playerlist.addMedia(QtMultimedia.QMediaContent(QUrl.fromLocalFile(track['path'])))
        self.player.setPlaylist(self.playerlist)
        current_index = -1
        if tracks and not tracks[0].get('fallback'):
            current_index = self._find_today_country_track_index(
                tracks, getattr(self, 'country_name', ''))
        if current_index < 0 and tracks:
            current_index = 0
        if current_index >= 0:
            self.playerlist.setCurrentIndex(current_index)
        if getattr(self, '_music_playback_mode', '随机播放') == '随机播放':
            self._shuffle_music_queue()
        log_info(f'[music_mixin.py] loaded {len(tracks)} recommendation tracks', force=True)
        return [track['path'] for track in tracks]

    def _shuffle_music_queue(self):
        """Keep the current/recommended song first, shuffle the remaining queue."""
        tracks = list(getattr(self, '_today_music_tracks', []))
        if not tracks:
            return
        rng = getattr(self, '_music_random', None)
        if rng is None:
            self._music_random = rng = random.Random(time.time_ns())
        current = self.playerlist.currentIndex()
        first = tracks.pop(current if 0 <= current < len(tracks) else 0)
        rng.shuffle(tracks)
        tracks.insert(0, first)
        # Move existing entries rather than discarding the playlist.
        original = list(self._today_music_tracks)
        for destination, track in enumerate(tracks):
            source = next(i for i in range(destination, len(original))
                          if original[i] is track)
            if source != destination:
                self.playerlist.moveMedia(source, destination)
                original.insert(destination, original.pop(source))
        self._today_music_tracks = tracks
        self.playerlist.setCurrentIndex(0)
        self._music_player_track_changed(self.playerlist.currentIndex())

    def _music_playlist_mode_changed(self, mode):
        """Random uses a time-seeded shuffled queue with stable next/previous."""
        self._music_playback_mode = mode
        if mode == '随机播放':
            self._shuffle_music_queue()
        modes = {
            '顺序播放': QtMultimedia.QMediaPlaylist.Sequential,
            '随机播放': QtMultimedia.QMediaPlaylist.Loop,
            '单曲循环': QtMultimedia.QMediaPlaylist.CurrentItemInLoop,
        }
        self.playerlist.setPlaybackMode(modes.get(mode, QtMultimedia.QMediaPlaylist.Sequential))

    def _music_player_track_changed(self, index):
        if not hasattr(self, '_music_track_label') or index < 0:
            return
        title = ''
        tracks = getattr(self, '_today_music_tracks', [])
        if 0 <= index < len(tracks):
            title = tracks[index].get('title', '')
        if not title:
            media = self.playerlist.media(index)
            title = os.path.splitext(os.path.basename(media.canonicalUrl().toLocalFile()))[0] if media else ''
        self._music_marquee_text = title or '暂无音乐'
        self._music_track_label.setText(self._music_marquee_text)
        QtCore.QTimer.singleShot(0, self._reset_music_marquee)

    def _music_player_track_selected(self, index):
        if 0 <= index < self.playerlist.mediaCount():
            self.playerlist.setCurrentIndex(index)
            self.player.play()
            self.music_state = 1
            self._persist_music_state()
            self._music_play_button.setText('⏸')

    def _reset_music_marquee(self):
        """Size the moving label to its text and return it to the left edge."""
        if not hasattr(self, '_music_marquee_viewport'):
            return
        label = self._music_track_label
        viewport = self._music_marquee_viewport
        text_width = label.fontMetrics().horizontalAdvance(self._music_marquee_text) + 4
        label.setFixedWidth(max(text_width, viewport.width()))
        label.move(0, max(0, (viewport.height() - label.height()) // 2))
        self._music_marquee_direction = -1 if text_width > viewport.width() else 1

    def _music_marquee_tick(self):
        """Move long track titles between both edges of the clipped viewport."""
        if not hasattr(self, '_music_marquee_text') or not self._music_marquee_text:
            return
        viewport = self._music_marquee_viewport
        label = self._music_track_label
        if viewport.width() <= 0:
            return
        text_width = label.fontMetrics().horizontalAdvance(self._music_marquee_text) + 4
        if label.width() != max(text_width, viewport.width()):
            self._reset_music_marquee()
        left_edge = min(0, viewport.width() - text_width)
        right_edge = max(0, viewport.width() - text_width)
        x = label.x() + getattr(self, '_music_marquee_direction', -1)
        if x <= left_edge:
            x = left_edge
            self._music_marquee_direction = 1
        elif x >= right_edge:
            x = right_edge
            self._music_marquee_direction = -1
        label.move(x, max(0, (viewport.height() - label.height()) // 2))

    def _music_player_toggle(self):
        if not getattr(self, '_music_autoplay_ready', True):
            self.music_state = 0 if self.music_state else 1
            self._persist_music_state()
            self._music_play_button.setText('⏸' if self.music_state else '▶️')
            return
        if self.player.state() == QtMultimedia.QMediaPlayer.PlayingState:
            self.player.pause()
            self.music_state = 0
        else:
            self.player.play()
            self.music_state = 1
        self._persist_music_state()
        self._music_play_button.setText('⏸' if self.music_state else '▶️')

    def _music_player_previous(self):
        self.playerlist.previous()
        self.player.play()
        self.music_state = 1
        self._music_play_button.setText('⏸')

    def _music_player_next(self):
        self.playerlist.next()
        self.player.play()
        self.music_state = 1
        self._music_play_button.setText('⏸')

    def _init_today_music_player(self):
        """Insert the controllable player below today's quote."""
        if getattr(self, '_today_music_player_ready', False):
            return
        from PyQt5.QtWidgets import QFrame, QHBoxLayout, QPushButton
        from PyQt5.QtGui import QFont

        # ── 外框 ──
        _bar_parent = getattr(self, '_global_music_bar_frame', self.ui.tab_4)
        frame = QFrame(_bar_parent)
        self._music_player_frame = frame
        frame.setObjectName('todayMusicPlayer')
        frame.setFixedHeight(MUSIC_PLAYER_FRAME_BASE_HEIGHT)
        frame.setStyleSheet(
            'QFrame#todayMusicPlayer {'
            '  background: transparent;'
            '  border: 1px solid #e94560;'
            '  border-radius: 2px;'
            '}'
        )

        # ── 按钮公共样式 ──
        _BTN_BASE = (
            'QPushButton {'
            '  color: #e0e0e0;'
            '  background: transparent;'
            '  border: none;'
            '  border-radius: 5px;'
            '  font-size: 20px;'
            '  padding: 0 0px;'
            f'  min-width: {MUSIC_BUTTON_BASE_SIZE}px;'
            f'  max-width: {MUSIC_BUTTON_BASE_SIZE}px;'
            f'  min-height: {MUSIC_BUTTON_BASE_SIZE}px;'
            f'  max-height: {MUSIC_BUTTON_BASE_SIZE}px;'
            '}'
            'QPushButton:hover, QPushButton:pressed, QPushButton:focus {'
            '  color: #e0e0e0; background: transparent; border: none;'
            '}'
        )
        _BTN_PLAY = (
            'QPushButton {'
            '  color: #ffffff;'
            '  background: #e94560;'
            '  border: none;'
            '  border-radius: 5px;'
            '  font-size: 19px;'
            '  padding: 0 0px;'
            f'  min-width: {MUSIC_BUTTON_BASE_SIZE}px;'
            f'  max-width: {MUSIC_BUTTON_BASE_SIZE}px;'
            f'  min-height: {MUSIC_BUTTON_BASE_SIZE}px;'
            f'  max-height: {MUSIC_BUTTON_BASE_SIZE}px;'
            '}'
            'QPushButton:hover { background: #ff6b81; }'
            'QPushButton:pressed { background: #c0392b; }'
        )

        row = QHBoxLayout(frame)
        row.setContentsMargins(8, 0, 8, 0)
        row.setSpacing(8)

        # 音符图标
        icon_lbl = QLabel('♫')
        self._music_icon_label = icon_lbl
        icon_lbl.setStyleSheet('color: #e94560; font-size: 18px; background: transparent;')
        icon_lbl.setFixedSize(24, MUSIC_ICON_BASE_HEIGHT)
        icon_lbl.setAlignment(QtCore.Qt.AlignCenter)
        row.addWidget(icon_lbl, 0, QtCore.Qt.AlignVCenter)

        # The viewport clips the title while the child label moves inside it.
        self._music_marquee_viewport = QtWidgets.QWidget(frame)
        self._music_marquee_viewport.setMinimumWidth(100)
        self._music_marquee_viewport.setMaximumWidth(900)
        self._music_marquee_viewport.setFixedHeight(MUSIC_MARQUEE_VIEWPORT_BASE_HEIGHT)
        self._music_marquee_viewport.setSizePolicy(
            QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        self._music_track_label = QLabel('暂无音乐', self._music_marquee_viewport)
        self._music_track_label.setStyleSheet(
            'color: #e0e0e0; font-family: "微软雅黑"; font-size: 18px;'
            ' background: transparent; padding: 0 0px;'
        )
        self._music_track_label.setFixedHeight(MUSIC_MARQUEE_VIEWPORT_BASE_HEIGHT)
        self._music_track_label.setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        row.addWidget(self._music_marquee_viewport, 1, QtCore.Qt.AlignVCenter)

        # The player can be created after the first resizeEvent; request a
        # second pass so its fixed dimensions are scaled immediately.
        if hasattr(self, 'resizeEvent'):
            QtCore.QTimer.singleShot(
                0, lambda: self.resizeEvent(
                    QtGui.QResizeEvent(self.size(), self.size())))

        row.addStretch()

        # 上一首
        btn_prev = QPushButton('⏮')
        self._music_prev_button = btn_prev
        btn_prev.setStyleSheet(_BTN_BASE)
        btn_prev.setFocusPolicy(QtCore.Qt.NoFocus)
        btn_prev.setToolTip('上一首')
        btn_prev.clicked.connect(self._music_player_previous)
        row.addWidget(btn_prev, 0, QtCore.Qt.AlignVCenter)

        # 播放/暂停（圆形高亮按钮）
        self._music_play_button = QPushButton('⏸' if self.music_state else '▶️')
        self._music_play_button.setStyleSheet(_BTN_BASE)
        self._music_play_button.setFocusPolicy(QtCore.Qt.NoFocus)
        # Force Windows' color emoji font for the play glyph.  Qt otherwise
        # commonly falls back to a monochrome symbol font for U+25B6.
        play_font = self._music_play_button.font()
        play_font.setFamily('Segoe UI Emoji')
        play_font.setPointSize(19)
        self._music_play_button.setFont(play_font)
        self._music_play_button.setToolTip('播放/暂停')
        self._music_play_button.clicked.connect(self._music_player_toggle)
        row.addWidget(self._music_play_button, 0, QtCore.Qt.AlignVCenter)

        # 下一首
        btn_next = QPushButton('⏭')
        self._music_next_button = btn_next
        btn_next.setStyleSheet(_BTN_BASE)
        btn_next.setFocusPolicy(QtCore.Qt.NoFocus)
        btn_next.setToolTip('下一首')
        btn_next.clicked.connect(self._music_player_next)
        row.addWidget(btn_next, 0, QtCore.Qt.AlignVCenter)

        # 播放模式循环按钮（点击切换）
        self._music_mode_btn = QPushButton('🔀')
        self._music_mode_btn.setStyleSheet(_BTN_BASE)
        self._music_mode_btn.setFocusPolicy(QtCore.Qt.NoFocus)
        self._music_mode_btn.setToolTip('随机播放')
        self._music_mode_btn.setProperty('_mode_index', 1)
        self._music_mode_btn.clicked.connect(self._music_mode_cycle)
        row.addWidget(self._music_mode_btn, 0, QtCore.Qt.AlignVCenter)

        # 将播放器 frame 放入全局播放器条（底部固定区域，所有 tab 页均可见）
        if hasattr(self, '_global_music_bar_frame'):
            self._global_music_bar_frame.layout().addWidget(
                frame, 0, QtCore.Qt.AlignVCenter)
        else:
            # 降级：插入到今日推荐页（兼容旧布局）
            self.ui.verticalLayout_10.insertWidget(
                self.ui.verticalLayout_10.indexOf(self.ui.label_24) + 1, frame)

        # 连接播放列表信号
        # Initialise the marquee before selecting the first track.  Previously
        # this state was reset after the title had been assigned, leaving the
        # timer with an empty string and no visible movement.
        self._music_marquee_text = ''
        self._music_marquee_direction = -1
        self._music_marquee_timer = _MarqueeTimer(
            self._music_marquee_viewport, self._music_marquee_tick)
        self.playerlist.currentIndexChanged.connect(self._music_player_track_changed)
        # 默认随机播放，首曲仍由今日推荐选择
        self._music_playlist_mode_changed('随机播放')
        self._music_player_track_changed(self.playerlist.currentIndex())

        self._today_music_player_ready = True

    def _music_mode_cycle(self):
        """点击播放模式按钮，在顺序/随机/单曲循环之间切换"""
        modes = [
            ('顺序播放', '🔁'),
            ('随机播放', '🔀'),
            ('单曲循环', '🔂'),
        ]
        idx = (self._music_mode_btn.property('_mode_index') + 1) % len(modes)
        self._music_mode_btn.setProperty('_mode_index', idx)
        mode_name, icon = modes[idx]
        self._music_mode_btn.setText(icon)
        self._music_mode_btn.setToolTip(mode_name)
        self._music_playlist_mode_changed(mode_name)

    def switch_muisc(self):
        log_info('[music_mixin.py] MusicMixin.switch_muisc: 切换自定义音乐')
        try:
            filePath, _ = QtWidgets.QFileDialog.getOpenFileName(
                self, "选取音乐文件（.mp3 .wav）", "./", "*.*")
            log_info(f'[music_mixin.py] MusicMixin.switch_muisc: 自定义音乐路径 = {filePath}')
            logging.info('自定义音乐路径：%s', filePath)
            if not filePath:
                log_warning('[music_mixin.py] MusicMixin.switch_muisc: 用户未选择文件，取消切换')
                return
            if '.mp3' not in filePath and '.wav' not in filePath and '.mkv' not in filePath:
                from PyQt5.QtWidgets import QMessageBox
                QMessageBox.critical(self, "格式错误", f"请选择音乐格式文件，.mp3, .wav, .mkv")
                return
            file = QUrl.fromLocalFile(filePath)  # 音频文件路径
            content = QtMultimedia.QMediaContent(file)
            self.playerlist.addMedia(content)
            # self.playerlist.setPlaybackMode(QtMultimedia.QMediaPlaylist.CurrentItemInLoop)
            self.playerlist.setPlaybackMode(QtMultimedia.QMediaPlaylist.Loop)
            logging.info('当前播放：%s', self.playerlist.currentMedia())
            # index = self.playerlist.currentIndex()
            index = self.player.playlist().mediaCount()
            self.playerlist.setCurrentIndex(index - 1)
            self.music_state = 1
            with open(self.music_state_path, 'w') as f:
                f.write(str(self.music_state))
            self.user_config.set('music_state', self.music_state)
            self.user_config.save_if_dirty()
            self.player.play()
            log_info('[music_mixin.py] MusicMixin.switch_muisc: 自定义音乐开始播放', force=True)
            logging.info('开始播放自定义音乐，该音乐暂时无法保存')
        except Exception as e:
            log_error('[music_mixin.py] MusicMixin.switch_muisc: 切换音乐出错')
            logging.error('switch_muisc error')
            logging.critical(repr(e))
            error_msg(e)

    def _init_media_and_homepage(self):
        """初始化首页媒体；今日推荐在主窗口显示后按需加载。"""
        media_tick = time.perf_counter()
        log_info('[music_mixin.py] MusicMixin._init_media_and_homepage: 开始初始化首页媒体和音乐', force=True)
        from PyQt5.QtMultimediaWidgets import QVideoWidget

        # 检查初始化的主页面（从统一配置读取）
        self.page_path_file = self.paths.page_lst  # 保留兼容引用
        page_path_val = self.user_config.get('page_path', '')
        if self._is_legacy_default_homepage(page_path_val):
            self.page_path = None
            self.user_config.set('page_path', '')
            self.user_config.save_if_dirty()
            logging.info('[Homepage] 已将旧版 round2.gif 配置迁移为默认首页')
        elif page_path_val:
            self.page_path = page_path_val
        else:
            self.page_path = None
        log_info(f'[music_mixin.py] MusicMixin._init_media_and_homepage: 主页面路径 = {self.page_path}')
        logging.info('初始化主界面')

        # 初始化音乐播放状态（从统一配置读取）
        self.music_state_path = self.paths.music_lst  # 保留兼容引用
        self.music_state = self.user_config.get('music_state', 1)
        if self.music_state == 0:
            self.ui.pushButton_52.setText(_translate("MainWindow", "播放音乐"))

        # 今日推荐的数据、图片和音乐不属于首屏内容。此处只初始化状态，
        # showEvent 会自动预加载；若用户更早点击，则点击入口立即加载。
        self._today_recommendation_loaded = False
        self._today_recommendation_loading = False
        log_info('[music_mixin.py] 今日推荐已设置为懒加载，等待首屏后预加载')

        # 检查历史下载的旧测试版本信息（从统一配置读取）
        test_vh = self.user_config.get('test_version_history', '')
        self.test_version_history = test_vh if test_vh else None

        # 检查历史下载的旧正式版本信息（从统一配置读取）
        release_vh = self.user_config.get('release_version_history', '')
        if release_vh:
            self.release_version_history = release_vh
        elif self.first_run == '0':
            # 兼容旧逻辑：从 release 目录读取
            try:
                data = self.read_file(os.path.join(self.paths.release_dir, 'version.txt'), single=True)
                self.release_version_history = data.strip('\n')
                self.user_config.set('release_version_history', self.release_version_history)
                self.user_config.save_if_dirty()
            except Exception:
                self.release_version_history = None
        else:
            self.release_version_history = None

        media_tick = self._record_startup_detail('11a_config', media_tick)
        self.wgt_video = QVideoWidget(self.ui.tab_2)
        self.wgt_video.setGeometry(QtCore.QRect(0, -20, self.desktop_width - 400, self.desktop_height))
        self.wgt_video.setObjectName("wgt_video")
        self.wgt_video.close()
        media_tick = self._record_startup_detail('11b_video_widget', media_tick)
        self.movie = None
        self.mp4player = None
        self._homepage_playback_pending = True
        self._music_autoplay_ready = False
        # The visible player controls belong to the first frame, playback does not.
        self._init_today_music_player()
        # Load the default recommendation playlist after the player controls
        # exist, so the bar shows a real track on first open instead of
        # displaying "暂无音乐" until the user visits 今日推荐.
        QtCore.QTimer.singleShot(
            0, lambda: self._ensure_today_recommendation_loaded(source='startup'))
        media_tick = self._record_startup_detail('11c_player_controls', media_tick)

        log_info('[music_mixin.py] MusicMixin._init_media_and_homepage: 首页媒体初始化完成，开始应用样式')
        self.style_change()
        self._record_startup_detail('11d_homepage_style', media_tick)

    # ============================================================
    # 设置页面音乐包选择器
    # ============================================================

    def _start_homepage_playback(self):
        """Decode/open media after first show; keep theme and user choice current."""
        if not self.isVisible():
            return
        # showEvent can fire before _init_media_and_homepage has created the
        # video widget. Keep the deferred callback alive for that case.
        if not hasattr(self, 'wgt_video'):
            QtCore.QTimer.singleShot(250, self._start_homepage_playback)
            return
        if not self._homepage_playback_pending:
            return
        self._homepage_playback_pending = False
        started_at = time.perf_counter()
        try:
            self._load_homepage_playback()
            # Playback changes media only; the first-frame theme is already applied.
            if self.ui_state >= 15:
                self.ui.label.hide()
                self.wgt_video.hide()
        except Exception:
            logging.exception('[Homepage] Deferred playback failed')
        finally:
            elapsed = time.perf_counter() - started_at
            self._timings['post_show_homepage_playback'] = elapsed
            log_info(f'[Homepage] 首屏后媒体初始化={elapsed:.4f}s', force=True)

    def _load_homepage_playback(self):
        from PyQt5.QtGui import QMovie
        if self.page_path is None and self.ui_state >= 15:
            return
        self.ui.label.setScaledContents(True)
        if self.page_path is not None:
            if 'mp4' not in self.page_path:
                self.mp4player = None
                self.movie = QMovie(self.page_path)
                self.movie.setScaledSize(QtCore.QSize(self.desktop_width - 1000, self.desktop_height))
                self.ui.label.setMovie(self.movie)
                self.movie.start()
            else:
                self.mp4player = QtMultimedia.QMediaPlayer()
                self.mp4playerlist = QtMultimedia.QMediaPlaylist()
                self.mp4player.setVideoOutput(self.wgt_video)
                content = QtMultimedia.QMediaContent(
                    QUrl.fromLocalFile(self.page_path))
                self.mp4playerlist.addMedia(content)
                self.mp4playerlist.setPlaybackMode(
                    QtMultimedia.QMediaPlaylist.CurrentItemInLoop)
                index = self.mp4playerlist.currentIndex()
                self.mp4playerlist.setCurrentIndex(index + 1)
                self.mp4player.setPlaylist(self.mp4playerlist)
                self.mp4player.play()
                self.wgt_video.show()
        else:
            self.mp4player = None
            self.movie = None
            self._show_homepage_media(self._default_homepage_media_path())

    def _allow_startup_music_autoplay(self):
        """Re-check current intent so a pause during the delay stays paused."""
        if not self.isVisible():
            return
        self._music_autoplay_ready = True
        if (self.music_state and getattr(self, 'player', None) is not None
                and getattr(self.playerlist, 'mediaCount', lambda: 0)()):
            self.player.play()

    def _schedule_startup_playback(self):
        if hasattr(self, '_startup_music_timer'):
            return
        for name, delay, callback in (
                ('_startup_homepage_timer', 250, self._start_homepage_playback),
                ('_startup_music_timer', 1000, self._allow_startup_music_autoplay)):
            timer = QTimer(self)
            timer.setSingleShot(True)
            timer.timeout.connect(callback)
            setattr(self, name, timer)
            timer.start(delay)

    def _init_music_pack_selector(self):
        """在设置页面（tab_7 / frame_4 / verticalLayout_17）动态插入音乐包选择行"""
        from PyQt5.QtGui import QFont
        from PyQt5.QtCore import Qt
        from launcher_lib.ui.wrapping_layout import WrappingLayout

        # 找到 verticalLayout_17（frame_4 的主布局）
        vl = self.ui.frame_4.layout()
        if vl is None:
            log_warning('[music_mixin.py] _init_music_pack_selector: 找不到 frame_4 的布局，跳过')
            return

        # ── 标题行 ──
        self._music_pack_title_lbl = QLabel()
        self._music_pack_title_lbl.setText(
            "<html><head/><body><p>1.5.音乐包选择</p></body></html>"
        )
        self._music_pack_title_lbl.setStyleSheet("color: rgb(255, 255, 255);\nfont: 16pt \"微软雅黑\";")

        # ── 控件行 ──
        self._music_pack_row = WrappingLayout(spacing=10)

        # 下拉框
        self._music_pack_combo = QComboBox()
        self._music_pack_combo.setMinimumHeight(36)
        self._music_pack_combo.setMinimumWidth(160)
        self._music_pack_combo.setStyleSheet(
            "QComboBox { font: 13pt '微软雅黑'; color: #ffffff; background-color: #3a1a1a;"
            " border: 1px solid #888; border-radius: 6px; padding: 4px 8px; }"
            "QComboBox::drop-down { border: none; }"
            "QComboBox QAbstractItemView { background: #3a1a1a; color: #ffffff; selection-background-color: #CC0000; selection-color: #ffffff; }"
            "QComboBox QAbstractItemView::item { color: #ffffff; background: #3a1a1a; padding: 4px 8px; }"
            "QComboBox QAbstractItemView::item:hover { background: #5a2020; color: #ffffff; }"
            "QComboBox QAbstractItemView::item:selected { background: #CC0000; color: #ffffff; }"
        )
        self._music_pack_combo.setToolTip("选择要下载的音乐包（下载后将覆盖本地 expandmd97.mix）")

        # 下载按钮
        self._music_pack_dl_btn = QPushButton("⬇ 下载")
        self._music_pack_dl_btn.setMinimumHeight(36)
        self._music_pack_dl_btn.setMinimumWidth(100)
        self._music_pack_dl_btn.setStyleSheet(
            "QPushButton { font: 13pt '微软雅黑'; color: #2f3640; background-color: #f5f6fa;"
            " border-radius: 15px; border: 2px solid #2f3640; padding: 5px; }"
            "QPushButton:hover { color: #ffffff; background-color: #CC0000; }"
            "QPushButton:pressed { color: #ffffff; background-color: #273c75; }"
            "QPushButton:disabled { color: #ffffff; background-color: #dcdde1; border-color: #dcdde1; }"
        )

        # 进度条（平时隐藏）
        self._music_pack_progress = QProgressBar()
        self._music_pack_progress.setFixedHeight(16)
        self._music_pack_progress.setMinimumWidth(120)
        self._music_pack_progress.setRange(0, 100)
        self._music_pack_progress.setValue(0)
        self._music_pack_progress.setTextVisible(False)
        self._music_pack_progress.setVisible(False)
        self._music_pack_progress.setStyleSheet(
            "QProgressBar { border: none; border-radius: 8px; background: rgba(255,255,255,0.1); }"
            "QProgressBar::chunk { border-radius: 8px;"
            " background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #1565C0, stop:1 #42A5F5); }"
        )

        # 当前使用标签
        self._music_pack_current_lbl = QLabel()
        self._music_pack_current_lbl.setStyleSheet("color: #69f0ae; font: 11pt '微软雅黑';")
        self._music_pack_current_lbl.setVisible(False)

        self._music_pack_row.addWidget(self._music_pack_combo)
        self._music_pack_row.addWidget(self._music_pack_dl_btn)
        self._music_pack_row.addWidget(self._music_pack_progress)
        self._music_pack_row.addWidget(self._music_pack_current_lbl)

        # 找到 horizontalLayout_26（播放/自定义音乐行）在 verticalLayout_17 中的位置，插在其后
        # horizontalLayout_26 包含 pushButton_52 和 pushButton_11
        insert_idx = -1
        for i in range(vl.count()):
            item = vl.itemAt(i)
            if item and item.layout():
                sub = item.layout()
                # 检查该行是否包含 pushButton_52
                for j in range(sub.count()):
                    w = sub.itemAt(j)
                    if w and w.widget() and w.widget() is self.ui.pushButton_52:
                        insert_idx = i + 1
                        break
            if insert_idx != -1:
                break

        if insert_idx == -1:
            # 找不到精确位置，追加到末尾
            vl.addWidget(self._music_pack_title_lbl)
            vl.addLayout(self._music_pack_row)
        else:
            vl.insertWidget(insert_idx, self._music_pack_title_lbl)
            vl.insertLayout(insert_idx + 1, self._music_pack_row)

        # 绑定下载按钮
        self._music_pack_dl_btn.clicked.connect(self._on_settings_music_pack_download)
        self._settings_music_dl_thread = None

        # 用当前已有的 extra_info 填充（如果已加载）
        self._refresh_music_pack_combo(getattr(self, 'extra_info', {}))
        dispatcher = getattr(self, '_settings_page_dispatcher', None)
        if dispatcher is not None:
            dispatcher.request_refresh()
        log_info('[music_mixin.py] _init_music_pack_selector: 音乐包选择器初始化完成')

    def refresh_music_pack_selector(self, info_data: dict):
        """外部调用（threads.py 加载 extra_info 后调用）：刷新个人中心奖励页面。
        注意：此方法可能在后台线程中被调用，必须切换到主线程操作 UI。
        """
        # 无论窗口是否已创建，都把最新 extra_info 存到 self.extra_info，
        # 这样懒加载时能拿到最新数据
        self.extra_info = info_data

        if self._record_system_window is not None:
            # 跨线程安全：通过 QTimer.singleShot 在主线程执行 UI 更新
            from PyQt5.QtCore import QTimer
            win = self._record_system_window
            QTimer.singleShot(0, lambda: win.update_info_data(info_data))
