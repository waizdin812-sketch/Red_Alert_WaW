import asyncio
import json
import time
import ssl
import shutil
import subprocess
import sys
from pathlib import Path
import pytest
from websockets.legacy.client import connect
from zizouqi.catalog import Catalog, RULESET, PROTOCOL
from zizouqi.network import Server


def catalog():
    return Catalog(dict(ruleset=RULESET, digest='test-digest', heroes={
        'hero': dict(hp=100, cost=2500, damage=100, speed=8, range=3, cooldown=.2)}))


async def receive(socket, predicate):
    deadline = time.monotonic()+4
    while time.monotonic() < deadline:
        message = json.loads(await asyncio.wait_for(socket.recv(), timeout=4))
        if predicate(message):
            return message
    raise AssertionError('expected message missing')


async def send(socket, kind, **fields):
    await socket.send(json.dumps(dict(type=kind, version=PROTOCOL, **fields)))


def test_authority_room_limit_sequence_and_resume():
    async def scenario():
        server = Server('127.0.0.1', 0, store=catalog())
        sockets = []
        try:
            listener = await server.run()
            url = 'ws://127.0.0.1:' + str(listener.sockets[0].getsockname()[1])
            for _ in range(3):
                socket = await connect(url)
                sockets.append(socket)
                await receive(socket, lambda m: m['type'] == 'hello')
            first, second, third = sockets
            await send(first, 'create', digest='test-digest')
            identity = await receive(first, lambda m: m['type'] == 'room')
            code = identity['code']
            await send(second, 'join', digest='test-digest', code=code)
            await receive(second, lambda m: m['type'] == 'room')
            await send(third, 'join', digest='test-digest', code=code)
            error = await receive(third, lambda m: m['type'] == 'error')
            assert error['message'] == 'room unavailable'
            initial = await receive(first, lambda m: m['type'] == 'snapshot')
            assert initial['state']['library']['0'] == {}
            assert initial['state']['shop']['1'] == []
            offer = initial['state']['shop']['0'][0]['id']
            await send(first, 'buy', seq=1, round=1, phase='preparation', offer_id=offer)
            await receive(first, lambda m: m['type'] == 'ack')
            command = dict(seq=2, round=1, phase='preparation', unit_id='hero', x=1.5, y=1.5)
            await send(first, 'deploy', **command)
            await receive(first, lambda m: m['type'] == 'ack')
            await send(first, 'deploy', **command)
            duplicate = await receive(first, lambda m: m['type'] == 'ack' and m.get('duplicate'))
            assert duplicate['seq'] == 2
            assert len(server.rooms[code].game.rosters[0]) == 1
            await send(first, 'state', seq=3, round=1, phase='preparation',
                       state={'winner':0})
            error = await receive(first, lambda m: m['type'] == 'error')
            assert error['message'] == 'unsupported command'
            await send(second, 'deploy', seq=1, round=1, phase='preparation',
                       unit_id='hero', x=1.5, y=1.5, owner=0)
            await receive(second, lambda m: m['type'] == 'error')
            assert not server.rooms[code].game.rosters[1]
            uid = server.rooms[code].game.battle.units[0].uid
            await send(second, 'withdraw', seq=2, round=1, phase='preparation', uid=uid)
            error = await receive(second, lambda m: m['type'] == 'error')
            assert error['message'] == 'unit not owned'
            await send(second, 'buy', seq=3, round=1, phase='preparation',
                       offer_id=server.rooms[code].game.shop[1][0]['id'])
            await receive(second, lambda m: m['type'] == 'ack')
            await send(second, 'deploy', seq=4, round=1, phase='preparation',
                       unit_id='hero', x=22.5, y=1.5)
            await receive(second, lambda m: m['type'] == 'ack')
            await send(first, 'ready', seq=4, round=1, phase='preparation')
            await receive(first, lambda m: m['type'] == 'ack')
            await send(second, 'ready', seq=5, round=1, phase='preparation')
            combat = await receive(second, lambda m: m['type'] == 'snapshot'
                                   and m['state']['phase'] == 'combat')
            assert len(combat['state']['battle']['units']) == 2
            await first.close()
            await asyncio.sleep(.05)
            reconnect = await connect(url)
            sockets.append(reconnect)
            await receive(reconnect, lambda m: m['type'] == 'hello')
            await send(reconnect, 'resume', digest='test-digest', code=code,
                       token=identity['token'])
            restored = await receive(reconnect, lambda m: m['type'] == 'room')
            assert restored['slot'] == 0
            assert restored['last_seq'] == 4
            snapshot = await receive(reconnect, lambda m: m['type'] == 'snapshot')
            assert snapshot['state']['battle']['time'] >= combat['state']['battle']['time']
            assert server.ticker and not server.ticker.done()
        finally:
            for socket in sockets:
                await socket.close()
            await server.close()
    asyncio.run(scenario())


def test_malformed_json_and_incompatible_client_do_not_create_rooms():
    async def scenario():
        server = Server('127.0.0.1', 0, store=catalog())
        try:
            listener = await server.run()
            url = 'ws://127.0.0.1:' + str(listener.sockets[0].getsockname()[1])
            async with connect(url) as socket:
                await receive(socket, lambda m: m['type'] == 'hello')
                await socket.send('{')
                await receive(socket, lambda m: m['type'] == 'error')
                await send(socket, 'create', digest='wrong')
                await receive(socket, lambda m: m['type'] == 'error')
                assert not server.rooms
        finally:
            await server.close()
    asyncio.run(scenario())


def test_disconnect_expiry_forfeits_match():
    async def scenario():
        server = Server('127.0.0.1', 0, store=catalog(), resume_seconds=.1)
        sockets = []
        try:
            listener = await server.run()
            url = 'ws://127.0.0.1:' + str(listener.sockets[0].getsockname()[1])
            for _ in range(2):
                socket = await connect(url)
                sockets.append(socket)
                await receive(socket, lambda m: m['type'] == 'hello')
            first, second = sockets
            await send(first, 'create', digest='test-digest')
            room = await receive(first, lambda m: m['type'] == 'room')
            await send(second, 'join', digest='test-digest', code=room['code'])
            await receive(second, lambda m: m['type'] == 'room')
            await first.close()
            finished = await receive(second, lambda m: m['type'] == 'snapshot'
                                     and m['state']['phase'] == 'finished')
            assert finished['state']['winner'] == 1
            assert finished['state']['battle']['reason'] == 'disconnect'
        finally:
            for socket in sockets:
                await socket.close()
            await server.close()
    asyncio.run(scenario())


def test_verified_tls_connection(tmp_path):
    openssl = shutil.which('openssl')
    if openssl is None:
        candidate = Path(sys.prefix)/'Library'/'bin'/'openssl.exe'
        openssl = str(candidate) if candidate.exists() else None
    if openssl is None:
        pytest.skip('openssl unavailable for temporary test certificate')
    cert, key = tmp_path/'cert.pem', tmp_path/'key.pem'
    config = tmp_path/'openssl.cnf'
    config.write_text('[req]\ndistinguished_name=dn\n[dn]\nCN=localhost\n',
                      encoding='ascii')
    subprocess.run([openssl, 'req', '-x509', '-newkey', 'rsa:2048', '-nodes',
                    '-keyout', str(key), '-out', str(cert), '-days', '1',
                    '-config', str(config), '-subj', '/CN=localhost', '-addext',
                    'subjectAltName=DNS:localhost,IP:127.0.0.1'],
                   check=True, capture_output=True, timeout=15)
    server_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server_context.load_cert_chain(str(cert), str(key))
    client_context = ssl.create_default_context(cafile=str(cert))

    async def scenario():
        server = Server('127.0.0.1', 0, store=catalog())
        try:
            listener = await server.run(ssl=server_context)
            url = 'wss://127.0.0.1:' + str(listener.sockets[0].getsockname()[1])
            with pytest.raises(ssl.SSLCertVerificationError):
                async with connect(url, ssl=ssl.create_default_context()):
                    pass
            async with connect(url, ssl=client_context) as socket:
                hello = await receive(socket, lambda m: m['type'] == 'hello')
                assert hello['digest'] == 'test-digest'
                await send(socket, 'create', digest='test-digest')
                room = await receive(socket, lambda m: m['type'] == 'room')
                assert room['slot'] == 0
        finally:
            await server.close()
    asyncio.run(scenario())


def test_catalog_server_imports_without_desktop_dependencies(tmp_path):
    rules = tmp_path/'rules.json'
    rules.write_text(json.dumps(dict(ruleset=RULESET, digest='test-digest',
                                     heroes=catalog().heroes)), encoding='utf-8')
    script = (
        "import sys; from zizouqi.catalog import Catalog; "
        "from zizouqi.network import Server; "
        "server=Server(store=Catalog.load(sys.argv[1])); "
        "assert not any(name.split('.')[0] in "
        "('PyQt5','launcher_lib','numpy','cv2') for name in sys.modules)"
    )
    subprocess.run([sys.executable, '-c', script, str(rules)], check=True,
                   capture_output=True, timeout=15,
                   cwd=str(Path(__file__).resolve().parents[2]))
