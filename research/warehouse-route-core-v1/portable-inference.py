from pathlib import Path
import ast,hashlib,json,os,shutil,subprocess,sys,tempfile,zipfile
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/157-warehouse-route';sys.path.insert(0,str(L))
from route_io import read_jsonl,write_jsonl,write_json
from independent_score import score,grade
from neural_state import load_state
from neural_infer import load_model,infer
torch.set_num_threads(2);torch.use_deterministic_algorithms(True)
root=Path(tempfile.mkdtemp(prefix='warehouse-inference-v1-'));package=root/'package';package.mkdir()
modules=['neural_model.py','neural_state.py','neural_infer.py','route_io.py','independent_score.py','score_cli.py']
for n in modules:shutil.copyfile(L/n,package/n)
for mode in ['sft','ppo-exact','ppo-flawed']:shutil.copyfile(L/'runs/core-v3'/(mode+'-continuous')/'model.pt',package/(mode+'.pt'))
shutil.copyfile(R/'LICENSE.md',package/'LICENSE.md')
(package/'README.md').write_text('''# 原创仓库路线诊断模型包

需要已安装PyTorch与NumPy的Python环境；本批实际检查为Python3.13.7/PyTorch2.9.1+cpu/NumPy2.3.5。
本包含三个原创261003参数actor，只用于有限任务教学，未完成完整CPU三seed训练。
python -B neural_infer.py --model sft.pt --inputs inputs.jsonl --out output-new
python -B score_cli.py --inputs inputs.jsonl --responses output-new/responses.jsonl --out score-new.json
输入由调用者提供。包内无训练器、环境、生成器或隐藏真值；评分模块与推理模块独立。
DocJlm/llm-from-zero 原创文件，CC-BY-NC-SA-4.0见LICENSE.md。没有重新分发上游权重或论文。
''',encoding='utf8',newline='\n')
write_json(package/'SOURCE-MANIFEST.json',{'files':[{'path':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(package.iterdir())]})
bundle=L/'packages/warehouse-neural-v1.zip'
with zipfile.ZipFile(bundle,'x',compression=zipfile.ZIP_DEFLATED) as z:
    for p in sorted(package.iterdir()):
        entry=zipfile.ZipInfo(p.name,date_time=(2026,10,26,0,0,0));entry.compress_type=zipfile.ZIP_DEFLATED;z.writestr(entry,p.read_bytes())
external=root/'unpacked-new-directory';external.mkdir()
with zipfile.ZipFile(bundle) as z:z.extractall(external)
for p in package.iterdir():assert p.read_bytes()==(external/p.name).read_bytes()
tasks=[]
for split in ['test','length_ood','structure_ood']:tasks+=read_jsonl(L/'data-v1/diagnostic'/split/'inputs.jsonl')
results=L/'results/core-v3';write_jsonl(results/'inputs.jsonl',tasks)
env=dict(os.environ);env.pop('PYTHONPATH',None);env['PYTHONDONTWRITEBYTECODE']='1'
outputs=[];rollout_audits=[]
for mode in ['sft','ppo-exact','ppo-flawed']:
    model,meta=load_model(L/'runs/core-v3'/(mode+'-continuous')/'model.pt');responses=infer(model,tasks);graded=score(tasks,responses)
    write_jsonl(results/mode/'responses.jsonl',responses);write_json(results/mode/'strict-score.json',graded)
    write_json(results/mode/'inference.json',{'calls':dict(model.calls),'selection':meta['selection'],'model_hash':meta['model_hash']})
    matches=[]
    for renamed in [False,True]:
        label=mode+('-renamed' if renamed else '-original');ts=[dict(t,id='external-'+str(i)) if renamed else t for i,t in enumerate(tasks)]
        inputs=root/(label+'-inputs.jsonl');write_jsonl(inputs,ts);out=root/(label+'-outputs')
        cmd=[sys.executable,'-B','-E','-s',str(external/'neural_infer.py'),'--model',str(external/(mode+'.pt')),'--inputs',str(inputs),'--out',str(out)]
        process=subprocess.run(cmd,cwd=external,env=env,capture_output=True,text=True,encoding='utf8');assert process.returncode==0,(label,process.stdout,process.stderr)
        actual=read_jsonl(out/'responses.jsonl');normalized=[dict(r,id=tasks[i]['id']) for i,r in enumerate(actual)]
        assert normalized==responses,label
        actual_grade=score(ts,actual);assert actual_grade['successes']==graded['successes']
        matches.append({'renamed':renamed,'responses_identical_after_ID_mapping':True,'tasks':len(tasks),
                        'calls':json.loads((out/'inference.json').read_text(encoding='utf8'))['calls']})
    outputs.append({'mode':mode,'strict_successes':graded['successes'],'denominator':graded['denominator'],
                    'reasons':graded['reasons'],'local_calls':dict(model.calls),'external_runs':matches})
    if mode!='sft':
        state=load_state(L/'runs/core-v3'/(mode+'-continuous')/'checkpoint.pt')
        rows=[r for group in state['rollouts'] for r in group['rows']]+[r for warm in state['warmup'] for r in warm['rollout']['rows']]
        for r in rows:assert grade(r['task'],r['actions'])['success']==bool(r['strict_success'])
        rollout_audits.append({'mode':mode,'new_rollout_rows_including_warmup':len(rows),'strict_successes':sum(r['strict_success'] for r in rows),
                              'positive_training_rewards':sum(r['reward'] for r in rows),'false_positive_rewards':sum(r['reward']==1 and r['strict_success']==0 for r in rows)})
for mod in ['neural_infer.py','neural_model.py','neural_state.py']:
    source=(package/mod).read_text(encoding='utf8');tree=ast.parse(source)
    names=[node.module for node in ast.walk(tree) if isinstance(node,ast.ImportFrom)]
    assert not any(n in ('finite_routes','route_data','neural_train','independent_score') for n in names)
write_json(D/'portable-inference-check.json',{'external_root':str(root),'package_members':len(list(package.iterdir())),
    'package_path':bundle.relative_to(R).as_posix(),'package_bytes':bundle.stat().st_size,'package_sha256':hashlib.sha256(bundle.read_bytes()).hexdigest(),
    'results':outputs,'training_rollout_independent_audit':rollout_audits,'source_import_separation_passed':True,
    'complete_three_seed_mean':None,'missing_seeds':[29,43]})
print(json.dumps({'results':[{k:r[k] for k in ['mode','strict_successes','denominator']} for r in outputs],'rollouts':rollout_audits}))
