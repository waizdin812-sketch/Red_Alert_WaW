"""Restore complete, readable schema-2 text from a compact in-game DEBUG.txt."""
import argparse
from contextlib import contextmanager
import gzip
import hashlib
import mmap
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
MARKER = b'[Fuck_RE] HISTORY_BEGIN schema=3 '

def helper():
    if os.name == 'nt':
        executable = HERE / 'expand_history.exe'
        if not executable.is_file():
            raise FileNotFoundError(f'Missing offline reader: {executable}')
        return executable
    sources = sorted(HERE.glob('*.h')) + [HERE/'expand_history.cpp', HERE/'vendor/lz4/lz4.h', HERE/'vendor/lz4/lz4.c']
    digest = hashlib.sha256()
    for source in sources:
        digest.update(source.read_bytes())
    cache = Path(os.environ.get('XDG_CACHE_HOME', Path.home()/'.cache'))/'waw-re-history'
    cache.mkdir(parents=True, exist_ok=True)
    executable = cache / ('expand-' + digest.hexdigest()[:20])
    if not executable.exists():
        with tempfile.TemporaryDirectory(dir=cache) as directory:
            tmp = Path(directory)/'reader'
            subprocess.run([os.environ.get('CXX','c++'), '-std=c++17', '-O2',
                            str(HERE/'expand_history.cpp'), '-x', 'c++', str(HERE/'vendor/lz4/lz4.c'),
                            '-o', str(tmp)], check=True)
            os.replace(tmp, executable)
    return executable

@contextmanager
def plain_path(path):
    path = Path(path)
    if path.suffix.lower() != '.gz':
        yield path
        return
    with tempfile.TemporaryDirectory(prefix='re-history-') as work:
        plain = Path(work)/'DEBUG.txt'
        with gzip.open(path,'rb') as src, plain.open('wb') as out:
            shutil.copyfileobj(src,out,1024*1024)
        yield plain

def compact(path):
    if not path.stat().st_size:
        return False
    with path.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
        return data.find(MARKER) >= 0

@contextmanager
def expanded_path(path):
    with plain_path(path) as plain:
        if not compact(plain):
            yield plain
            return
        with tempfile.TemporaryDirectory(prefix='re-expand-') as work:
            target = Path(work)/'expanded.txt'
            with target.open('wb') as out:
                subprocess.run([str(helper()),str(plain)], stdout=out, check=True)
            yield target

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('debug',type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    with args.output.open('xb') as out:
        try:
            with plain_path(args.debug) as plain:
                subprocess.run([str(helper()),str(plain)],stdout=out,check=True)
        except BaseException:
            out.close()
            args.output.unlink()
            raise

if __name__ == '__main__':
    main()
