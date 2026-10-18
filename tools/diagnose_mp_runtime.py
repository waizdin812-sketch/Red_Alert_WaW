"""Compare two multiplayer runtime JSONL files and classify the failure stage."""
import argparse
import json
from pathlib import Path


def rows(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines()
            if line.strip() and json.loads(line).get('np2', {}).get('available')]


def latest(path):
    values = rows(path)
    if not values:
        raise ValueError(f'no usable NP2 snapshots in {path}')
    return values[-1], values


def classify(a, ah, b, bh):
    na, nb = a['np2'], b['np2']
    findings = []
    if na.get('raw_game_id') != nb.get('raw_game_id'):
        findings.append('different GameID: room/start configuration mismatch')
    if na.get('key') != nb.get('key'):
        findings.append('different NP2 key: initialization or GameID mismatch')
    pa = {p['ip']: p['port'] for p in na.get('peers', []) if p.get('active')}
    pb = {p['ip']: p['port'] for p in nb.get('peers', []) if p.get('active')}
    if not pa or not pb:
        findings.append('empty peer table: NP2 did not register a remote endpoint')
    elif set(pa) != set(pb):
        findings.append('different peer tables: spawn endpoint or address mismatch')
    fa = na.get('frame'); fb = nb.get('frame')
    progressed_a = len(ah) > 1 and ah[-1].get('np2', {}).get('frame') != ah[0].get('np2', {}).get('frame')
    progressed_b = len(bh) > 1 and bh[-1].get('np2', {}).get('frame') != bh[0].get('np2', {}).get('frame')
    if fa == fb and not (progressed_a and progressed_b):
        findings.append('frame did not demonstrably progress on both ends; inspect UDP delivery/sync')
    ha = {x.get('path'): x.get('sha256') for x in a.get('files', [])}
    hb = {x.get('path'): x.get('sha256') for x in b.get('files', [])}
    for name in ('gamemd.exe', 'CnCNet-Spawner-NP2.dll', 'spawn.ini', 'spawnmap.ini'):
        xa = next((v for k, v in ha.items() if k and k.lower().endswith(name.lower())), None)
        xb = next((v for k, v in hb.items() if k and k.lower().endswith(name.lower())), None)
        if xa and xb and xa != xb:
            findings.append(f'file hash differs: {name}')
    if not findings:
        findings.append('same IDs/keys/peer shape/files; investigate UDP packet delivery or game sync/AI')
    return findings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('left')
    ap.add_argument('right')
    args = ap.parse_args()
    left, lh = latest(args.left)
    right, rh = latest(args.right)
    print(json.dumps({'left': args.left, 'right': args.right,
                      'left_frame': left['np2'].get('frame'),
                      'right_frame': right['np2'].get('frame'),
                      'classification': classify(left, lh, right, rh)},
                     ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
