"""Serialize patch managers and verify unique temporary files before replacement."""
import contextlib
import os
import tempfile
import threading
import time

_LOCK = threading.Lock()


def transient_error(exc):
    return isinstance(exc, OSError) and (getattr(exc, 'winerror', None) in (5, 32, 33) or exc.errno in (13, 16))


@contextlib.contextmanager
def patch_lock(path, timeout=3.0):
    if not _LOCK.acquire(timeout=timeout):
        raise RuntimeError('另一个补丁任务正在执行，请稍后重试')
    stream = None
    locked = False
    try:
        if os.name == 'nt':
            import msvcrt
            stream = open(os.path.abspath(path) + '.patch.lock', 'a+b')
            if os.path.getsize(stream.name) == 0:
                stream.write(b'0')
                stream.flush()
            deadline = time.monotonic() + timeout
            while True:
                try:
                    stream.seek(0)
                    msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
                    locked = True
                    break
                except OSError:
                    if time.monotonic() >= deadline:
                        raise RuntimeError('同目录的另一个启动器正在处理补丁，请稍后重试')
                    time.sleep(.1)
        yield
    finally:
        try:
            if stream is not None:
                try:
                    if locked:
                        stream.seek(0)
                        msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
                finally:
                    stream.close()
        finally:
            _LOCK.release()


def replace_verified(path, data, checker):
    fd, temporary = tempfile.mkstemp(prefix='.waw-patch-', suffix='.tmp', dir=os.path.dirname(os.path.abspath(path)))
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if not checker(temporary, strict=True):
            raise ValueError('补丁临时文件复核失败，原文件未替换')
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            try:
                os.remove(temporary)
            except OSError:
                pass
