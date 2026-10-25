from pathlib import Path
import copy,hashlib,json,os,shutil,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/157-warehouse-route';sys.path.insert(0,str(L))
from route_io import read_jsonl,write_jsonl,write_json
from neural_state import load_state,save_state,tree_hash
from prefix_queue import run_queue,Lease
root=Path(tempfile.mkdtemp(prefix='warehouse-prefix-package-v1-'));package=root/'package';package.mkdir()
files=['prefix_queue.py','prefix_queue_cli.py','neural_model.py','neural_infer.py','neural_state.py','route_io.py','independent_score.py','score_cli.py']
for n in files:shutil.copyfile(L/n,package/n)
shutil.copytree(L/'queue-policies-v1',package/'policies');shutil.copyfile(R/'LICENSE.md',package/'LICENSE.md')
(package/'README.md').write_text('''# 仓库路线前缀队列包

原创模型与代码；需要已安装PyTorch/NumPy，实际检查2.9.1+cpu/2.3.5。
python -B prefix_queue_cli.py --policies policies/manifest.json --inputs inputs.jsonl --out queue --max-events 7
python -B prefix_queue_cli.py --policies policies/manifest.json --inputs inputs.jsonl --out queue
python -B score_cli.py --inputs inputs.jsonl --responses queue/responses.jsonl --out score.json
输入由调用者提供；无训练器、图搜索器和隐藏真值。固定快照0/2/4来自同一PPO轨迹，非并发训练。
完成复开不加载模型；更换输入/权重/配置/源码会拒绝原队列恢复。--fault-event仅供专门测试驱动，不用于普通运行。
CC-BY-NC-SA-4.0，见LICENSE.md；DocJlm/llm-from-zero原创，未分发上游权重或论文。
''',encoding='utf8',newline='\n')
write_json(package/'SOURCE-MANIFEST.json',{'files':[{'path':p.relative_to(package).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(package.rglob('*')) if p.is_file()]})
bundle=L/'packages/warehouse-prefix-queue-v1.zip'
with zipfile.ZipFile(bundle,'x',compression=zipfile.ZIP_DEFLATED) as z:
    for p in sorted(package.rglob('*')):
        if p.is_file():
            entry=zipfile.ZipInfo(p.relative_to(package).as_posix(),date_time=(2026,10,26,0,0,0));entry.compress_type=zipfile.ZIP_DEFLATED;z.writestr(entry,p.read_bytes())
external=root/'unpacked';external.mkdir()
with zipfile.ZipFile(bundle) as z:
    assert all(not n.startswith('/') and '..' not in Path(n).parts for n in z.namelist());z.extractall(external)
for p in package.rglob('*'):
    if p.is_file():assert p.read_bytes()==(external/p.relative_to(package)).read_bytes()
inputs=root/'inputs.jsonl';shutil.copyfile(L/'data-v1/diagnostic/test/inputs.jsonl',inputs)
manifest=external/'policies/manifest.json';env=dict(os.environ);env.pop('PYTHONPATH',None);env['PYTHONDONTWRITEBYTECODE']='1';processes=[]
def invoke(label,out,source=inputs,max_events=None,expected=0):
    cmd=[sys.executable,'-B','-E','-s',str(external/'prefix_queue_cli.py'),'--policies',str(manifest),'--inputs',str(source),'--out',str(out)]
    if max_events is not None:cmd+=['--max-events',str(max_events)]
    p=subprocess.run(cmd,cwd=external,env=env,capture_output=True,text=True,encoding='utf8')
    write_json(D/('package-'+label+'.json'),{'command':cmd,'exit_code':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
    assert p.returncode==expected,(label,p.stdout,p.stderr)
    if expected==0:processes.append(json.loads(p.stdout))
first=root/'first';invoke('first7',first,max_events=7);moved=root/'moved-directory';shutil.copytree(first,moved)
invoke('resume',moved);reference=L/'queues/version-v2/continuous'
assert tree_hash(load_state(moved/'state.pt'))==tree_hash(load_state(reference/'state.pt'))
assert (moved/'responses.jsonl').read_bytes()==(reference/'responses.jsonl').read_bytes()
before=tree_hash(load_state(moved/'state.pt'))
with Lease(moved/'queue.lock'):invoke('busy',moved,expected=1)
invoke('complete-reopen',moved);assert processes[-1]['models_loaded']==[] and processes[-1]['new_model_calls']=={}
assert tree_hash(load_state(moved/'state.pt'))==before
tasks=read_jsonl(inputs);renamed=root/'renamed-inputs.jsonl';write_jsonl(renamed,[dict(t,id='external-'+str(i)) for i,t in enumerate(tasks)])
rename_out=root/'renamed-run';invoke('renamed',rename_out,source=renamed)
actual=read_jsonl(rename_out/'responses.jsonl');expected=read_jsonl(reference/'responses.jsonl')
assert [dict(r,id=tasks[i]['id']) for i,r in enumerate(actual)]==expected
score_out=root/'external-score.json';cmd=[sys.executable,'-B',str(external/'score_cli.py'),'--inputs',str(inputs),'--responses',str(moved/'responses.jsonl'),'--out',str(score_out)]
p=subprocess.run(cmd,cwd=external,capture_output=True,text=True,encoding='utf8');assert p.returncode==0
assert json.loads(score_out.read_text(encoding='utf8'))==json.loads((L/'queues/version-v2/strict-score.json').read_text(encoding='utf8'))
rejections=[];original=load_state(moved/'state.pt')
mutations={
 'source':lambda s:s['signature']['sources'].update({'prefix_queue.py':'bad'}),
 'seed':lambda s:s['signature']['policy_manifest'].update(seed=74),
 'staleness':lambda s:s['signature']['policy_manifest'].update(max_staleness=1),
 'cursor':lambda s:s.update(cursor=999),
 'positive-logprob':lambda s:s['rows'][0]['tokens'][0].update(logprob=.5),
 'version':lambda s:s['events'][0].update(version=4),
 'token-count':lambda s:s['cost'].update(generated_tokens=999),
 'rng':lambda s:s.update(rng=s['rng'][:2])}
for name,mutate in mutations.items():
    out=root/('bad-'+name);out.mkdir();state=copy.deepcopy(original);mutate(state);save_state(out/'state.pt',state)
    try:run_queue(manifest,inputs,out)
    except (ValueError,RuntimeError) as exc:rejections.append({'case':name,'error':str(exc)[:200],'rejected':True})
    else:raise AssertionError(name+' accepted')
# A changed input file must not reuse the completed queue's answers.
try:run_queue(manifest,renamed,moved)
except ValueError as exc:rejections.append({'case':'input','error':str(exc),'rejected':True})
else:raise AssertionError('renamed input was accepted for existing state')
changed=root/'changed-policies';shutil.copytree(external/'policies',changed)
with (changed/'version-2.pt').open('ab') as f:f.write(b'x')
try:run_queue(changed/'manifest.json',inputs,moved)
except ValueError as exc:rejections.append({'case':'model','error':str(exc),'rejected':True})
else:raise AssertionError('changed weights accepted')
write_json(D/'portable-check.json',{'external_root':str(root),'package':bundle.relative_to(R).as_posix(),'package_bytes':bundle.stat().st_size,
 'package_sha256':hashlib.sha256(bundle.read_bytes()).hexdigest(),'package_members':len([p for p in package.rglob('*') if p.is_file()]),
 'moved_partial_queue_full_state_equal':True,'renamed_response_content_equal':True,'external_score_equal':True,
 'actual_cross_process_busy_rejection':True,'completed_reopen_new_inference':0,'successful_invocations':processes,'rejections':rejections})
print({'package_members':len([p for p in package.rglob('*') if p.is_file()]),'rejections':len(rejections),'all_checks_passed':True})
