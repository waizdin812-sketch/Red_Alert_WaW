"""Stage a pinned portable runtime only within this experiment directory."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = 'wine-10.0-amd64-wow64'
SHA = 'aeebbbf239e548f0136f1cd72a2e109dd9a572a8f703da3c09fa40d74d5c255f'


def main():
    root = HERE / 'runtime'
    archive = root / (NAME + '.tar.xz')
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == SHA
    def write(item):
        target, data, mode = item
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        target.chmod(mode & 0o777)
    pending, links, count = [], [], 0
    with ThreadPoolExecutor(max_workers=32) as pool, tarfile.open(archive, 'r|xz') as stream:
        for member in stream:
            path = Path(member.name)
            assert not path.is_absolute() and '..' not in path.parts and path.parts[0] == NAME
            target = root / path
            if member.isdir():
                continue
            if member.issym():
                link = Path(member.linkname)
                assert not link.is_absolute() and '..' not in link.parts
                links.append((target, member.linkname))
                continue
            assert member.isfile()
            pending.append((target, stream.extractfile(member).read(), member.mode))
            if len(pending) >= 64:
                list(pool.map(write, pending))
                count += len(pending)
                pending.clear()
        list(pool.map(write, pending))
        count += len(pending)
    for target, link in links:
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.is_symlink():
            assert target.readlink() == Path(link)
        else:
            target.symlink_to(link)
    report = {'name': NAME, 'archive_sha256': SHA, 'regular_files': count,
              'source': 'https://github.com/Kron4ek/Wine-Builds/releases/tag/10.0',
              'status': 'extracted-not-yet-runtime-tested'}
    (root / 'wine_manifest.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
