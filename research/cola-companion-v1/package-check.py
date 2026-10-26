"""Run the complete companion, validate outside the project, then attack saved claims."""
from pathlib import Path
import copy, hashlib, json, os, shutil, subprocess, sys, tempfile, uuid, zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent/'package-v2'
D.mkdir(exist_ok=False)
P=R/'labs/52-diffusion-language/cola-companion-v1'
assert not (D/'package-check.json').exists()

def save(path,obj):
    with path.open('x',encoding='utf-8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def record(p):return {'path':p.name,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def run(label,command,cwd,expected=0):
    child=subprocess.run(command,cwd=cwd,capture_output=True,encoding='utf-8',errors='strict')
    with (D/(label+'.log')).open('x',encoding='utf-8',newline='\n') as f:f.write(child.stdout+child.stderr)
    save(D/(label+'.status.json'),{'command':list(map(str,command)),'cwd':str(cwd),'exit_code':child.returncode,'expected_exit_code':expected})
    assert child.returncode==expected,(label,child.returncode,child.stdout,child.stderr)
    return child.stdout
def hashes(folder):return {x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in folder.iterdir() if x.is_file()}
sources=sorted(p for p in P.iterdir() if p.is_file())
assert len(sources)==11
save(P/'PACKAGE_MANIFEST.json',{'schema':'cola-source-package-v1','files':[record(p) for p in sources],
                               'upstream_code_or_weights_included':False})
reference=D/'reference-v1'
run('run-reference-v1',[sys.executable,'-B','-X','utf8',str(P/'run.py'),'--output',str(reference)],R)
verification=json.loads(run('verify-reference-v1',[sys.executable,'-B','-X','utf8',str(P/'verify_saved.py'),str(reference)],R))
archive=D/'cola-companion-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for p in sorted(P.iterdir()):
        if not p.is_file():continue
        item=zipfile.ZipInfo('cola-companion-v1/'+p.name,date_time=(2026,10,26,0,0,0))
        item.compress_type=zipfile.ZIP_DEFLATED;item.external_attr=0o100644<<16
        z.writestr(item,p.read_bytes())
external=Path(tempfile.gettempdir())/('cola-companion-v1-'+uuid.uuid4().hex)
external.mkdir(exist_ok=False)
with zipfile.ZipFile(archive) as z:
    assert set(z.namelist())=={'cola-companion-v1/'+p.name for p in P.iterdir() if p.is_file()}
    for p in P.iterdir():
        if p.is_file():assert z.read('cola-companion-v1/'+p.name)==p.read_bytes()
    z.extractall(external)
E=external/'cola-companion-v1'
for row in json.loads((E/'PACKAGE_MANIFEST.json').read_bytes())['files']:
    assert record(E/row['path'])==row
run('run-external-v1',[sys.executable,'-B','-X','utf8',str(E/'run.py'),'--output',str(external/'output')],external)
run('verify-external-v1',[sys.executable,'-B','-X','utf8',str(E/'verify_saved.py'),str(external/'output')],external)
assert hashes(reference)==hashes(external/'output')
variants={
    'zero':['--budget','0'], 'eos':['--eos-index','1'],
    'one':['--prefix','4','--budget','1'], 'patch':['--prefix','4','--patch','2'],
    'posterior':['--q-first','3/4']}
for name,options in variants.items():
    output=external/name
    run('run-'+name+'-v1',[sys.executable,'-B','-X','utf8',str(E/'run.py'),'--output',str(output),*options],external)
    run('verify-'+name+'-v1',[sys.executable,'-B','-X','utf8',str(E/'verify_saved.py'),str(output)],external)
assert json.loads((external/'zero/report.json').read_bytes())['trajectory']['events']==[]
assert json.loads((external/'eos/report.json').read_bytes())['trajectory']['returned']==['token-0','EOS']
assert len(json.loads((external/'one/report.json').read_bytes())['trajectory']['returned'])==1
assert json.loads((external/'posterior/report.json').read_bytes())['probability']['posterior_kl']==0

# CRLF and non-ASCII input bytes are retained exactly; the originals stay untouched.
gold='{"task":"题册","id":"0","answer":"A"}\r\n'
prediction=gold
inputs=[]
for name,value in [('gold',gold),('answers',prediction)]:
    p=external/(name+'.jsonl');p.write_bytes(value.encode('utf-8'));inputs.append(p)
before=[p.read_bytes() for p in inputs]
run('run-inputs-v1',[sys.executable,'-B','-X','utf8',str(E/'run.py'),'--output',str(external/'inputs'),
                     '--truth',str(inputs[0]),'--predictions',str(inputs[1])],external)
run('verify-inputs-v1',[sys.executable,'-B','-X','utf8',str(E/'verify_saved.py'),str(external/'inputs')],external)
assert before==[p.read_bytes() for p in inputs]
assert before==[(external/'inputs'/n).read_bytes() for n in ['truth.jsonl','predictions.jsonl']]

unchanged=hashes(reference)
run('refuse-overwrite-v1',[sys.executable,'-B','-X','utf8',str(P/'run.py'),'--output',str(reference)],R,2)
assert unchanged==hashes(reference)
for i,options in enumerate([['--prefix','3','--patch','2'],['--budget','-1'],['--steps','0'],['--q-first','NaN']]):
    output=external/f'invalid-{i}'
    run(f'refuse-parameters-{i}-v1',[sys.executable,'-B','-X','utf8',str(E/'run.py'),'--output',str(output),*options],external,2)
    assert not output.exists()

# Recompute the manifest after each edit: rejection must come from semantic checks.
mutations=[
 ('elbo',lambda r:r['probability'].__setitem__('elbo',0)),
 ('marginal',lambda r:r['probability'].__setitem__('marginal_A','3/4')),
 ('return',lambda r:r['trajectory']['returned'].append('extra')),
 ('branch',lambda r:r['trajectory']['events'][1].__setitem__('branch','unconditioned')),
 ('cache',lambda r:r['trajectory']['blocks'][0].__setitem__('cache_after',999)),
 ('mask',lambda r:r['visibility']['allowed'][0].__setitem__(3,1)),
 ('correct',lambda r:r['scoring'].__setitem__('correct',8)),
 ('issues',lambda r:r['scoring'].__setitem__('issues',[])),
 ('denominator',lambda r:r['scoring']['tasks'][0].__setitem__('expected',3)),
 ('complete',lambda r:r['scoring'].__setitem__('complete',True))]
for name,mutate in mutations:
    out=external/('tamper-'+name);shutil.copytree(reference,out)
    report=json.loads((out/'report.json').read_bytes());mutate(report)
    (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    manifest=json.loads((out/'manifest.json').read_bytes())
    manifest['outputs']=[record(out/x['path']) for x in manifest['outputs']]
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    run('tamper-'+name+'-v1',[sys.executable,'-B','-X','utf8',str(E/'verify_saved.py'),str(out)],external,1)
# Numerical comparison tolerates tiny representation drift, but not a wrong analytic conclusion.
analytic_tampering=[]
for name,delta,expected in [('roundoff',1e-12,0),('wrong-value',.1,1)]:
    out=external/('analytic-'+name);shutil.copytree(reference,out)
    payload=json.loads((out/'analytic.json').read_bytes())
    payload['results']['perfect_marginal_bad_elbo']['elbo']+=delta
    (out/'analytic.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    manifest=json.loads((out/'manifest.json').read_bytes())
    manifest['outputs']=[record(out/x['path']) for x in manifest['outputs']]
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    run('analytic-'+name+'-v2',[sys.executable,'-B','-X','utf8',str(E/'verify_saved.py'),str(out)],external,expected)
    analytic_tampering.append({'condition':name,'delta':delta,'expected_exit_code':expected})
save(D/'package-check.json',{'passed':True,'reference':str(reference.relative_to(R)),
    'external_directory':str(external),'source_members':12,'manifest_members_checked':11,'output_files_byte_identical':6,
    'variant_runs_verified':5,'custom_CRLF_input_run_verified':True,'input_bytes_preserved':True,
    'overwrite_refused_and_bytes_preserved':True,'invalid_CLI_cases_refused':4,
    'semantic_tampering_rehashed_and_rejected':[name for name,_ in mutations],
    'analytic_numeric_tolerance_cases':analytic_tampering,
    'zip':record(archive),'reference_verification':verification,'neural_calls':0})
print(json.dumps({'passed':True,'members':12,'byte_identical_outputs':6,'variants':5,'tamper_rejections':10}))
