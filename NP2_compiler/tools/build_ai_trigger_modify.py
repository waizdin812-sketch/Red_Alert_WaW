"""Build the import-free 5903 AI controller for the 32-bit game.

Only the mapped code, zero-initialised data and relocation list are embedded.
The game has no new DLL or toolchain dependency.
"""
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
PATCH = ROOT / 'patch'
SOURCE = PATCH / 'ai_trigger_modify.c'
DATA = ('defense_stats', 'stats', 'regroup_stats', 'target_stats', 'kite_stats', 'jam_stats',
        'combat_stats', 'jam_enabled', 'strategy_stats', 'order_stats', 'audit')
FUNCTIONS = ('factory_hook', 'loss_hook', 'hook', 'infantry_hook', 'weight_hook', 'unit_target_hook',
             'infantry_target_hook', 'team_route_hook')
EXPORTS = FUNCTIONS + DATA
BASE = 0x10000000


def cross_compile(out):
    """Same i386 relocation format as build_sensor_separation, MS extensions on."""
    from elftools.elf.elffile import ELFFile

    obj, exe = out / 'ai.o', out / 'ai.elf'
    subprocess.run([
        'clang', '-x', 'c++', '--target=i386-linux-gnu', '-std=c++14',
        '-fms-extensions', '-fasm-blocks', '-Os', '-ffreestanding',
        '-fno-exceptions', '-fno-rtti', '-fno-stack-protector', '-fno-builtin',
        '-fno-asynchronous-unwind-tables', '-fno-pic', '-fno-pie',
        '-mno-sse', '-mstack-alignment=4', '-fno-strict-aliasing',
        '-Werror=return-type', '-Wframe-larger-than=3000',
        '-c', str(SOURCE), '-o', str(obj)], check=True)
    subprocess.run(['ld', '-m', 'elf_i386', '-Ttext', hex(BASE), '--emit-relocs',
                    '-e', 'hook', str(obj), '-o', str(exe)], check=True)
    with exe.open('rb') as stream:
        elf = ELFFile(stream)
        secs = [s for s in elf.iter_sections() if s['sh_flags'] & 2 and s['sh_size']]
        assert min(s['sh_addr'] for s in secs) == BASE
        image = bytearray(max(s['sh_addr'] + s['sh_size'] for s in secs) - BASE)
        for s in secs:
            start = s['sh_addr'] - BASE
            if s['sh_type'] != 'SHT_NOBITS':
                image[start:start+s['sh_size']] = s.data()
        sym = elf.get_section_by_name('.symtab')
        assert not any(s.name and s['st_shndx'] == 'SHN_UNDEF' for s in sym.iter_symbols())
        exports = {s.name: s['st_value'] - BASE for s in sym.iter_symbols() if s.name in EXPORTS}
        relocs, absolute_calls = [], []
        for s in elf.iter_sections():
            if s['sh_type'] != 'SHT_REL' or not elf.get_section(s['sh_info'])['sh_flags'] & 2:
                continue
            for r in s.iter_relocations():
                kind = r['r_info_type']
                assert kind in (1, 2), (s.name, kind)
                if r['r_info_sym'] == 0 or sym.get_symbol(r['r_info_sym'])['st_shndx'] == 'SHN_ABS':
                    assert kind == 2
                    absolute_calls.append(r['r_offset'] - BASE)
                    continue
                if kind == 1:
                    relocs.append(r['r_offset'] - BASE)
    return bytes(image), exports, relocs, absolute_calls


def msvc(out):
    import pefile
    vswhere = Path('C:/Program Files (x86)/Microsoft Visual Studio/Installer/vswhere.exe')
    vs = Path(subprocess.check_output([str(vswhere), '-latest', '-property',
                                      'installationPath'], text=True).strip())
    vc = sorted((vs/'VC/Tools/MSVC').iterdir())[-1]/'bin/Hostx64/x86'
    obj, dll = out/'ai.obj', out/'ai.dll'
    subprocess.run([str(vc/'cl.exe'), '/nologo', '/TP', '/c', '/O2', '/GS-',
                    '/Zl', '/Fo'+str(obj), str(SOURCE)], check=True)
    subprocess.run([str(vc/'link.exe'), '/nologo', '/dll', '/noentry', '/nodefaultlib',
                    '/machine:x86', '/base:'+hex(BASE), '/dynamicbase:no', '/Brepro',
                    *['/export:'+n for n in FUNCTIONS], *['/export:'+n+',DATA' for n in DATA],
                    '/out:'+str(dll), str(obj)], check=True)
    with pefile.PE(str(dll)) as p:
        assert not hasattr(p, 'DIRECTORY_ENTRY_IMPORT') and p.OPTIONAL_HEADER.ImageBase == BASE
        image = p.get_memory_mapped_image().ljust(p.OPTIONAL_HEADER.SizeOfImage, b'\0')
        exports = {s.name.decode(): s.address for s in p.DIRECTORY_ENTRY_EXPORT.symbols}
        relocs = [e.rva for b in p.DIRECTORY_ENTRY_BASERELOC for e in b.entries if e.type == 3]
        assert all(e.type in (0, 3) for b in p.DIRECTORY_ENTRY_BASERELOC for e in b.entries)
    return image, exports, relocs, []


def main():
    tmp = Path(os.environ['TMPDIR'] if os.name != 'nt' else os.environ['TEMP']).resolve(strict=True)
    with tempfile.TemporaryDirectory(dir=tmp, prefix='np2-ai-') as work:
        image, exports, relocs, absolute_calls = (msvc if os.name == 'nt' else cross_compile)(Path(work))
    assert set(EXPORTS) == set(exports) and len(set(relocs)) == len(relocs)
    assert all(0 <= x < len(image) for x in exports.values())
    assert all(0 <= x <= len(image)-4 and BASE <= int.from_bytes(image[x:x+4], 'little')
               <= BASE+len(image) for x in relocs)
    for x in absolute_calls:
        native = BASE+x+4+int.from_bytes(image[x:x+4], 'little', signed=True)
        assert image[x-1] in (0xe8,0xe9) and 0x400000 <= native < 0x7e1000, (x, hex(native))
    sources = [SOURCE, *sorted(PATCH.glob('ai_strategy*.h'))]
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    meta = dict(image_base=BASE, exports=dict(sorted(exports.items())), relocs=sorted(relocs),
                absolute_calls=sorted(absolute_calls),
                source_sha256=hashes[SOURCE.name], sources=hashes)
    encoded = base64.b85encode(zlib.compress(image, 9))
    text = ('"""Generated by tools/build_ai_trigger_modify.py; do not edit."""\n'
            'import base64, zlib\nMETA = '+repr(meta)+'\n'
            'IMAGE = zlib.decompress(base64.b85decode('+repr(encoded)+'))\n')
    (PATCH/'ai_trigger_modify_payload.py').write_text(text, encoding='utf8')
    print(json.dumps(dict(image_size=len(image), relocations=len(relocs), exports=exports)))


if __name__ == '__main__':
    main()
