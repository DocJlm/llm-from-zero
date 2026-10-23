from pathlib import Path
import tempfile,zipfile,json,subprocess,sys,hashlib,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/143-reference-voice';pack=json.loads((D/'package.json').read_bytes());root=Path(tempfile.mkdtemp(prefix='Lab143 中文 空格 ')).resolve()
with zipfile.ZipFile(R/pack['path']) as z:
    for name in z.namelist():assert (root/name).resolve().is_relative_to(root)
    z.extractall(root)
work=root/'143-reference-voice';manifest=json.loads((work/'MANIFEST.json').read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for x in manifest['files']:assert sha(work/x['path'])==x['sha256']
commands=[['build-data.py','--output','rerun-data'],['check-data.py','--data','rerun-data','--output','rerun-data-check'],['run-reference.py','--output','rerun-reference'],['resource-budget.py','--output','rerun-budget'],['check-model.py','--data','rerun-data','--output','rerun-model'],['render-material.py','--data','rerun-data','--output','rerun-material'],['check-material.py','--material','rerun-material','--output','rerun-material-check'],['plot-material.py','--material','rerun-material']];results=[]
for i,cmd in enumerate(commands):
    start=time.time();p=subprocess.run([sys.executable,'-B','-X','utf8',*cmd],cwd=work,capture_output=True);log=D/f'external-{i+1}.log';log.write_bytes(p.stdout+p.stderr);results.append({'command':cmd,'exit_code':p.returncode,'seconds':time.time()-start,'log':log.relative_to(R).as_posix()});(D/'external-progress.json').write_text(json.dumps({'external_cwd':str(work),'commands':results},ensure_ascii=False,indent=2)+'\n',encoding='utf8');print({'command':cmd[0],'exit_code':p.returncode},flush=True)
    if p.returncode:raise SystemExit(p.returncode)
compared=[]
for old,new in [('data-v1','rerun-data'),('data-check-v1','rerun-data-check'),('reference-v1','rerun-reference'),('budget-v1','rerun-budget'),('model-check-v1','rerun-model'),('material-v1','rerun-material'),('material-check-v1','rerun-material-check')]:
    for p in sorted((L/old).rglob('*')):
        if p.is_file():q=work/new/p.relative_to(L/old);assert q.read_bytes()==p.read_bytes(),str(q);compared.append({'output':q.relative_to(work).as_posix(),'reference':p.relative_to(L).as_posix(),'sha256':sha(p)})
before={x['output']:sha(work/x['output']) for x in compared};p=subprocess.run([sys.executable,'-B','-X','utf8','build-data.py','--output','rerun-data'],cwd=work,capture_output=True);(D/'external-overwrite.log').write_bytes(p.stdout+p.stderr);assert p.returncode==1 and before=={k:sha(work/k) for k in before}
report={'passed':True,'external_cwd':str(work),'commands':results,'package_sha256':pack['sha256'],'package_members':pack['members'],'identical_output_files':len(compared),'files':compared,'overwrite_rejected_exit_code':p.returncode,'existing_outputs_unchanged':True,'temporary_directory_retained':True,'new_training_or_generation_runs':False,'bounded_model_diagnostics_repeated':True};(D/'external-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print({'passed':True,'commands':len(results),'identical_output_files':len(compared)})
