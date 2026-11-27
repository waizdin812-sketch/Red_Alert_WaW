"""Build and validate the standalone x86 DLL and its two Wine harnesses."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import pefile
from build_windows import ARCHIVE_SHA, HERE, TOOLCHAIN, write_signatures

GAME_SHA = '6106557fab93c9be51e8d160a76d09be0befaa2c929e23ef94f81232b062fdc5'


def publish(source, destination):
    with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as staged:
        try:
            with source.open('rb') as stream:
                shutil.copyfileobj(stream, staged)
            staged.close()
            shutil.copymode(source, staged.name)
            os.replace(staged.name, destination)
        finally:
            Path(staged.name).unlink(missing_ok=True)


def build():
    archive = HERE / 'toolchain' / (TOOLCHAIN + '.tar.xz')
    if hashlib.sha256(archive.read_bytes()).hexdigest() != ARCHIVE_SHA:
        raise ValueError('Unexpected compiler archive')
    raw = (HERE.parents[1] / 'gamemd.exe').read_bytes()
    if hashlib.sha256(raw).hexdigest() != GAME_SHA:
        raise ValueError('Reaudit changed game executable before building')
    default_compiler = HERE / 'toolchain' / TOOLCHAIN / 'bin/i686-w64-mingw32-clang++'
    compiler = os.environ.get('DUOHE_CXX', str(default_compiler))
    flags = [str(compiler), '-std=c++17', '-O2', '-Wall', '-Wextra', '-Werror',
             '-Wl,--no-insert-timestamp', '-static', '-pthread']
    output = HERE / 'build'
    output.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as scratch:
        temp = Path(scratch)
        write_signatures(raw, temp)
        sources = ['sync_worker.cpp', 'distance_worker.cpp', 'path_geometry_worker.cpp',
                   'duohe_runtime.cpp', 'sync_adapter.cpp']
        dll = temp / 'duohe.dll'
        cmd = flags + ['-shared', '-I' + scratch, *(str(HERE / s) for s in sources), '-o', str(dll)]
        env = dict(os.environ, TMPDIR=scratch)
        subprocess.run(cmd, check=True, env=env)
        with pefile.PE(str(dll)) as pe:
            machine = pe.FILE_HEADER.Machine
            exports = {s.name.decode() for s in pe.DIRECTORY_ENTRY_EXPORT.symbols}
            imports = {e.dll.decode().lower() for e in pe.DIRECTORY_ENTRY_IMPORT}
        required = {'SyringeHandshake', 'DuoheSyncPrefix', 'sync_compute', 'distance_batch',
                    'distance_one', 'sync_shutdown', 'distance_shutdown', 'duohe_shutdown',
                    'duohe_initialize', 'path_geometry_one', 'path_geometry_batch', 'path_geometry_parallel',
                    'duohe_parallel_for'}
        if machine != 0x14c or required - exports or imports - {'msvcrt.dll', 'kernel32.dll'}:
            raise ValueError(f'Unexpected PE contract: {machine:#x}, {required - exports}, {imports}')
        artifacts = [dll, HERE / 'duohe.ini']
        for name in ('worker', 'distance'):
            target = temp / f'unified_{name}_smoke.exe'
            subprocess.run(flags + ['-DTEST_UNIFIED', '-Wl,--image-base,0x10000000',
                           str(HERE / f'windows_{name}_smoke.cpp'), '-o', str(target)], check=True, env=env)
            artifacts.append(target)
        report = {'game_sha256': GAME_SHA, 'dll_sha256': hashlib.sha256(dll.read_bytes()).hexdigest(),
                  'machine': hex(machine), 'imports': sorted(imports), 'exports': sorted(exports),
                  'sdk_archive_sha256': ARCHIVE_SHA,
                  'source_sha256': {s: hashlib.sha256((HERE / s).read_bytes()).hexdigest()
                                    for s in [*sources, 'snapshot_pool.h', 'path_geometry.h']},
                  'command': cmd, 'compiler_version': subprocess.check_output(
                      [str(compiler), '--version'], text=True).splitlines()[0],
                  'default_sync_prefix': 0, 'status': 'experimental-not-deployed'}
        manifest = temp / 'unified_build.json'
        manifest.write_text(json.dumps(report, indent=2) + '\n')
        for artifact in [*artifacts, manifest]:
            publish(artifact, output / artifact.name)
    return output / 'duohe.dll'


if __name__ == '__main__':
    print(build())
