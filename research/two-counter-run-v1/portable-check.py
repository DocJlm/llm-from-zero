from pathlib import Path
import copy,hashlib,json,os,shutil,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter';sys.path.insert(0,str(L))
from counter_io import read_jsonl,write_json,write_jsonl,input_hash
from prefix_queue import load_checkpoint,requests,signature,validate_state,relocate
sha=lambda b:hashlib.sha256(b).hexdigest()
model=L/'neural-runs/core-v1/continuous/inference.pt';inputs=D/'queue-requests.jsonl';partial=L/'queues/run-v1/portable-partial'
def run(args,cwd,log):
    env=dict(os.environ);env.pop('PYTHONPATH',None);env['PYTHONNOUSERSITE']='1'
    with log.open('xb') as target:p=subprocess.run([sys.executable,'-B','-E','-s','-X','utf8',*args],cwd=cwd,env=env,stdout=target,stderr=subprocess.STDOUT)
    if p.returncode:print(log.read_text(encoding='utf8')[-2500:],flush=True)
    assert p.returncode==0,(p.returncode,log)
    return json.loads(log.read_text(encoding='utf8'))
reference=read_jsonl(D/'queue-reference.jsonl');boundary=sum(sum(e['kind']=='generated' for e in r['response']['events']) for r in reference[:2])+16
partial_result=run([str(L/'prefix_queue_cli.py'),'run','--model',str(model),'--requests',str(inputs),'--out',str(partial),'--max-transactions',str(boundary)],R,D/'portable-partial.log')
state=load_checkpoint(partial/'state.json');assert state['cursor']==2 and sum(e['kind']=='generated' for e in state['current']['events'])==16
files={name:(L/name).read_bytes() for name in ['prefix_queue.py','prefix_queue_cli.py','queue_control.py','counter_io.py','budget_controller.py','neural_model.py','neural_infer.py','neural_state.py','independent_score.py','score_cli.py']}
files['inference.pt']=model.read_bytes();files['LICENSE.md']=(R/'LICENSE.md').read_bytes()
files['README.md']=('''# 双计数器可恢复推理队列

需要Python/PyTorch；验证环境Python3.13.7、torch2.9.1+cpu。
包含原创12更新诊断权重；无训练数据/真值/训练器/脚本oracle。
requests.jsonl每行含request_id、公开task和调用方policy。

python -B prefix_queue_cli.py run --model inference.pt --requests requests.jsonl --out queue-new --max-transactions 7
python -B prefix_queue_cli.py run --model inference.pt --requests requests.jsonl --out queue-new

恢复会核模型/源码/请求/运行时签名，完成复开不加载模型。KV只在单次运行内复用，冷恢复前缀另计。
响应写出而检查点未提交的副本会保留在orphans，不计入完成分母后静默丢弃。
改ID须使用relocate：内容、条件、顺序必须相同，不能直接改签名绕过校验。
输出为request_id+response封装；评分时须从原请求取policy，不从输出反推。
各条件诊断仍0/16；本包证明运行/恢复机制，不证明模型能力收益。许可见LICENSE.md。
''').encode('utf8')
manifest={'format':'two-counter-queue-package-v1','files':[{'name':n,'bytes':len(b),'sha256':sha(b)} for n,b in sorted(files.items())],
 'upstream_weights_included':False,'hidden_truth_included':False,'training_code_included':False,'KV_persisted':False}
files['manifest.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode('utf8')
package=L/'portable/two-counter-queue-v1.zip'
with zipfile.ZipFile(package,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for n,b in sorted(files.items()):
        item=zipfile.ZipInfo(n,(1980,1,1,0,0,0));item.compress_type=zipfile.ZIP_DEFLATED;item.external_attr=0o100644<<16;z.writestr(item,b)
outside=Path(tempfile.mkdtemp(prefix='two-counter-queue-portable-')).resolve();assert R not in outside.parents
with zipfile.ZipFile(package) as z:
    assert set(z.namelist())==set(files)
    for n in z.namelist():assert '/' not in n and '\\' not in n;(outside/n).write_bytes(z.read(n))
for f in manifest['files']:assert sha((outside/f['name']).read_bytes())==f['sha256']
shutil.copyfile(inputs,outside/'requests.jsonl');original=requests(inputs);renamed=copy.deepcopy(original);mapping={}
for i,r in enumerate(renamed):
    old=r['request_id'];r['request_id']='moved-request-'+str(i);mapping[r['request_id']]=old;r['task']['id']='moved-task-'+str(i)
write_jsonl(outside/'renamed-requests.jsonl',renamed)
target=outside/'partial';target.mkdir();shutil.copyfile(partial/'state.json',target/'state.json');shutil.copytree(partial/'rows',target/'rows')
migrated=run(['prefix_queue_cli.py','relocate','--model','inference.pt','--old-requests','requests.jsonl','--new-requests','renamed-requests.jsonl','--old-out','partial','--new-out','renamed'],outside,outside/'relocate.log')
assert migrated['copied_completed']==2 and migrated['copied_partial_tokens']==16 and migrated['new_model_calls']==0
resumed=run(['prefix_queue_cli.py','run','--model','inference.pt','--requests','requests.jsonl','--out','partial'],outside,outside/'resume.log')
renamed_result=run(['prefix_queue_cli.py','run','--model','inference.pt','--requests','renamed-requests.jsonl','--out','renamed'],outside,outside/'renamed.log')
before=sha((outside/'renamed/state.json').read_bytes());noop=run(['prefix_queue_cli.py','run','--model','inference.pt','--requests','renamed-requests.jsonl','--out','renamed'],outside,outside/'noop.log')
assert not any(noop['new_runtime_cost'].values()) and noop['new_transactions']==0 and sha((outside/'renamed/state.json').read_bytes())==before
baseline=read_jsonl(L/'queues/run-v1/continuous/responses.jsonl');normal=read_jsonl(outside/'partial/responses.jsonl');changed=read_jsonl(outside/'renamed/responses.jsonl')
for i,r in enumerate(changed):r['request_id']=original[i]['request_id'];r['response']['id']=original[i]['task']['id']
def compare(a,b):
    maximum=0.
    for x,y in zip(a,b):
        assert x['request_id']==y['request_id'];left=x['response'];right=y['response'];assert {k:v for k,v in left.items() if k!='events'}=={k:v for k,v in right.items() if k!='events'}
        assert len(left['events'])==len(right['events'])
        for e,f in zip(left['events'],right['events']):
            assert {k:v for k,v in e.items() if k!='logprob'}=={k:v for k,v in f.items() if k!='logprob'}
            if 'logprob' in e:maximum=max(maximum,abs(e['logprob']-f['logprob']))
    assert maximum<3e-6;return maximum
diffs={'moved_partial':compare(baseline,normal),'renamed_partial':compare(baseline,changed)}
probe='''import importlib.util,json
from counter_io import read_jsonl
from independent_score import score_one
from prefix_queue import requests
for n in ['neural_train','neural_data','generate_data','scripted_controls']:assert importlib.util.find_spec(n) is None
req=requests('renamed-requests.jsonl');responses=read_jsonl('renamed/responses.jsonl')
assert len(req)==len(responses)==6
graded=[score_one(a['task'],b['response'],a['policy']) for a,b in zip(req,responses)]
assert sum(x['success'] for x in graded)==0
print(json.dumps({'score':0,'denominator':6,'training_modules_absent':True}))
'''
(outside/'verify.py').write_text(probe,encoding='utf8',newline='\n');verified=run(['verify.py'],outside,outside/'verify.log')
record={'passed':True,'package':package.relative_to(R).as_posix(),'members':len(files),'bytes':package.stat().st_size,'sha256':sha(package.read_bytes()),'outside_directory':str(outside),
 'partial_transactions':boundary,'partial_cursor':2,'partial_generated_in_current':16,'partial_creation':partial_result,'outside_resumes':[resumed,renamed_result],
 'complete_reopen':noop,'probability_differences':diffs,'verification':verified,'migration':migrated,'backwards':0,'optimizer_updates':0}
write_json(D/'portable-check.json',record);write_json(L/'portable/queue-manifest-v1.json',manifest)
print(json.dumps({k:v for k,v in record.items() if k not in ['outside_resumes','complete_reopen','partial_creation']},ensure_ascii=False))
