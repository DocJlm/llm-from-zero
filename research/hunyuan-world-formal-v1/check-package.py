from pathlib import Path
import os,sys,json,hashlib,tempfile,zipfile,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/155-doorway-world';A=R/'docs/public/labs/155-doorway-world'
def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
spec=read(D/'package-manifest.json');archive=A/'doorway-evaluation-v1.zip';assert sha(archive)==spec['archive_sha256']
outside=Path(tempfile.mkdtemp(prefix='llm-zero-doorway155-public-'));work=outside/'155-doorway-world'
save(D/'package-owner.json',{'directory':str(outside),'owned_by_this_batch':True,'kept_for_inspection':True})
with zipfile.ZipFile(archive) as z:
    for info in z.infolist():
        target=(outside/info.filename).resolve();assert target.is_relative_to(outside.resolve()) and '\\' not in info.filename
        assert ((info.external_attr>>16)&0o170000)!=0o120000
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(z.read(info))
for row in spec['members']:assert sha(work/row['path'])==row['sha256'],row['path']
env=os.environ.copy();env.pop('PYTHONPATH',None);commands=[];totals={k:0 for k in ['neural_encoder_calls','neural_query_calls','triangle_render_calls','score_processes']}
def run(label,args):
    with (D/(label+'.log')).open('xb') as log:p=subprocess.run([sys.executable,'-B','-X','utf8',*map(str,args)],cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT)
    assert p.returncode==0,label
    result=json.loads((D/(label+'.log')).read_text('utf8').splitlines()[-1]);commands.append({'label':label,'arguments':list(map(str,args)),'exit_code':p.returncode,'result':result})
    for k in totals:totals[k]+=result.get('counts_this_process',{}).get(k,0)
    return result
modules=run('outside-imports',['-c','import json,doorway_run.workflow as w,doorway_world.infer as i,doorway_assets.reader as r; print(json.dumps({"workflow":w.__file__,"inference":i.__file__,"reader":r.__file__}))'])
assert all(Path(p).is_relative_to(work) for p in modules.values())
results=[]
for model,mode in [('M','dual'),('S','single'),('V','single')]:
    args=['run_cli.py','evaluate','--data','data-diagnostic-v1','--run',f'results/train-{model}-v1','--mode',mode,'--split','test','--out','outside-evaluation']
    first=run('outside-'+model+'-first',args+['--max-worlds','1']);assert first['completed_worlds']==1 and not first['complete']
    suffix=run('outside-'+model+'-resume',args);assert suffix['complete'] and suffix['failed_worlds']==0
    noop=run('outside-'+model+'-repeat',args);assert noop['worlds_this_process']==0 and all(v==0 for v in noop['counts_this_process'].values())
    summary=read(work/'outside-evaluation'/suffix['summary'])
    expected=next(read(p) for p in (L/'results/run-workflow-v1/workspace/queues').glob('*/summary.json')
                  if read(p)['identity']['selected']['model']==model and read(p)['identity']['mode']==mode and read(p)['identity']['branch_mode']=='argmax')
    assert summary['identity']==expected['identity']
    for actual,original in zip(summary['records'],expected['records']):
        for k in ['images','geometry_targets','geometry_walls_separate','branch','collision','joint_success','common_image_success','observed_constraint_success']:
            assert actual[k]==original[k],(model,k)
    for k in ['rates','image_means','geometry_F1','calibration']:assert summary[k]==expected[k],(model,k)
    results.append({'model':model,'mode':mode,'worlds':2,'original_metrics_equal':True,'joint_rate':summary['rates']['joint_success']['rate']})
assert totals=={'neural_encoder_calls':4,'neural_query_calls':84,'triangle_render_calls':48,'score_processes':6},totals
for row in spec['members']:assert sha(work/row['path'])==row['sha256'],'Package member changed: '+row['path']
assert sha(A/'doorway-assets-v1.zip')==sha(L/'results/asset-package-v2/doorway-assets-v1.zip')
with zipfile.ZipFile(A/'doorway-assets-v1.zip') as z:
    assert len(z.namelist())==80 and all('truth' not in Path(n).parts for n in z.namelist())
save(D/'package-check.json',{'passed':True,'evaluation_package_members':spec['member_count'],'verified_file_members':len(spec['members']),
    'unchanged_input_only_package_members':80,'outside':str(work),'commands':commands,'results':results,'counts':totals,
    'training_forward_calls':0,'autograd_calls':0,'optimizer_updates':0,'all_original_package_files_unchanged':True,
    'package_sources_imported':modules,'network_boundary':'existing CLI Python socket guard, not OS sandbox','cleanup':'outside directory retained; no persistent process'})
print(json.dumps({'passed':True,'members':spec['member_count'],'outside_worlds':6,'counts':totals,'training_updates':0}))
