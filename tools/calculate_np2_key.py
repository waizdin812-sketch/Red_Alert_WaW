"""Calculate the NP2 multiplayer key from a scenario and MIX rules entry."""

import argparse
from configparser import ConfigParser
import hashlib
from pathlib import Path
import struct
import sys
import zlib

DEFAULT_ROOT = (Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False)
                else Path(__file__).resolve().parents[1])


def mix_filename_key(name):
    name = name.upper().replace('/', '\\')
    aligned = len(name) & ~3
    if len(name) & 3:
        name += chr(len(name) - aligned) + name[aligned] * (3 - (len(name) & 3))
    return zlib.crc32(name.encode('latin1')) & 0xffffffff


def read_mix_entry(path, name):
    data = path.read_bytes()
    if len(data) < 10:
        raise ValueError(f'{path} has a truncated MIX header')
    if struct.unpack_from('<H', data)[0] == 0:
        flags, count = struct.unpack_from('<HH', data, 2)
        if flags & 2:
            raise ValueError(f'{path} has an encrypted MIX index; this tool cannot read it')
        index_start = 10
    else:
        count = struct.unpack_from('<H', data)[0]
        index_start = 6
    body_start = index_start + count * 12
    if body_start > len(data):
        raise ValueError(f'{path} has a truncated MIX index')
    wanted = mix_filename_key(name)
    for index in range(count):
        entry_id, offset, size = struct.unpack_from('<III', data, index_start + index * 12)
        if entry_id == wanted:
            start = body_start + offset
            if start + size > len(data):
                raise ValueError(f'{path} has an out-of-bounds {name} entry')
            return data[start:start + size]
    raise ValueError(f'{name} is absent from {path}')


def calculate_key(scenario_bytes, rules_bytes, game_id):
    scenario_crc = zlib.crc32(scenario_bytes)
    rules_crc = zlib.crc32(rules_bytes, scenario_crc)
    key = (rules_crc + (game_id >> 16)) & 0xffffffff
    return scenario_crc, rules_crc, key


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=DEFAULT_ROOT,
                        help='game directory containing spawn.ini and scenario')
    parser.add_argument('--mix', default='expandmd99.mix',
                        help='MIX file containing RULESMD.INI (relative to root)')
    parser.add_argument('--scenario', help='scenario file; defaults to Settings.Scenario')
    parser.add_argument('--game-id', type=int, help='defaults to Settings.GameID')
    parser.add_argument('--expect', type=lambda value: int(value, 0),
                        help='runtime key from the log, e.g. 0x5118e01a')
    args = parser.parse_args()

    settings = ConfigParser(interpolation=None)
    if args.scenario is None or args.game_id is None:
        with (args.root / 'spawn.ini').open('r', encoding='utf-8-sig') as stream:
            settings.read_file(stream)
    scenario_name = args.scenario or settings.get('Settings', 'Scenario')
    if args.game_id is not None:
        game_id = args.game_id
    elif settings.has_option('Settings', 'GameID'):
        game_id = settings.getint('Settings', 'GameID')
    else:
        game_id = None
    scenario_path = args.root / scenario_name
    mix_path = args.root / args.mix
    scenario_bytes = scenario_path.read_bytes()
    rules_bytes = read_mix_entry(mix_path, 'RULESMD.INI')
    scenario_crc, rules_crc, key = calculate_key(
        scenario_bytes, rules_bytes, game_id if game_id is not None else 0)

    print(f'Scenario: {scenario_path} ({len(scenario_bytes)} bytes)')
    print(f'  SHA256: {hashlib.sha256(scenario_bytes).hexdigest()}')
    print(f'RULESMD.INI: {mix_path}!RULESMD.INI ({len(rules_bytes)} bytes)')
    print(f'  SHA256: {hashlib.sha256(rules_bytes).hexdigest()}')
    if game_id is None:
        print('GameID: unavailable in spawn.ini; pass --game-id for the final key')
    else:
        print(f'GameID: {game_id} (high 16 bits: {game_id >> 16})')
    print(f'Scenario CRC32: {scenario_crc:#010x}')
    print(f'Rules CRC32:    {rules_crc:#010x}')
    if game_id is None:
        print(f'Base CRC32:     {rules_crc:#010x} (final key adds GameID >> 16)')
    else:
        print(f'NP2 key:        {key:#010x}')
    if args.expect is not None:
        if game_id is None:
            parser.error('--expect requires --game-id when spawn.ini has no GameID')
        matches = key == args.expect
        print(f'Runtime key:    {args.expect:#010x} ({"MATCH" if matches else "DIFFERENT"})')
        if not matches:
            raise SystemExit(1)


if __name__ == '__main__':
    double_clicked = getattr(sys, 'frozen', False) and len(sys.argv) == 1
    try:
        main()
    except (OSError, ValueError) as exc:
        print(f'Cannot calculate NP2 key: {exc}', file=sys.stderr)
        if double_clicked:
            input('Press Enter to close...')
        raise SystemExit(1)
    if double_clicked:
        input('Press Enter to close...')
