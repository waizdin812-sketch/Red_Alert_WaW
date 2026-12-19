"""Pre-render the launcher map catalog into .temp/maps/previews.sqlite3."""

import argparse
import json
import logging
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from launcher_lib.utils.basereader import MixReader
from launcher_lib.utils.map_cache import DEFAULT_RENDERER_URL, warm_previews
from launcher_lib.utils.local_maps import discover_local_yrm_maps


def warm_chunk(root, sections):
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s',
                        handlers=[logging.FileHandler(
                            Path(root) / '.temp/maps/warmup.log', encoding='utf-8')])
    return warm_previews(root, sections, DEFAULT_RENDERER_URL, include_local=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--workers', type=int, default=1, choices=range(1, 5))
    args = parser.parse_args()
    root = args.root.resolve()
    folder = root / '.temp' / 'maps'
    folder.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s',
                        handlers=[logging.FileHandler(folder / 'warmup.log', encoding='utf-8'),
                                  logging.StreamHandler()])
    catalog = MixReader((root / 'langmd.mix').read_bytes()).findini('missionsmd.pkt')
    sections = list(dict.fromkeys(list(catalog.get('multimaps', {}).values()) +
                                  [e['section'] for e in discover_local_yrm_maps(root)]))
    if args.workers == 1:
        stats = warm_chunk(str(root), sections)
    else:
        # Offline bulk generation only; the launcher's warmer stays single-threaded.
        with ProcessPoolExecutor(max_workers=args.workers) as executor:
            futures = [executor.submit(warm_chunk, str(root), sections[i::args.workers])
                       for i in range(args.workers)]
            results = [future.result() for future in futures]
        stats = {'total': sum(r['total'] for r in results),
                 'ready': sum(r['ready'] for r in results),
                 'failed': sorted({name for r in results for name in r['failed']})}
    (folder / 'warmup-summary.json').write_text(json.dumps(stats, ensure_ascii=False, indent=2),
                                              encoding='utf-8')
    return bool(stats['failed'])


if __name__ == '__main__':
    raise SystemExit(main())
