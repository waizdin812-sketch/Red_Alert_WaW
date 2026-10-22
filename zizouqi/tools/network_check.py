"""Two real Qt clients against a local authoritative WebSocket service."""
import asyncio
import argparse
from pathlib import Path
import queue
import threading
import time

from PyQt5.QtCore import QTimer
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QLineEdit, QPushButton
from zizouqi.assets import AssetStore
from zizouqi.catalog import Catalog, manifest
from zizouqi.desktop import DesktopWindow
from zizouqi.network import Server


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--unit', choices=('tany', 'mtnk', 'agtnk', 'ftiger', 'fv'), default='tany')
    unit_id = parser.parse_args().unit
    app = QApplication.instance() or QApplication([])
    store = AssetStore()
    # A real two-client combat fixture with the same unit in both shops.
    store.heroes = {unit_id: store.heroes[unit_id]}
    catalog = Catalog(manifest(store))
    stop = threading.Event()
    started = queue.Queue()
    failures = []

    async def serve():
        service = Server('127.0.0.1', 0, store=catalog, preparation_seconds=30)
        listener = await service.run()
        started.put(listener.sockets[0].getsockname()[1])
        try:
            while not stop.is_set():
                await asyncio.sleep(.05)
        finally:
            await service.close()

    def server_thread():
        try:
            asyncio.run(serve())
        except Exception as exc:
            failures.append(exc)

    thread = threading.Thread(target=server_thread, daemon=True)
    thread.start()
    port = started.get(timeout=10)
    windows, clients = [], []

    def until(predicate, timeout=8):
        deadline = time.monotonic()+timeout
        while not predicate() and time.monotonic() < deadline:
            app.processEvents()
            QTest.qWait(20)
        assert predicate(), 'UI state did not arrive before deadline'

    def window_for(code=''):
        window = DesktopWindow(store)
        window.show()

        def fill_lobby():
            dialog = app.activeModalWidget()
            fields = dialog.findChildren(QLineEdit)
            fields[0].setText(f'ws://127.0.0.1:{port}')
            fields[1].setText(code)
            text = '加入房间' if code else '创建房间'
            button = next(button for button in dialog.findChildren(QPushButton)
                          if button.text() == text)
            button.click()
        QTimer.singleShot(80, fill_lobby)
        window._lobby()
        client = window.remote
        assert client is not None
        client.failed.connect(failures.append)
        windows.append(window)
        clients.append(client)
        return window, client

    try:
        first, a = window_for()
        until(lambda: a.online)
        second, b = window_for(a.code)
        until(lambda: b.online and first.phase == second.phase == 'preparation')
        assert a.slot == 0 and b.slot == 1
        assert not first.game.library[0] and not second.game.library[0]
        assert len(first.shop_buttons) == len(second.shop_buttons) == 5
        first._buy(first.game.shop[0][0]['id'])
        second._buy(second.game.shop[0][0]['id'])
        until(lambda: first.game.library[0].get((unit_id, 1))
              == second.game.library[0].get((unit_id, 1)) == 1)
        first.game.deploy(0, unit_id, 11.5, 4.5)
        second.game.deploy(0, unit_id, 11.5, 9.5 if unit_id == 'mtnk' else 11.5)
        until(lambda: len(first.game.rosters[0]) == len(second.game.rosters[0]) == 1)
        assert not first.game.rosters[1] and not second.game.rosters[1]
        Path('zizouqi/evidence').mkdir(exist_ok=True)
        suffix = '-'+unit_id if unit_id != 'tany' else ''
        first.grab().save('zizouqi/evidence/network-preparation'+suffix+'.png')
        token = a.token
        a.socket.abort()
        until(lambda: not a.online)
        until(lambda: a.online)
        assert a.token == token and first.game.rosters[0] == [unit_id]
        fired = set()
        guided_snapshots = []
        def collect_attacks():
            fired.update(event['weapon']['id'] for event in a.state['battle']['events']
                         if event['type'] == 'attack')
            if unit_id in ('ftiger', 'fv'):
                guided_snapshots.extend(a.state['battle'].get('projectiles', []))
        a.changed.connect(collect_attacks)
        first._start()
        second._start()
        if unit_id == 'mtnk':
            until(lambda: any(u.get('turret_angle', 0) % 8192
                              for u in second.game.state['battle']['units']))
            for source, shown in zip(b.state['battle']['units'], second.game.state['battle']['units']):
                assert shown['body_angle'] == (source['body_angle']+32768) % 65536
                assert shown['turret_angle'] == (source['turret_angle']+32768) % 65536
            first.grab().save('zizouqi/evidence/network-turning-mtnk.png')
        until(lambda: first.phase == second.phase == 'results', timeout=20)
        winner = first.game.state['battle']['winner']
        assert second.game.state['battle']['winner'] == (None if winner is None else 1-winner)
        if unit_id == 'agtnk':
            assert {'grizzlymissile', 'a105mm'} <= fired, fired
            assert first.audio.pools and second.audio.pools
        elif unit_id == 'ftiger':
            assert 'ftsabot' in fired and guided_snapshots
            assert all(shot['weapon']['projectile_rot'] == 40 for shot in guided_snapshots)
        elif unit_id == 'fv':
            assert 'hovermissile' in fired and guided_snapshots
            assert all(shot['weapon']['slot'] == 'weapon1' for shot in guided_snapshots)
            assert all(shot['weapon']['muzzle_flh'] == [64, 48, 180] for shot in guided_snapshots)
        else:
            assert winner is None
        first.grab().save('zizouqi/evidence/network-result'+suffix+'.png')
        until(lambda: first.game.round == second.game.round == 2)
        assert first.phase == second.phase == 'preparation'
        expected = 12500-store.heroes[unit_id]['cost']+(2500 if winner == 0 else 0)
        expected += 500 + min(expected // 1000, 3) * 100
        assert first.game.gold[0] == expected
        assert first.game.library[0] == second.game.library[0] == {(unit_id, 1): 1}
        assert len(first.game.shop[0]) == 5
        assert not failures, failures
        print(f'two Qt clients ({unit_id}): create/join, private deployment, resume, combat and next round passed')
    finally:
        for client in clients:
            client.close()
        for window in windows:
            window.close()
        app.processEvents()
        stop.set()
        thread.join(timeout=10)
        assert not thread.is_alive(), 'server did not stop'


if __name__ == '__main__':
    main()
