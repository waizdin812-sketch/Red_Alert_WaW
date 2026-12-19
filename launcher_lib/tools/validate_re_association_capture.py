"""Summarize association branch coverage without claiming an unobserved store."""
import argparse
import hashlib
import json
from pathlib import Path
from tools.analyze_re_flight import load_case
from tools.re_association_evidence import KINDS, summarize


def validate(report_path):
    report=json.loads(Path(report_path).read_text(encoding='utf-8'))
    clients=[]
    for item in report['clients']:
        directory=Path(item['capture_directory']);case=load_case(directory)
        evidence=summarize(sorted((r for f in case[1].values()
            for k in KINDS+('field-write-before','field-write-after') for r in f[k]),key=lambda r:r['seq']))
        pairs=evidence['pairs']
        clients.append(dict(client=case[0]['client_id'],capture_directory=str(directory),
            manifest_sha256=hashlib.sha256((directory/'manifest.json').read_bytes()).hexdigest(),
            loader_issues=case[3],dropped=case[0].get('dropped'),probe_errors=case[0].get('probe_errors'),
            branch_pairs=len(pairs),store_pairs=sum(p['observed_store'] for p in pairs),
            evidence=evidence))
    clean=all(not c['loader_issues'] and not c['evidence']['issues'] and c['dropped']==0 and c['probe_errors']==0 for c in clients)
    return dict(schema='re-association-capture-validation-v1',run_report=str(report_path),
        experiment_validated=report.get('fixture_validation',{}).get('experiment_validated',False),
        capture_integrity_validated=clean,branch_observed_all=bool(clients) and all(c['branch_pairs'] for c in clients),
        store_observed_all=bool(clients) and all(c['store_pairs'] for c in clients),clients=clients,
        common_crc_frames=report.get('common_crc_frames'),crc_range=report.get('common_crc_frame_range'),
        equal_common_crc_frames=report.get('equal_common_crc_frames'),root_cause_confirmed=False,
        limitations=['Observed branch inputs/outputs only; zero stores is not validation of a native clear path.',
            'Same-machine fixture and watched targets only; no legal docking or real RE root cause proof.'])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('report',type=Path);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if args.output.exists():raise FileExistsError(args.output)
    result=validate(args.report)
    with args.output.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps({k:v for k,v in result.items() if k!='clients'}))
    print(json.dumps([dict(client=c['client'],pairs=c['branch_pairs'],stores=c['store_pairs'],issues=c['loader_issues']) for c in result['clients']]))


if __name__=='__main__':main()
