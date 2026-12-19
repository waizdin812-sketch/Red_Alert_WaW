"""Exercise the combined recorder/guard candidate with diagnostic callees stubbed."""
import argparse
import hashlib
import json
from pathlib import Path
from audit_re_factory_diagnostic_candidate import execute


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():parser.error('Output exists')
    meta=json.loads(args.candidate.with_suffix('.exe.json').read_text())
    assert hashlib.sha256(args.candidate.read_bytes()).hexdigest()==meta['candidate_sha256']
    assert hashlib.sha256(Path('gamemd.exe').read_bytes()).hexdigest()==meta['input_sha256']
    assert meta['null_diagnostic_guard'] and meta['mismatch_metadata'] and meta['sync_dump']
    baseline=execute(Path('gamemd.exe'),True)
    linked=execute(args.candidate,True)
    null=execute(args.candidate,False)
    original_fault=execute(Path('gamemd.exe'),False,expect_fault=True)
    assert linked['logs']==baseline['logs']
    assert len(linked['calls'])==len(baseline['calls'])==2
    assert len(null['calls'])==0 and len(null['logs'])==1
    assert null['logs'][0]==(int(meta['null_diagnostic_guard']['message'],16),0)
    assert null['esp_at_continuation']==linked['esp_at_continuation']==baseline['esp_at_continuation']
    result=dict(candidate_sha256=meta['candidate_sha256'],linked=linked,null=null,original_fault=original_fault,
                limitations=['Actual emitted PE diagnostic code with explicit logger and product-method substitutes.',
                             'Only through 004CA47E; full report completion and real multiplayer not executed.',
                             'Guard avoids null metadata dereference; does not fix original CRC mismatch.'])
    with args.output.open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2)
    print(args.output)


if __name__=='__main__':main()
