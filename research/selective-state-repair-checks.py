"""Targeted metadata regressions; preserve the old numerical run unchanged."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import shutil

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT/'labs/51-selective-state'
sys.path.insert(0, str(LAB))
import verify_saved as verifier

OUT = ROOT/'research/reading/selective-state-repair-results.json'
assert not OUT.exists()
old, new = LAB/'runs/cpu-fixed-v1', LAB/'runs/cpu-fixed-v2'
r1, r2 = [json.loads((p/'report.json').read_text(encoding='utf-8')) for p in (old,new)]
a, b = copy.deepcopy(r1), copy.deepcopy(r2)
sources1, sources2 = a.pop('source_sha256'), b.pop('source_sha256')
assert a == b, 'only source identities should change in this verifier repair'
assert [k for k in sources1 if sources1[k] != sources2[k]] == ['verify_saved.py']
base = verifier.verify(new)
legacy = subprocess.run([sys.executable,'-B','-X','utf8',str(ROOT/'research/reading/selective-state-repair-before/verify_saved.py'),str(old)],capture_output=True,text=True,encoding='utf-8',check=True)
assert json.loads(legacy.stdout) == base

cases = []
for key, value in [('schema',999),('schema',True),('core_version','wrong'),('dtype','float32'),
                   ('source_sha256',{}),('shape',{}),('fixture_sha256','0'*64),
                   ('input_sha256','0'*64),('parameter_sha256','0'*64)]:
    cases.append((key+':'+str(value),lambda c,k=key,v=value:c['identity'].__setitem__(k,v)))
cases += [('extra_identity_field',lambda c:c['identity'].__setitem__('unknown',1)),
          ('extra_top_field',lambda c:c.__setitem__('unknown',1)),
          ('wrong_metadata',lambda c:c['metadata']['counts'].__setitem__(0,99)),
          ('graph_claim',lambda c:c.__setitem__('autograd_graph_preserved',True))]
rejections=[]
for label, mutate in cases:
    with tempfile.TemporaryDirectory(prefix='lab51-repair-') as tmp:
        dest=Path(tmp)/'run'
        shutil.copytree(new,dest)
        c=json.loads((dest/'checkpoint.json').read_text(encoding='utf-8'))
        mutate(c)
        c['payload_sha256']=verifier.digest({k:v for k,v in c.items() if k!='payload_sha256'})
        (dest/'checkpoint.json').write_text(json.dumps(c)+'\n',encoding='utf-8')
        hashes=json.loads((dest/'sha256.json').read_text(encoding='utf-8'))
        hashes['checkpoint.json']=verifier.sha(dest/'checkpoint.json')
        (dest/'sha256.json').write_text(json.dumps(hashes)+'\n',encoding='utf-8')
        try:
            verifier.verify(dest)
        except ValueError as err:
            rejections.append({'case':label,'rejected':True,'reason':str(err)})
        else:
            raise AssertionError(label)
result={'date':'2026-09-20','normal_v2':base,'legacy_v1_verified_by_archived_source':True,
        'v1_v2_numerical_report_equal_excluding_source_inventory':True,
        'changed_report_source':['verify_saved.py'],'targeted_rejections':rejections,
        'sha256':{'v1_report':verifier.sha(old/'report.json'),'v2_report':verifier.sha(new/'report.json'),
                  'verifier':verifier.sha(LAB/'verify_saved.py')},
        'scope':'Metadata validation only; no algorithm or fixture changes. Full 154 checks were run to save the new source-bound run.'}
OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'normal':base,'rejected':len(rejections),'reports_numerically_identical':True},indent=2))
