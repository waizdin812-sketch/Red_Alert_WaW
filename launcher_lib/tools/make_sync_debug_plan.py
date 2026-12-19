"""Generate verified observation sites from the matching 359 executable."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
if __package__:
    from .audit_sync_binary import audit, build_plan
else:
    from audit_sync_binary import audit, build_plan

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, default=Path('gamemd.exe'))
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    plan = build_plan(audit(args.exe))
    args.output.write_text(json.dumps(plan, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'output': str(args.output.resolve()), 'verified_sites': len(plan['breakpoints'])}))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
