"""Generate attribution trampolines; assembler is a development dependency only."""
from pathlib import Path
import sys
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
from capstone import Cs, CS_ARCH_X86, CS_MODE_32, x86

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from NP2_compiler.patch.animation_unit_rules import type_flag_reader

BASE = 0x1000000
CTX = BASE + 0xF000
HOOKS = {
    'explosion': (0x738743, 'e85897ceff'),
    'alternate_explosion': (0x738879, 'e82296ceff'),
    'voxel_init': (0x7493C3, '33db8dbeb0000000'),
    'muzzle': (0x6FF3C2, 'e8d92ad2ff'),
    'trailer': (0x42431D, 'e87edbffff'),
    'voxel': (0x702397, 'e814700400'),
    'voxel_damage': (0x74A1E1, 'e89af0d3ff'),
    'debris_area': (0x423EAB, 'e8d0530600'),
    'debris': (0x7024AA, 'e8f1f9d1ff'),
    'bullet_crc': (0x5F6259, 'e8b2a1e1ff'),
    'bullet_scope': (0x4690B0, '558bec83e4f8'),
    'bullet_update_scope': (0x4666E0, '558bec83e4f8'),
    'anim_scope': (0x423AC0, '558bec83e4f8'),
    'bounce_scope': (0x423930, '83ec3c5355'),
    'anim_init': (0x421EF4, '8986d0000000'),
    'anim_damage': (0x424647, 'e8344c0600'),
    'bounce_damage': (0x423A7D, 'ff926c010000'),
    'rad_create': (0x4691C3, 'e818201f00'),
    'rad_add': (0x469206, 'e825231f00'),
    'rad_damage': (0x4DA629, 'ff906c010000'),
    'anim_crc': (0x425443, 'e808c90700'),
    'rad_crc': (0x65B3B0, '8b44240450'),
    'rad_init': (0x65B228, 'c70610087f00'),
    'bullet_init': (0x466397, '899eb0000000'),
    'bullet_construct': (0x466501, '89b1b0000000'),
}


def generate():
    blocks, labels = [], {}
    cursor = BASE

    def add(name, source):
        nonlocal cursor
        code = bytes(Ks(KS_ARCH_X86, KS_MODE_32).asm(source, addr=cursor)[0])
        labels[name] = cursor
        blocks.append((cursor, code))
        cursor += len(code)

    flag = type_flag_reader(b'AnimeFromWarhead', art=True)
    rad_flag = cursor + len(flag)
    flag += type_flag_reader(b'RadFromWeapon', art=False)
    debris_flag = cursor + len(flag)
    flag += type_flag_reader(b'DebrisFromWarhead', art=True)
    voxel_flag = cursor + len(flag)
    flag += type_flag_reader(b'DebrisFromWarhead', art=False)
    flag_addr = cursor
    cursor += len(flag)
    add('resolve', '''push ebx; push esi; push edi; mov ebx,eax; xor eax,eax;
        test ebx,ebx; jle finish; mov esi,dword ptr [0xA8EC7C]; mov edi,dword ptr [0xA8EC88];
        test esi,esi; jz absent; test edi,edi; jle absent;
        again: mov eax,dword ptr [esi]; test eax,eax; jz next;
        cmp dword ptr [eax+0x10],ebx; jne next; cmp byte ptr [eax+0x90],0; je absent;
        cmp dword ptr [eax+0x6c],0; jle absent; jmp finish;
        next: add esi,4; dec edi; jnz again;
        absent: xor eax,eax;
        finish: pop edi; pop esi; pop ebx; ret''')
    add('house', '''mov edx,eax; shr edx,16; cmp edx,0xAD02; jne absent;
        and eax,0xffff; dec eax; cmp eax,dword ptr [0xA80238]; jae absent;
        mov edx,dword ptr [0xA8022C]; test edx,edx; jz absent;
        mov eax,dword ptr [edx+eax*4]; ret; absent: xor eax,eax; ret''')
    for kind, entry in [('bullet', 0x4690B0), ('bullet_update', 0x4666E0),
                        ('anim', 0x423AC0), ('bounce', 0x423930)]:
        body = cursor
        if kind == 'bounce':
            add(kind + '_body', f'sub esp,0x3c; push ebx; push ebp; jmp {entry+5}')
        else:
            add(kind + '_body', f'push ebp; mov ebp,esp; and esp,0xfffffff8; jmp {entry+6}')
        if kind.startswith('bullet'):
            setup = f'''mov dword ptr [{CTX}],0; mov dword ptr [{CTX+4}],0;
                cmp byte ptr [ecx+0x23],0xd8; jne ready;
                mov eax,dword ptr [ecx+0x18]; mov dword ptr [{CTX}],eax;
                movzx eax,word ptr [ecx+0x21]; or eax,0xAD020000;
                mov dword ptr [{CTX+4}],eax; ready:'''
        else:
            setup = f'''mov dword ptr [{CTX}],0; mov dword ptr [{CTX+4}],0;
                mov eax,[ecx+0x124]; mov edx,eax; shr edx,16; cmp edx,0xAD02; jne ready;
                mov dword ptr [{CTX+4}],eax; mov eax,[ecx+0xd0]; mov dword ptr [{CTX}],eax; ready:'''
        add(kind + '_scope', f'''push ebp; mov ebp,esp;
            push dword ptr [{CTX}]; push dword ptr [{CTX+4}];
            pushfd; pushad; {setup} popad; popfd;
            ''' + ('push dword ptr [ebp+8];' if kind == 'bullet' else '') + f'''
            call {body}; pushfd; pushad;
            mov eax,dword ptr [ebp-4]; mov dword ptr [{CTX}],eax;
            mov eax,dword ptr [ebp-8]; mov dword ptr [{CTX+4}],eax;
            popad; popfd; mov esp,ebp; pop ebp; ''' + ('ret 4' if kind == 'bullet' else 'ret'))
    # AD03 is a carrier only. Do not grant a muzzle animation damage credit
    # simply because a descendant may opt in. AD02 enables actual damage.
    for name, offset in [('muzzle', 0), ('explosion', 0), ('alternate_explosion', 0x9c)]:
        # The alternate explosion call holds &unit->Location in ESI.
        resume = HOOKS[name][0] + 5
        add(name, f'''call 0x421ea0; pushfd; pushad; test eax,eax; jz done;
        sub esi,{offset};
        mov edi,eax; mov ecx,[edi+0xc8]; test ecx,ecx; jz done;
        cmp dword ptr [ecx+0x308],0; je done;
        mov eax,[esi+0x21c]; test eax,eax; jz done;
        mov eax,[eax+0x30]; inc eax; or eax,0xad030000; mov [edi+0x124],eax;
        mov eax,[esi+0x10]; mov [edi+0xd0],eax;
        done: popad; popfd; jmp {resume}''')
    add('trailer', f'''call 0x421ea0; pushfd; pushad; test eax,eax; jz done;
        mov edi,eax; mov ebx,[esi+0x124]; mov eax,ebx; shr eax,16;
        and eax,0xfffe; cmp eax,0xad02; jne done;
        mov ecx,[edi+0xc8]; call {debris_flag}; test eax,eax; jnz enabled;
        cmp word ptr [edi+0x126],0xad02; je done;
        mov ecx,[edi+0xc8]; test ecx,ecx; jz done;
        cmp dword ptr [ecx+0x308],0; je done;
        or ebx,0x10000; jmp copy;
        enabled: and ebx,0xfffeffff;
        copy: mov [edi+0x124],ebx; mov eax,[esi+0xd0]; mov [edi+0xd0],eax;
        done: popad; popfd; jmp 0x424322''')
    add('voxel_init', '''xor ebx,ebx; lea edi,[esi+0xb0]; mov [esi+0x144],ebx; jmp 0x7493cb''')
    add('voxel', f'''call 0x7493b0; pushfd; pushad; test eax,eax; jz done;
        mov edi,eax; mov ecx,[edi+0x104]; call {voxel_flag}; test eax,eax; jz done;
        mov eax,[esi+0x10]; mov [edi+0xac],eax;
        mov dword ptr [edi+0x144],0x564f5834;
        done: popad; popfd; jmp 0x70239c''')
    add('voxel_damage', f'''pushfd; pushad;
        cmp dword ptr [ebx+0x144],0x564f5834; jne done;
        mov eax,[ebx+0x10c]; test eax,eax; jz done; mov [esp+48],eax;
        mov eax,[ebx+0xac]; call {labels['resolve']}; mov [esp+36],eax;
        done: popad; popfd; call 0x489280; jmp 0x74a1e6''')
    # The dying Techno, not its killer, owns death debris.
    add('debris', f'''call 0x421ea0; pushfd; pushad; test eax,eax; jz done;
        mov edi,eax; mov ecx,[edi+0xc8]; call {debris_flag}; test eax,eax; jnz enabled;
        mov ecx,[edi+0xc8]; call {flag_addr}; test eax,eax; jz done;
        enabled:
        mov dword ptr [edi+0x124],0;
        mov eax,[esi+0x21c]; test eax,eax; jz done;
        mov eax,[eax+0x30]; inc eax; or eax,0xad020000; mov [edi+0x124],eax;
        mov eax,[esi+0x10]; mov [edi+0xd0],eax;
        done: popad; popfd; jmp 0x7024af''')
    add('anim_init', f'''mov [esi+0xd0],eax; pushfd; pushad;
        mov dword ptr [esi+0x124],0;
        cmp dword ptr [{CTX+4}],0; je done;
        mov ecx,[esi+0xc8]; call {flag_addr}; test eax,eax; jz done;
        mov eax,dword ptr [{CTX}]; mov dword ptr [esi+0xd0],eax;
        mov eax,dword ptr [{CTX+4}]; mov dword ptr [esi+0x124],eax;
        done: popad; popfd; jmp 0x421efa''')
    add('rad_init', '''mov dword ptr [esi+0x18],0;
        mov word ptr [esi+0x21],0; mov byte ptr [esi+0x23],0;
        mov dword ptr [esi],0x7f0810; jmp 0x65b22e''')
    add('bullet_init', '''mov dword ptr [esi+0x18],0; mov word ptr [esi+0x21],0;
        mov byte ptr [esi+0x23],0; mov dword ptr [esi+0xb0],ebx; jmp 0x46639d''')
    add('bullet_construct', f'''mov dword ptr [ecx+0xb0],esi; pushfd; pushad;
        mov dword ptr [ecx+0x18],0; mov word ptr [ecx+0x21],0; mov byte ptr [ecx+0x23],0;
        test esi,esi; jz done;
        mov eax,dword ptr [esi+0x10]; mov dword ptr [ecx+0x18],eax;
        mov eax,dword ptr [esi+0x21c]; test eax,eax; jz done;
        mov eax,dword ptr [eax+0x30]; inc eax; mov word ptr [ecx+0x21],ax; mov byte ptr [ecx+0x23],0xd8;
        done: popad; popfd; jmp 0x466507''')
    for name, obj, idoff, houseoff in [('anim_damage', 'esi', 0xd0, 0x124),
                                     ('debris_area', 'esi', 0xd0, 0x124),
                                     ('bounce_damage', 'ebp', 0xd0, 0x124),
                                     ('rad_damage', 'edi', 0x18, 0x20)]:
        start = ''
        if name == 'rad_damage':
            start = '''mov ecx,esi; mov edx,dword ptr [ecx]; sub esp,12; mov eax,esp; push eax;
                call dword ptr [edx+0x48]; push eax; mov ecx,0x87f7e8; call 0x565730;
                add esp,12; test eax,eax; jz done; mov edi,dword ptr [eax+0x14c]; test edi,edi; jz done;
                cmp dword ptr [edi],0x7f0810; jne done;
                cmp byte ptr [edi+0x23],0xd8; jne done;'''
        house = (f'mov eax,dword ptr [{obj}+{houseoff}];' if name != 'rad_damage' else
                 'movzx eax,word ptr [edi+0x21]; or eax,0xAD020000;')
        arg = 36 if name in ('anim_damage','debris_area') else 48
        housearg = 48 if arg == 36 else 60
        tail = ('call 0x489280; jmp 0x42464c' if name == 'anim_damage' else
                'call 0x489280; jmp 0x423eb0' if name == 'debris_area' else
                'call dword ptr [edx+0x16c]; jmp 0x423a83' if name == 'bounce_damage' else
                'call dword ptr [eax+0x16c]; jmp 0x4da62f')
        add(name, f'''pushfd; pushad; {start} {house} call {labels['house']};
            test eax,eax; jz done; mov dword ptr [esp+{housearg}],eax;
            mov eax,dword ptr [{obj}+{idoff}]; call {labels['resolve']};
            mov dword ptr [esp+{arg}],eax;
            done: popad; popfd; {tail}''')
    for name in ('rad_create', 'rad_add'):
        pre = ('call 0x65b1e0; pushfd; pushad; mov edi,eax;' if name == 'rad_create' else
               'pushfd; pushad; mov edi,ecx;')
        add(name, pre + f'''test edi,edi; jz done;
            mov dword ptr [edi+0x18],0; mov word ptr [edi+0x21],0; mov byte ptr [edi+0x23],0;
            cmp dword ptr [{CTX+4}],0; je done;
            mov ecx,[esi+0x130]; call {rad_flag}; test eax,eax; jz done;
            mov eax,dword ptr [{CTX}]; mov dword ptr [edi+0x18],eax;
            mov eax,dword ptr [{CTX+4}]; mov word ptr [edi+0x21],ax; test eax,eax; setnz al;
            neg al; and al,0xd8; mov byte ptr [edi+0x23],al;
            done: popad; popfd; ''' + ('jmp 0x4691c8' if name == 'rad_create' else
                                    'call 0x65b530; jmp 0x46920b'))
    add('bullet_crc', '''call 0x410410; pushfd; pushad;
        cmp dword ptr [esi],0x7e46e4; jne done;
        cmp byte ptr [esi+0x23],0xd8; jne done;
        push dword ptr [esi+0x18]; mov ecx,edi; call 0x4a1d50;
        movzx eax,word ptr [esi+0x21]; push eax; mov ecx,edi; call 0x4a1d50;
        done: popad; popfd; jmp 0x5f625e''')
    add('anim_crc', '''call 0x4a1d50; pushfd; pushad;
        mov eax,[esi+0x124]; mov edx,eax; shr edx,16; and edx,0xfffe; cmp edx,0xAD02; jne done;
        push eax; mov ecx,edi; call 0x4a1d50;
        done: popad; popfd; jmp 0x425448''')
    add('rad_crc', '''pushfd; pushad; mov esi,ecx; mov edi,dword ptr [esp+40];
        push edi; call 0x410410;
        cmp byte ptr [esi+0x23],0xd8; jne done;
        push dword ptr [esi+0x18]; mov ecx,edi; call 0x4a1d50;
        movzx eax,word ptr [esi+0x21]; push eax; mov ecx,edi; call 0x4a1d50;
        done: popad; popfd; ret 4''')
    code = flag + b''.join(c for _, c in blocks)
    rel, absolute = [], []
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.detail = True
    for addr, blob in blocks:
        for i in md.disasm(blob, addr):
            if i.mnemonic in ('call', 'jmp') and i.operands[0].type == x86.X86_OP_IMM:
                if not BASE <= i.operands[0].imm < BASE + 0x10000:
                    assert i.imm_size == 4
                    rel.append(i.address - BASE + i.imm_offset)
            for op in i.operands:
                if op.type == x86.X86_OP_MEM and op.mem.base == 0 and BASE <= op.mem.disp < BASE + 0x10000:
                    assert i.disp_size == 4
                    absolute.append(i.address - BASE + i.disp_offset)
    out = Path('NP2_compiler/patch/animation_damage_record_payload.py')
    out.write_text('"""Generated x86 bytes; assembler not required at runtime."""\nimport struct\n' +
        'BASE = ' + hex(BASE) + '\nHOOKS = ' + repr(HOOKS) + '\nENTRIES = ' + repr(labels) +
        '\nREL32 = ' + repr(rel) + '\nABS32 = ' + repr(absolute) +
        '\nCODE = bytes.fromhex(' + repr(code.hex()) + ')\n' + '''
def build(base):
    delta = base - BASE
    code = bytearray(CODE)
    for off in REL32:
        struct.pack_into('<i', code, off, struct.unpack_from('<i', code, off)[0] - delta)
    for off in ABS32:
        struct.pack_into('<I', code, off, struct.unpack_from('<I', code, off)[0] + delta)
    return bytes(code), {k: v + delta for k, v in ENTRIES.items()}
''', encoding='utf8')
    print('payload bytes', len(code), 'relocations', len(rel) + len(absolute))


if __name__ == '__main__':
    generate()

