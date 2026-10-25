from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter';sys.path.insert(0,str(L))
from counter_io import write_json
from scripted_controls import policies
sha=lambda b:hashlib.sha256(b).hexdigest()
members={name:(L/name).read_bytes() for name in ['counter_io.py','budget_controller.py','neural_state.py','neural_model.py','neural_infer.py','neural_infer_cli.py','independent_score.py','score_cli.py']}
members['inference.pt']=(L/'neural-runs/core-v1/continuous/inference.pt').read_bytes();members['LICENSE.md']=(R/'LICENSE.md').read_bytes()
members['README.md']=('''# 双计数器小模型输入专用包

需要Python与PyTorch；本次实际环境Python3.13.7、torch2.9.1+cpu，未安装新依赖。
这是25,312参数、12更新的教学诊断模型，未完成完整训练，不是Seed-OSS权重。
包内无训练数据、隐藏真值、数据生成器、优化器、训练器或脚本oracle。

python -B neural_infer_cli.py --model inference.pt --inputs inputs.jsonl --out inference-new --mode F --thinking-budget 0 --max-new-tokens 128
python -B score_cli.py --inputs inputs.jsonl --responses inference-new/responses.jsonl --out score-new.json --mode F --thinking-budget 0 --max-new-tokens 128

结果目录/文件须不存在。请求条件由调用方绑定，不能从响应反推；默认U/128。
forced/prefill不是模型生成；generated带实际logprob。控制ID仍进入可见前缀计算。
模型可输出非法格式，失败与截断不能从分母删除。GPU/DDP/队列/完整训练尚未实现。
manifest.json记录其余成员SHA256。源码与原创模型沿用LICENSE.md。
''').encode('utf8')
manifest={'version':'two-counter-neural-v1','members':[{'name':name,'bytes':len(raw),'sha256':sha(raw)} for name,raw in sorted(members.items())],
 'weights_origin':'original Lab158 CPU SFT diagnostic; no upstream weight download','training_data_included':False,'optimizer_included':False,'full_training_completed':False}
members['manifest.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode('utf8')
package=L/'portable/two-counter-neural-v1.zip'
with zipfile.ZipFile(package,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for name,raw in sorted(members.items()):
        entry=zipfile.ZipInfo(name,(1980,1,1,0,0,0));entry.compress_type=zipfile.ZIP_DEFLATED;entry.external_attr=0o100644<<16;z.writestr(entry,raw)
outside=Path(tempfile.mkdtemp(prefix='two-counter-neural-portable-')).resolve();assert R not in outside.parents
with zipfile.ZipFile(package) as z:
    assert set(z.namelist())==set(members)
    for name in z.namelist():assert '/' not in name and '\\' not in name;(outside/name).write_bytes(z.read(name))
for row in manifest['members']:assert sha((outside/row['name']).read_bytes())==row['sha256']
shutil.copyfile(L/'neural-outputs/core-v1/inputs.jsonl',outside/'inputs.jsonl');write_json(outside/'policy-grid.json',policies())
for p in (L/'neural-outputs/core-v1').glob('*.responses.jsonl'):shutil.copyfile(p,outside/('expected-'+p.name))
probe='''from pathlib import Path
import importlib.util,json
import torch
from counter_io import read_jsonl,write_json,write_jsonl
from neural_infer import load_export,infer
from independent_score import score
torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
for name in ['neural_train','neural_data','generate_data','scripted_controls']:assert importlib.util.find_spec(name) is None,name
tasks=read_jsonl('inputs.jsonl');mapping={t['id']:'external-'+str(i) for i,t in enumerate(tasks)};renamed=[{**t,'id':mapping[t['id']]} for t in tasks]
model,metadata=load_export('inference.pt');grid=json.loads(Path('policy-grid.json').read_text(encoding='utf8'));results=[];all_work=[]
for label,p in grid.items():
    expected=read_jsonl('expected-'+label+'.responses.jsonl')
    actual,work=infer(model,tasks,p);assert actual==expected,label;all_work+=work
    write_jsonl(label+'.responses.jsonl',actual)
    moved,moved_work=infer(model,renamed,p);all_work+=moved_work
    reverse={v:k for k,v in mapping.items()};restored=[{**r,'id':reverse[r['id']]} for r in moved];assert restored==expected,label
    graded=score(tasks,actual,p);shifted=score(renamed,moved,p)
    for row in shifted['details']:row['id']=reverse[row['id']]
    assert graded==shifted
    results.append({'condition':label,'rows':len(tasks),'generated_ids_and_logprobs_exact':True,'renamed_id_contents_exact':True,'successes':graded['successes']})
    print(label,'checked',flush=True)
forged=read_jsonl('expected-F-0.responses.jsonl')
for row in forged:row['policy']=grid['U']
rejected=score(tasks,forged,grid['F-0']);assert rejected['successes']==0 and all(x['error']=='requested policy mismatch' for x in rejected['details'])
write_json('probe-result.json',{'passed':True,'conditions':results,'model_work':model.work,'generated_tokens':sum(r['generated_tokens'] for r in all_work),'neural_input_rows':len(tasks)*len(grid)*2,'policy_forgery_rejections':16,'training_modules_absent':True,'backwards':0,'optimizer_updates':0})
'''
(outside/'verify-package.py').write_text(probe,encoding='utf8',newline='\n')
env=dict(os.environ);env.pop('PYTHONPATH',None);env['PYTHONNOUSERSITE']='1'
def execute(args,log):
    with log.open('xb') as target:run=subprocess.run([sys.executable,'-B','-E','-s','-X','utf8',*args],cwd=outside,env=env,stdout=target,stderr=subprocess.STDOUT)
    if run.returncode:print(log.read_text(encoding='utf8')[-3000:],flush=True)
    assert run.returncode==0,(run.returncode,log)
execute(['verify-package.py'],outside/'probe.log')
execute(['neural_infer_cli.py','--model','inference.pt','--inputs','inputs.jsonl','--out','cli-inference','--mode','F','--thinking-budget','0','--max-new-tokens','128'],outside/'cli-inference.log')
execute(['score_cli.py','--inputs','inputs.jsonl','--responses','cli-inference/responses.jsonl','--out','cli-score.json','--mode','F','--thinking-budget','0','--max-new-tokens','128'],outside/'cli-score.log')
from counter_io import read_jsonl
assert read_jsonl(outside/'cli-inference/responses.jsonl')==read_jsonl(L/'neural-outputs/core-v1/F-0.responses.jsonl')
assert json.loads((outside/'cli-score.json').read_text(encoding='utf8'))==json.loads((L/'neural-outputs/core-v1/F-0.score.json').read_text(encoding='utf8'))
result=json.loads((outside/'probe-result.json').read_text(encoding='utf8'));cli=json.loads((outside/'cli-inference/work.json').read_text(encoding='utf8'))
result.update(package=package.relative_to(R).as_posix(),package_bytes=package.stat().st_size,package_sha256=sha(package.read_bytes()),members=len(members),outside_directory=str(outside),
 cli_matches=True,cli_work={'forward_calls':cli['forward_calls'],'input_token_positions':cli['input_token_positions'],'generated_tokens':cli['generated_tokens']},outside_artifacts_retained=True)
write_json(D/'portable-check.json',result);write_json(L/'portable/neural-manifest-v1.json',manifest)
print(json.dumps({k:v for k,v in result.items() if k!='conditions'},ensure_ascii=False))
