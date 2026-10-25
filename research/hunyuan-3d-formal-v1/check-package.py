from pathlib import Path
import sys,os,json,hashlib,tempfile,zipfile,subprocess
import numpy as np
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/154-star-surface';archive=R/'docs/public/labs/154-star-surface/star-surface-workflow-v1.zip'
def read(p):return json.loads(p.read_text('utf8'))
def sha(b):return hashlib.sha256(b).hexdigest()
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
spec=read(D/'package-manifest.json');assert sha(archive.read_bytes())==spec['archive_sha256']
outside=Path(tempfile.mkdtemp(prefix='llm-zero-star154-public-'));work=outside/'154-star-surface';save(D/'package-owner.json',{'directory':str(outside),'owned_by_this_batch':True,'kept_for_inspection':True})
with zipfile.ZipFile(archive) as z:
    for info in z.infolist():
        target=(outside/info.filename).resolve();assert target.is_relative_to(outside.resolve()) and '\\' not in info.filename
        assert not ((info.external_attr>>16)&0o170000)==0o120000
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(z.read(info))
for row in spec['members']:assert sha((work/row['path']).read_bytes())==row['sha256'],row['path']
env=os.environ.copy();env.pop('PYTHONPATH',None);commands=[];counts={'encoder_calls':0,'query_calls':0}
def run(label,args):
    p=subprocess.run([sys.executable,'-B','-X','utf8',*map(str,args)],cwd=work,env=env,capture_output=True,text=True,encoding='utf8')
    (D/(label+'.log')).write_text(p.stdout+p.stderr,'utf8');assert p.returncode==0,(label,p.stderr[-2000:])
    result=json.loads(p.stdout.splitlines()[-1]);commands.append({'label':label,'args':list(map(str,args)),'exit_code':p.returncode,'result':result});return result
manifest=read(work/'data-diagnostic-v1/manifest.json');oid=next(x['object_id'] for x in manifest['objects'] if x['split']=='test')
modules=run('outside-imports',['-c','import json,star3d_run.predict as p,star3d.model as m; print(json.dumps({"predict":p.__file__,"model":m.__file__}))'])
assert all(Path(p).is_relative_to(work) for p in modules.values())
for kind,run_name in [('field','run-v2-shared-v1'),('views','run-v2-view-v1')]:
    args=['run_cli.py','predict','--input','data-diagnostic-v1/public/'+oid+'/L0','--weights','results/'+run_name+'/best-model.pt','--output','outside-'+kind,'--resolution','16','--chunk-size','1024']
    for suffix,extra in [('prefix',['--max-chunks','1']),('suffix',[]),('noop',[])]:
        result=run('outside-'+kind+'-'+suffix,args+extra)
        for key in counts:counts[key]+=result[key]
        if suffix=='noop':assert result['encoder_calls']==result['query_calls']==0
    observed=read(work/('outside-'+kind)/'progress.json');expected=read(L/'results/run-files-v1'/(kind+'-continuous')/'progress.json')
    assert observed['identity']==expected['identity'] and observed['status']=='complete'
    for a,b in zip(observed['chunks'],expected['chunks']):
        with np.load(work/('outside-'+kind)/a['path']) as x,np.load(L/'results/run-files-v1'/(kind+'-continuous')/b['path']) as y:
            assert x.files==y.files
            for key in x.files:assert np.array_equal(x[key],y[key]),(kind,key)
q=run('outside-one-object',['run_cli.py','evaluate','--data','data-diagnostic-v1','--weights','results/run-v2-view-v1/best-model.pt','--split','test','--resolution','16','--max-objects','1','--output','outside-one-object'])
assert not q['complete'] and q['total']==4 and q['successes']==0 and q['runtime_errors']==0
for key in counts:counts[key]+=q['counts_this_process'][key]
assert counts=={'encoder_calls':6,'query_calls':64}
for row in spec['members']:assert sha((work/row['path']).read_bytes())==row['sha256'],'package file changed: '+row['path']
save(D/'package-check.json',{'passed':True,'archive_members':spec['member_count'],'verified_file_members':len(spec['members']),'outside':str(work),
    'commands':commands,'same_input_field_and_C_arrays_bitwise':True,'counts':counts,'training_forward_calls':0,'autograd_calls':0,'optimizer_updates':0,
    'package_sources_imported':modules,'all_original_package_files_unchanged':True,'network_boundary':'CLI Python socket guard only, not OS sandbox','cleanup':'directory retained, no persistent process'})
print(json.dumps({'passed':True,'commands':len(commands),'members':spec['member_count'],'counts':counts,'training_updates':0}))
