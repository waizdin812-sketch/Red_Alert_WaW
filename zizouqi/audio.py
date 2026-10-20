"""Local MIX-backed battle audio; no audio decoding runs on the server."""
import logging
import re
from pathlib import Path
from random import Random

from PyQt5.QtCore import QObject, QTemporaryDir, QUrl
try:
    from PyQt5.QtMultimedia import QSoundEffect
except ImportError:  # Optional desktop backend; simulation/tests still work headlessly.
    QSoundEffect = None

from launcher_lib.utils.tech_tree_audio import GameAudioLibrary
from .weapons import number


class BattleAudio(QObject):
    def __init__(self, store, parent=None):
        super().__init__(parent)
        self.store = store
        self.library = None
        self.directory = QTemporaryDir()
        self.pools = {}
        self.failures = set()
        self.rng = Random()
        self.muted = False

    def play(self, event_name):
        if self.muted or not event_name or QSoundEffect is None:
            return
        try:
            if self.library is None:
                self.library = GameAudioLibrary(self.store.game_dir)
            definition = self.library.sound_rules.get(event_name.lower(), {})
            samples = [name for name in re.split(r'[,\s]+', definition.get('sounds', event_name))
                       if name and name in self.library]
            if not samples:
                return
            sample = self.rng.choice(samples)
            if sample not in self.pools:
                filename = Path(self.directory.path()) / (str(len(self.pools))+'.wav')
                filename.write_bytes(self.library.wav_bytes(sample))
                pool = [QSoundEffect(self) for _ in range(4)]
                for sound in pool:
                    sound.setSource(QUrl.fromLocalFile(str(filename)))
                self.pools[sample] = pool
            pool = self.pools[sample]
            sound = next((sound for sound in pool if not sound.isPlaying()), pool[0])
            sound.setVolume(max(0., min(1., number(definition.get('volume'), 80)/100)))
            sound.play()
        except (OSError, ValueError, KeyError) as exc:
            if event_name not in self.failures:
                logging.warning('Battle audio %s: %s', event_name, exc)
                self.failures.add(event_name)

    def consume(self, event):
        weapon = event.get('weapon', {})
        names = []
        if event['type'] == 'attack':
            reports = weapon.get('report', [])
            if reports:
                names.append(self.rng.choice(reports))
            muzzle = weapon.get('muzzle', [])
            if muzzle:
                names.append(self.store.art.get(muzzle[event.get('facing', 0) % len(muzzle)], {}).get('report', ''))
        elif event['type'] == 'impact':
            animations = weapon.get('explosion', [])
            if animations:
                name = animations[min(len(animations)-1, int(event.get('damage', 0)/50))]
                names.append(self.store.art.get(name, {}).get('report', ''))
        elif event['type'] == 'death':
            names.append(self.store.unit(event.get('unit_id', '')).get('diesound', ''))
        elif event['type'] == 'move':
            names.append(self.store.unit(event.get('unit_id', '')).get('movesound', ''))
        for name in names:
            for token in filter(None, name.split(',')):
                self.play(token)

    def stop(self):
        for pool in self.pools.values():
            for sound in pool:
                sound.stop()

    def set_muted(self, muted):
        self.muted = muted
        if muted:
            self.stop()
