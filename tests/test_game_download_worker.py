from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import threading
from launcher_lib.core.game_update_mixin import _GameDownloadWorker, _GameUpdateFileWorker


def test_download_and_resume(tmp_path):
    source = tmp_path / 'source'
    source.mkdir()
    data = b'WAW-download-check' * 1000
    (source / 'test.bin').write_bytes(data)
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=str(source)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        for resume in (False, True):
            destination = tmp_path / ('resume' if resume else 'fresh')
            destination.mkdir()
            if resume:
                (destination / 'test.bin_v1.part').write_bytes(data[:101])
            worker = _GameDownloadWorker([f'http://127.0.0.1:{server.server_port}/test.bin'],
                str(destination), 'v1', {'test.bin': len(data)}, 0, len(data))
            worker.run()
            assert worker.error is None, worker.error
            assert (destination / 'test.bin_v1').read_bytes() == data
            assert not (destination / 'test.bin_v1.part').exists()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def test_file_worker_still_executes_operation():
    worker = _GameUpdateFileWorker(lambda x: x + 1, 4)
    worker.run()
    assert worker.error is None
    assert worker.result == 5
    assert not hasattr(worker, '_download_all')
