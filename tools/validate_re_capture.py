"""Validate one recorder trace without implying multiplayer root-cause evidence."""
import argparse
import json
from pathlib import Path
try:
    from .analyze_re_flight import load_case
except ImportError:
    from analyze_re_flight import load_case


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    meta,frames,mismatches,issues=load_case(args.capture)
    result=dict(capture=str(args.capture.resolve()),status=meta.get('status'),
        profile=meta.get('profile'),rows=meta.get('rows'),dropped=meta.get('dropped'),
        probe_errors=meta.get('probe_errors'),issues=issues,launch_gate=meta.get('launch_gate'),
        observed_kinds=sorted({kind for frame in frames.values() for kind,rows in frame.items() if rows}),
        scope='Single trace structural validation; not cross-client causality or complete capture proof.')
    if args.output: args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))
    return 1 if issues or meta.get('dropped') or meta.get('probe_errors') else 0


if __name__=='__main__': raise SystemExit(main())
