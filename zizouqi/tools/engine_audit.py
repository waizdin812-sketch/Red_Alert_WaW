"""Export complete raw INI relationships and reproducible current-EXE evidence.

Run: conda run -n waw2 python -m zizouqi.tools.engine_audit
Dependencies pefile/capstone are research-only, never imported by the game.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
from collections import deque

from zizouqi.assets import AssetStore, ROOT


def export_units(store):
    units = {}
    for category in ('infantrytypes', 'vehicletypes'):
        for uid in store.rules.get(category, {}).values():
            rules = store.unit(uid)
            image = rules.get('image', uid)
            art = store.art.get(image, {})
            weapons = {}
            for slot, name in rules.items():
                if not re.fullmatch(r'(elite)?(primary|secondary|weapon\d+)', slot):
                    continue
                weapon = store.rules.get(name, {})
                projectile = store.rules.get(weapon.get('projectile', ''), {})
                warhead = store.rules.get(weapon.get('warhead', ''), {})
                effects = set()
                for section in (weapon, projectile, warhead):
                    for key, value in section.items():
                        if any(token in key for token in ('anim', 'trailer', 'particle')):
                            effects.update(v.strip() for v in value.split(',') if v.strip())
                weapons[slot] = dict(id=name, rules=weapon,
                    projectile=dict(id=weapon.get('projectile'), rules=projectile),
                    warhead=dict(id=weapon.get('warhead'), rules=warhead),
                    effects={name:dict(rules=store.rules.get(name, {}),
                                      art=store.art.get(name, {})) for name in sorted(effects)})
            resources = {}
            for suffix in ('', 'tur', 'barl'):
                for extension in ('.shp', '.vxl', '.hva'):
                    filename = image+suffix+extension
                    source = store.source(filename)
                    if source:
                        resources[filename] = source
            units[uid] = dict(category=category, name=store.name(uid), rules=rules,
                art=art, sequence=store.art.get(art.get('sequence', ''), {}),
                weapons=weapons, resources=resources)
    return units


def binary_evidence(path):
    import pefile
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    raw = path.read_bytes()
    pe = pefile.PE(data=raw)
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    # Addresses from checked-in YRpp, candidates until control flow is verified.
    candidates = {'Infantry_ctor': 0x517A50, 'Weapon_ctor': 0x771C70,
                  'Weapon_CalculateSpeed': 0x7729F0,
                  'Bullet_Construct': 0x4664C0, 'Bullet_Fire': 0x468D80,
                  'Bullet_Detonate': 0x4690B0, 'AnimType_ctor': 0x427530,
                  'Unit_UpdateRotation': 0x736990, 'Unit_UpdateFiring': 0x736DF0,
                  'Unit_Explode': 0x738680, 'InfantryType_ctor': 0x5236A0,
                  'WarheadType_ctor': 0x75CEC0,
                  'Infantry_FiringAI_frame_gate': 0x5209A0,
                  'Infantry_FiringAI_action_selection': 0x520888,
                  'Infantry_FiringAI_fireframe_selection': 0x52094C,
                  'Infantry_ReadSequence': 0x523D00,
                  'Damage_GetTotalDamage': 0x489180,
                  'Projectile_CalculateVelocity': 0x48AB90,
                  'Projectile_GetGravity': 0x48ACF0,
                  'Anim_ctor': 0x421EA0, 'Anim_Start': 0x424CE0,
                  'Anim_Middle': 0x424F00}
    blocks = {}
    for label, address in candidates.items():
        try:
            data = pe.get_data(address-pe.OPTIONAL_HEADER.ImageBase, 256)
            blocks[label] = dict(address=hex(address), status='candidate-unverified',
                instructions=[dict(address=hex(i.address), bytes=i.bytes.hex(),
                                   mnemonic=i.mnemonic, operands=i.op_str)
                              for i in decoder.disasm(data, address)])
        except pefile.PEFormatError as exc:
            blocks[label] = dict(address=hex(address), error=str(exc))
    terms = ('Primary', 'Secondary', 'ElitePrimary', 'EliteSecondary', 'FireUp',
             'FireProne', 'SecondaryFire', 'SecondaryProne', 'Sequence', 'Burst',
             'Verses', 'EVerses', 'ROF', 'AnimList', 'PrimaryFireFLH',
             'SecondaryFireFLH', 'Voxel', 'Turret', 'Damage', 'Warhead',
             'Projectile', 'Speed', 'Gravity', 'ROT', 'Arcing', 'Inviso',
             'Rate', 'Start', 'End', 'LoopStart', 'LoopEnd', 'LoopCount',
             'Next', 'TrailerAnim', 'AttachedParticleSystem', 'IsLaser',
             'IsElectricBolt', 'IsRailgun', 'InfDeath', 'CellSpread',
             'ProneDamage', 'DeployedDamage')
    strings = {}
    for term in terms:
        pattern = re.compile(re.escape(term.encode('ascii'))+b'\x00', re.IGNORECASE)
        matches = []
        for match in pattern.finditer(raw):
            offset = match.start()
            try:
                va = pe.OPTIONAL_HEADER.ImageBase+pe.get_rva_from_offset(offset)
            except pefile.PEFormatError:
                continue
            matches.append(dict(offset=hex(offset), address=hex(va)))
        strings[term] = matches
    targets = {int(item['address'], 16): 'INI:'+term
               for term, matches in strings.items() for item in matches}
    targets.update({address: 'function:'+name for name, address in candidates.items()})
    references = []
    decoder.skipdata = True
    for section in pe.sections:
        if not section.Characteristics & 0x20000000:
            continue
        previous = deque(maxlen=12)
        pending = []
        address = pe.OPTIONAL_HEADER.ImageBase+section.VirtualAddress
        for va, size, mnemonic, operands in decoder.disasm_lite(section.get_data(), address):
            instruction = dict(address=hex(va), mnemonic=mnemonic, operands=operands)
            for item, remaining in list(pending):
                item['context'].append(instruction)
                pending.remove((item, remaining))
                if remaining > 1:
                    pending.append((item, remaining-1))
            values = {int(number, 16) for number in re.findall(r'0x[0-9a-f]+', operands)}
            for value in values & targets.keys():
                item = dict(target=targets[value], address=hex(va),
                            status='static-reference-not-behavior-proof',
                            context=list(previous)+[instruction])
                references.append(item)
                pending.append((item, 24))
            previous.append(instruction)
    return dict(path=str(path), sha256=hashlib.sha256(raw).hexdigest(),
                image_base=hex(pe.OPTIONAL_HEADER.ImageBase),
                entry_point=hex(pe.OPTIONAL_HEADER.ImageBase+pe.OPTIONAL_HEADER.AddressOfEntryPoint),
                sections=[dict(name=s.Name.rstrip(b'\0').decode('ascii', 'replace'),
                               rva=hex(s.VirtualAddress), size=s.Misc_VirtualSize)
                          for s in pe.sections], candidates=blocks, ini_strings=strings,
                references=references)


def main():
    store = AssetStore()
    output = ROOT/'zizouqi'/'evidence'/'engine'
    output.mkdir(parents=True, exist_ok=True)
    units = export_units(store)
    for name, data in [('units.json', units),
                       ('rules-art.json', dict(rules=store.rules, art=store.art)),
                       ('sources.json', {name:dict(source=store.source(name),
                            sha256=hashlib.sha256(store.required(name)).hexdigest())
                            for name in ('rulesmd.ini', 'artmd.ini', 'ra2md.csf')}),
                       ('gamemd.json', binary_evidence(ROOT/'gamemd.exe'))]:
        (output/name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    rea = ROOT/'rea-clean/scripts/rea.mjs'
    if rea.is_file():
        for label, arguments in (
                ('inspect', ['inspect-artifact', str(ROOT/'gamemd.exe')]),
                ('doctor', ['doctor', '--target', str(ROOT/'gamemd.exe'), '--provider', 'ghidra'])):
            process = subprocess.run(['node', str(rea), *arguments, '--format', 'json'],
                                     capture_output=True, text=True, encoding='utf-8', timeout=60)
            try:
                data = json.loads(process.stdout)
            except json.JSONDecodeError:
                data = dict(exit_code=process.returncode, stdout=process.stdout, stderr=process.stderr)
            (output/f'rea-{label}.json').write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(dict(units=len(units), weapons=sum(len(u['weapons']) for u in units.values()),
                          output=str(output)), ensure_ascii=False))


if __name__ == '__main__':
    main()
