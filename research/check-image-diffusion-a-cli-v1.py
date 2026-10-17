"""Probe preflight failures without recomputing any accepted Lab108 case."""
from pathlib import Path
import copy,hashlib,json,subprocess,sys

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/108-image-diffusion'
OUT=LAB/'results/cli-guards-v1'
assert not OUT.exists();OUT.mkdir(parents=True)

def manifest(folder):
 return {p.relative_to(folder).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.rglob('*') if p.is_file()}
before=manifest(LAB/'results/first-run-v1')
inputs=json.loads((LAB/'a-inputs-v1.json').read_text(encoding='utf-8'))
reference=json.loads((LAB/'a-reference-v1.json').read_text(encoding='utf-8'))
unknown=copy.deepcopy(inputs);unknown['cases'][0]['unexpected']=1
booltime=copy.deepcopy(inputs);booltime['cases'][2]['t']=True
badref=copy.deepcopy(reference);badref['cases'][0]['unexpected']=1
cases=[
 ('existing_output',None,None,'output_exists'),
 ('missing_input',None,None,'input_error'),
 ('invalid_json',b'{',None,'input_error'),
 ('duplicate_key',b'{"schema":1,"schema":2}',None,'json_duplicate_key'),
 ('nan_constant',b'{"value":NaN}',None,'json_nonfinite'),
 ('overflow_constant',b'{"value":1e999}',None,'json_nonfinite'),
 ('oversize',b'0'*(1024*1024+1),None,'input_size'),
 ('unknown_case_field',json.dumps(unknown).encode(),None,'schema'),
 ('unknown_reference_field',None,json.dumps(badref).encode(),'reference_schema'),
 ('boolean_time',json.dumps(booltime).encode(),None,'time_range'),
]
rows=[]
for name,payload,ref_payload,code in cases:
 ip=LAB/'a-inputs-v1.json';rp=LAB/'a-reference-v1.json';target=OUT/('must-not-exist-'+name)
 if payload is not None:ip=OUT/(name+'-input.json');ip.write_bytes(payload)
 if ref_payload is not None:rp=OUT/(name+'-reference.json');rp.write_bytes(ref_payload)
 if name=='missing_input':ip=OUT/'intentionally-missing.json'
 if name=='existing_output':target=LAB/'results/first-run-v1'
 command=[sys.executable,'-X','utf8',str(LAB/'run.py'),'--input',str(ip),'--reference',str(rp),'--out',str(target)]
 p=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding='utf-8',timeout=15)
 detail=json.loads(p.stderr)
 passed=p.returncode==2 and detail['code']==code and (name=='existing_output' or not target.exists())
 rows.append({'id':name,'exit_code':p.returncode,'stdout':p.stdout,'stderr':detail,'expected_code':code,
              'unwanted_output_absent':None if name=='existing_output' else not target.exists(),'passed':passed})
 assert passed,rows[-1]
after=manifest(LAB/'results/first-run-v1');assert after==before
report={'scope':'Ten preflight CLI failures; no accepted calculation repeated','checks':rows,'passed':True,
        'preserved_first_run_files':before,'sources':{n:hashlib.sha256((LAB/n).read_bytes()).hexdigest() for n in ['run.py','schema.py','core.py','verify.py']}}
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':len(rows),'total':len(rows),'first_run_files_unchanged':len(before)}))
