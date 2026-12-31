"""Reproduce the skirmish observer fix on the shipped NP2 Spawner build."""
import hashlib
from pathlib import Path


BEFORE = '9ec45897a66eaba1b2aceb3747aea40048ac0539d2bfca8b05c32c889e7348d7'
AFTER = 'ba48207853c1a770466bc6f40d1384634ee843a4722c6983ff0a26b5ab5b0de2'


def fix(data):
    digest = hashlib.sha256(data).hexdigest()
    if digest == AFTER:
        return data
    if digest != BEFORE:
        raise ValueError('Unrecognized CnCNet-Spawner-NP2.dll')
    # GameControlsClass__SomeDialog has already checked DisableGameSpeed
    # and the skirmish session type. After resigning, MultiplayerObserver
    # becomes true but ObserverMode remains false. Both can adjust speed.
    offset = 0x25cf
    if data[offset:offset+8] != bytes.fromhex('74 06 b8 1a 21 4e 00 c3'):
        raise ValueError('Unexpected game controls branch')
    result = data[:offset] + bytes.fromhex('90 90') + data[offset+2:]
    if hashlib.sha256(result).hexdigest() != AFTER:
        raise ValueError('Unexpected output')
    return result


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    patched = fix(args.source.read_bytes())
    with args.output.open('xb') as output:
        output.write(patched)
