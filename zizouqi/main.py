"""CLI entry point; direct VS Code execution and module execution both work."""
import argparse
import asyncio
from pathlib import Path
import ssl
import sys

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    __package__ = 'zizouqi'


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest='cmd')
    parser.set_defaults(cmd='play')
    assets_parser = commands.add_parser('assets')
    assets_parser.add_argument('--game-dir')
    play_parser = commands.add_parser('play')
    play_parser.add_argument('--game-dir')
    play_parser.add_argument('--screenshot')
    export_parser = commands.add_parser('export-rules')
    export_parser.add_argument('--output', default='zizouqi-server-rules.json')
    export_parser.add_argument('--game-dir')
    server_parser = commands.add_parser('server')
    server_parser.add_argument('--host', default='127.0.0.1')
    server_parser.add_argument('--port', type=int, default=8765)
    server_parser.add_argument('--catalog')
    server_parser.add_argument('--cert')
    server_parser.add_argument('--key')
    args = parser.parse_args()
    if args.cmd == 'server':
        from .network import Server
        from .catalog import Catalog
        if bool(args.cert) != bool(args.key):
            parser.error('--cert and --key must be used together')
        context = None
        if args.cert:
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.load_cert_chain(args.cert, args.key)
        catalog = Catalog.load(args.catalog) if args.catalog else None

        async def go():
            service = Server(args.host, args.port, store=catalog)
            server = await service.run(ssl=context)
            print(f'listening on {args.host}:{args.port}', flush=True)
            try:
                await server.serve_forever()
            finally:
                await service.close()
        try:
            asyncio.run(go())
        except KeyboardInterrupt:
            pass
        return
    from .assets import AssetStore, ROOT
    game_dir = Path(getattr(args, 'game_dir', None) or ROOT)
    if args.cmd == 'play':
        from PyQt5.QtCore import Qt
        from PyQt5.QtWidgets import QApplication, QFileDialog, QMessageBox
        QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
        app = QApplication([])
        if not any(game_dir.glob('*.mix')):
            chosen = QFileDialog.getExistingDirectory(None, '选择 WAW 游戏资源目录', str(game_dir))
            if not chosen:
                return
            game_dir = Path(chosen)
        try:
            store = AssetStore(game_dir)
        except (OSError, ValueError) as exc:
            QMessageBox.critical(None, '无法加载 WAW 资源', str(exc))
            return
    else:
        store = AssetStore(game_dir)
    if args.cmd == 'assets':
        print(store.summary())
    elif args.cmd == 'export-rules':
        from .catalog import export
        export(store, args.output)
        print('Exported server rules to ' + args.output)
    else:
        from .desktop import DesktopWindow
        window = DesktopWindow(store)
        window.show()
        if args.cmd == 'play' and getattr(args, 'screenshot', None):
            from PyQt5.QtCore import QTimer
            def capture():
                offer = next(item for item in window.game.shop[0]
                             if store.heroes[item['unit_id']]['cost'] <= window.game.gold[0])
                uid = window.game.buy(0, offer['id'])
                window.game.deploy(0, uid, 5.5, 5.5)
                window._render()
                if not window.grab().save(args.screenshot):
                    raise RuntimeError('could not write screenshot')
                app.quit()
            QTimer.singleShot(1800, capture)
        raise SystemExit(app.exec_())


if __name__ == '__main__':
    main()
