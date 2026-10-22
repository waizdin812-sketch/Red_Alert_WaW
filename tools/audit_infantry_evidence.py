import json,glob
rows=[]
for p in glob.glob('doc/*bytecheck.json'):
 d=json.load(open(p,encoding='utf-8')); rows.append({'file':p,'checked':d['instruction_records_checked'],'mismatches':d['mismatches'],'sha256':d['binary_sha256']})
print(json.dumps(rows,indent=2))
assert rows and all(x['mismatches']==0 for x in rows)
json.dump({'checks':rows,'all_zero_mismatch':True},open('doc/gamemd_infantry_evidence_audit.json','w',encoding='utf-8'),indent=2)
