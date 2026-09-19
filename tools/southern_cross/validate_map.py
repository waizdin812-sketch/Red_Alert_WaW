"""Static validation for the Southern Cross map pair."""
from pathlib import Path
import configparser
import sys

ROOT = Path(__file__).resolve().parents[2]

def read(path):
    c = configparser.ConfigParser(interpolation=None, strict=False)
    c.optionxform = str
    data = path.read_bytes().decode('latin1')
    c.read_string(data)
    return c

def main():
    errors = []
    for name in ('southern_cross_coop.map', 'southern_cross_single.map'):
        path = ROOT / 'maps' / name
        c = read(path)
        for section in ('Header', 'Basic', 'Houses', 'IsoMapPack5', 'Triggers', 'Events', 'Actions', 'Tags'):
            if section not in c:
                errors.append(f'{name}: missing [{section}]')
        basic = c['Basic']
        if basic.get('MaxPlayer') != '2' or basic.get('MinPlayer') != '2':
            errors.append(f'{name}: player count is not 2')
        triggers = c['Triggers']
        events = c['Events']
        actions = c['Actions']
        for key in ('SC0001', 'SC0002', 'SC0003', 'SC0004', 'SC0005'):
            if key not in triggers or key not in events or key not in actions:
                errors.append(f'{name}: incomplete phase {key}')
        if name.endswith('single.map') and 'PlayerControl=yes' not in '\n'.join(
                f'{k}={v}' for k, v in c['Americans'].items()):
            errors.append(f'{name}: Americans is not player controlled')
        print(f'{name}: sections={len(c.sections())}, phases=5, size={path.stat().st_size}')
    if errors:
        for error in errors:
            print('ERROR:', error)
        raise SystemExit(1)
    print('OK')

if __name__ == '__main__':
    main()
