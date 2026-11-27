"""Build the candidate x86 worker DLL, without installing game hooks."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import pefile

HERE = Path(__file__).resolve().parent
TOOLCHAIN = 'llvm-mingw-20240619-msvcrt-ubuntu-20.04-x86_64'
ARCHIVE_SHA = '8a78af8e05a707df02dae9e98e5277e92ba22b8d7f346db1ee3d603c7518ff12'


def write_signatures(raw, directory):
    game = pefile.PE(data=raw)
    signatures = []
    for name, start, end in [('sync_prefix_bytes', 0x64DAB0, 0x64DCB3),
                             ('facing_bytes', 0x4C93D0, 0x4C9467),
                             ('target_loop_bytes', 0x6F93BB, 0x6F93C1)]:
        data = game.get_data(start - 0x400000, end - start)
        signatures.append('static const unsigned char ' + name + '[] = {' +
                          ','.join(hex(b) for b in data) + '};')
    (directory / 'sync_signatures.h').write_text('\n'.join(signatures) + '\n')


def build():
    archive = HERE / 'toolchain' / (TOOLCHAIN + '.tar.xz')
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == ARCHIVE_SHA
    compiler = HERE / 'toolchain' / TOOLCHAIN / 'bin/i686-w64-mingw32-clang++'
    output = HERE / 'build/duohe_sync_candidate.dll'
    output.parent.mkdir(exist_ok=True)
    temporary = HERE / 'build/tmp'
    temporary.mkdir(exist_ok=True)
    environment = dict(os.environ, TMPDIR=str(temporary))
    raw = (HERE.parents[1] / 'gamemd.exe').read_bytes()
    assert hashlib.sha256(raw).hexdigest() == '6106557fab93c9be51e8d160a76d09be0befaa2c929e23ef94f81232b062fdc5'
    write_signatures(raw, output.parent)
    command = [str(compiler), '-std=c++17', '-O2', '-Wall', '-Wextra', '-Werror',
               '-shared', '-static', '-pthread', '-I' + str(HERE / 'build'),
               str(HERE / 'sync_worker.cpp'), str(HERE / 'sync_adapter.cpp'), '-o', str(output)]
    subprocess.run(command, check=True, env=environment)
    harness = HERE / 'build/duohe_worker_smoke.exe'
    subprocess.run([str(compiler), '-std=c++17', '-O2', '-Wall', '-Wextra', '-Werror',
                    '-static', str(HERE / 'windows_worker_smoke.cpp'), '-o', str(harness)],
                   check=True, env=environment)
    pe = pefile.PE(str(output))
    report = {
        'status': 'experimental-syringe-dll-disabled-by-default-not-deployed',
        'toolchain': TOOLCHAIN, 'toolchain_sha256': ARCHIVE_SHA,
        'toolchain_source': 'https://github.com/mstorsjo/llvm-mingw/releases/tag/20240619',
        'compiler': subprocess.check_output([str(compiler), '--version'], text=True).strip(),
        'command': command,
        'source_sha256': hashlib.sha256((HERE / 'sync_worker.cpp').read_bytes()).hexdigest(),
        'adapter_sha256': hashlib.sha256((HERE / 'sync_adapter.cpp').read_bytes()).hexdigest(),
        'smoke_exe_sha256': hashlib.sha256(harness.read_bytes()).hexdigest(),
        'dll_sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
        'machine': hex(pe.FILE_HEADER.Machine),
        'imports': {e.dll.decode(): [x.name.decode() if x.name else str(x.ordinal) for x in e.imports]
                    for e in pe.DIRECTORY_ENTRY_IMPORT},
        'exports': {x.name.decode(): hex(x.address) for x in pe.DIRECTORY_ENTRY_EXPORT.symbols},
        'runtime_limits': ['Not tested under Windows loader.',
                           'Registers one Syringe hook, original execution by default.',
                           'Call sync_shutdown before FreeLibrary, outside DllMain.'],
    }
    (HERE / 'build/windows_build.json').write_text(json.dumps(report, indent=2) + '\n')
    return output


if __name__ == '__main__':
    print(build())
