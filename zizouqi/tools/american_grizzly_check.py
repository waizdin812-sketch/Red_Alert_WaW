"""Real Qt/SHP/VXL/audio smoke check for AGTNK staged fire and mute."""
import io
import json
import time
import wave

from PyQt5.QtMultimedia import QSoundEffect
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication

from zizouqi.assets import AssetStore, ROOT
from zizouqi.desktop import DesktopWindow


def main():
    app = QApplication([])
    store = AssetStore()
    card = store.heroes['agtnk']
    store.heroes = {'agtnk': card}
    window = DesktopWindow(store)
    window.timer.stop()
    window.show()
    QTest.qWait(1600)
    for owner, x, y in ((0, 8.5, 7.5), (1, 13.5, 7.5)):
        uid = window.game.buy(owner, window.game.shop[owner][0]['id'])
        window.game.deploy(owner, uid, x, y)
        window.game.battle.units[-1].hp = 10000
        window.game.battle.units[-1].max_hp = 10000
        window.game.battle.units[-1].speed = 0
    window.game.set_ready(0)
    window.game.set_ready(1)
    captured = set()
    attacks = []
    folder = ROOT/'zizouqi/evidence'
    for _ in range(200):
        window.game.tick(1/60)
        for event in window.game.battle.events:
            if event['type'] == 'attack':
                attacks.append(dict(time=event['time'], weapon=event['weapon']['id'],
                                    burst=event['burst_index']))
                kind = event['weapon']['id']
                if kind in ('grizzlymissile', 'a105mm') and kind not in captured:
                    window._render()
                    app.processEvents()
                    assert window.grab().save(str(folder/('agtnk-'+kind+'.png')))
                    captured.add(kind)
        window._render()
    assert captured == {'grizzlymissile', 'a105mm'}
    audio = window.audio
    assert audio.library is not None and audio.pools
    # Explicitly exercise both animation Report definitions against real banks.
    sample_evidence = []
    for name in ('slfvhoverattack', 'grizzlytankattack'):
        audio.play(name)
        deadline = time.monotonic()+8
        while time.monotonic() < deadline and not any(
                sound.status() == QSoundEffect.Ready for pool in audio.pools.values() for sound in pool):
            QTest.qWait(30)
        assert any(sound.status() == QSoundEffect.Ready for pool in audio.pools.values() for sound in pool)
        samples = audio.library.sound_rules[name]['sounds'].split()
        found = next(sample for sample in samples if sample in audio.library)
        with wave.open(io.BytesIO(audio.library.wav_bytes(found))) as decoded:
            assert decoded.getnframes() > 0
            sample_evidence.append(dict(event=name, sample=found, frames=decoded.getnframes(),
                                        rate=decoded.getframerate()))
    audio.play('grizzlytankattack')
    QTest.qWait(80)
    assert any(sound.isPlaying() for pool in audio.pools.values() for sound in pool)
    window.sound_btn.setChecked(True)
    assert audio.muted and not any(sound.isPlaying() for pool in audio.pools.values() for sound in pool)
    window.sound_btn.setChecked(False)
    assert not audio.muted
    (folder/'agtnk-check.json').write_text(json.dumps(dict(attacks=attacks, audio=sample_evidence,
        audio_scope='Real bank decoding and Qt Ready/playing states; acoustic output not measured'), indent=2)+'\n', encoding='utf-8')
    window.close()
    print('AGTNK rocket/shell rendering, real audio loading/playback and mute passed')


if __name__ == '__main__':
    main()
