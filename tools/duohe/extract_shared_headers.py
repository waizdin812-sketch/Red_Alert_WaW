"""Resume pinned archive headers with bounded concurrent filesystem writes."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import tarfile
from pathlib import Path
from build_windows import HERE, TOOLCHAIN, ARCHIVE_SHA


def main():
    archive = HERE / 'toolchain' / (TOOLCHAIN + '.tar.xz')
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == ARCHIVE_SHA
    root = HERE / 'toolchain'
    prefix = TOOLCHAIN + '/generic-w64-mingw32/'
    def write(entry):
        target, content, mode = entry
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and target.stat().st_size == len(content) and target.read_bytes() == content:
            return
        target.write_bytes(content)
        target.chmod(mode & 0o777)
    pending, count = [], 0
    with ThreadPoolExecutor(max_workers=32) as pool, tarfile.open(archive, 'r|xz') as stream:
        for member in stream:
            if not member.name.startswith(prefix):
                continue
            path = Path(member.name)
            assert not path.is_absolute() and '..' not in path.parts
            if member.isdir():
                continue
            assert member.isfile(), 'Unexpected non-file shared header entry'
            pending.append((root / path, stream.extractfile(member).read(), member.mode))
            if len(pending) == 128:
                list(pool.map(write, pending))
                count += len(pending)
                pending.clear()
        list(pool.map(write, pending))
        count += len(pending)
    print(f'Verified or extracted {count} shared header files', flush=True)


if __name__ == '__main__':
    main()
