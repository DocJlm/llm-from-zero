from pathlib import Path
import hashlib,importlib.util,itertools,json,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
L=R/'labs/124-research-reporting/seed-2x-companion-v1'
spec=importlib.util.spec_from_file_location('companion',L/'run.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
for bits in itertools.product((0,1),repeat=9):
    rows=[['success' if b else 'failure' for b in bits[i:i+3]] for i in (0,3,6)]
    result=module.repeated(rows);n=sum(bits)
    assert result['successful_slots']==n
    any_count=result['any_attempt_success']['value']*3;all_count=result['all_attempts_success']['value']*3
    assert max(0,n-6)<=all_count<=n//3 and (n+2)//3<=any_count<=min(3,n)
bad=0
for args in [([],70),([[0,0]],70),([[True,2]],70),([[3,2]],70),([[1.5,2]],70),([[1,2]],True),([[1,2]],101),([[1,2]],float('nan'))]:
    try:module.rubric_metrics(*args)
    except ValueError:bad+=1
    else:raise AssertionError(args)
for rows in [[],[[]],[['success'],['success','missing']],[['unknown']]]:
    try:module.repeated(rows)
    except ValueError:bad+=1
    else:raise AssertionError(rows)
source=json.loads((L/'reference-report.json').read_bytes());r=source['results']
assert r['repeated']['incomplete']['registered_slots']==9 and r['repeated']['incomplete']['successful_slots']==1
assert r['rubrics'][0]['pooled']['value']==.65 and r['rubrics'][0]['task_mean']['value']==.6125
assert r['programs']['full']['threshold_rate']['value']==.125 and r['programs']['almost']['threshold_rate']['value']==.25
assert r['alignment']['agreement']['value']==0 and r['selection']['heldout']['value']==.6
assert [x['score']['value'] for x in r['gate']]==[.84,0]
assert [module.rubric_metrics([[2,2],[0,8],[5,10],[19,20]],t)['qualified_tasks'] for t in (0,30,50,70,90,95,100)]==[4,3,3,2,2,2,1]
archive=R/'docs/public/labs/seed-delivery/seed-delivery-companion-v1.zip';external=Path(tempfile.mkdtemp(prefix='seed-delivery-'))
with zipfile.ZipFile(archive) as z:
    names=z.namelist();assert len(names)==7 and all('/' not in x and '\\' not in x and x not in ('.','..') for x in names)
    z.extractall(external)
checks=json.loads((external/'SHA256SUMS.json').read_bytes())
for row in checks:
    raw=(external/row['path']).read_bytes();assert len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256']
foreign=external/'actual/report.json'
p=subprocess.run([sys.executable,'-B','-X','utf8',str(external/'run.py'),'--out',str(foreign)],cwd=external,capture_output=True)
(D/'companion-external.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0
other=json.loads(foreign.read_bytes());assert other['results']==source['results'] and other['sources']==source['sources']
old=foreign.read_bytes();p=subprocess.run([sys.executable,'-B','-X','utf8',str(external/'run.py'),'--out',str(foreign)],cwd=external,capture_output=True)
(D/'companion-overwrite-refusal.log').write_bytes(p.stdout+p.stderr);assert p.returncode!=0 and foreign.read_bytes()==old
result={'passed':True,'enumerated_matrices':512,'invalid_contracts_rejected':bad,'thresholds_checked':7,'zip_members':7,'package_hashes':len(checks),'external_directory':str(external),'external_results_and_source_identity_equal':True,'overwrite_refused':True,'model_calls':0,'training_runs':0}
(D/'companion-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps(result,ensure_ascii=False))
