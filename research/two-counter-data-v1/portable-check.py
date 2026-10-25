from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter';sys.path.insert(0,str(L))
from counter_io import read_jsonl,write_jsonl,write_json,canonical,input_hash
from scripted_controls import policies
sha=lambda b:hashlib.sha256(b).hexdigest()
files={name:(L/name).read_bytes() for name in ['counter_io.py','independent_score.py','score_cli.py']}
files['LICENSE.md']=(R/'LICENSE.md').read_bytes()
files['README.md']=('''# 双计数器独立评分包

仅含标准库评分器和公开协议，没有生成器、隐藏真值、模型、训练代码或上游快照。
输入是注册题目的inputs.jsonl，响应是带来源标签与逐token事件的responses.jsonl。

python -B score_cli.py --inputs inputs.jsonl --responses responses.jsonl --out score-new.json

默认请求U/128；审计其他条件须显式加 --mode S --thinking-budget 16 --max-new-tokens 128。
调用方的条件与响应声明不同时，该行失败；不从响应反推请求条件。

输出文件必须不存在。缺失/异常/截断保留在分母，未知或重复ID令总成功率为空。
forced/prefill不算generated；无自报误差为null。脚本来源仍是脚本，不是神经成绩。
清单给出其余5个文件的SHA256。沿用LICENSE.md。完整协议与源版本由外部包记录固定。
''').encode('utf8')
manifest={'version':'two-counter-score-v2','files':[{'name':name,'bytes':len(raw),'sha256':sha(raw)} for name,raw in sorted(files.items())],
          'inference_model_included':False,'hidden_truth_included':False,'upstream_files_included':False}
files['manifest.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode('utf8')
package=L/'portable/two-counter-score-v2.zip';package.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(package,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for name,raw in sorted(files.items()):
        entry=zipfile.ZipInfo(name,(1980,1,1,0,0,0));entry.compress_type=zipfile.ZIP_DEFLATED;entry.external_attr=0o100644<<16;z.writestr(entry,raw)
outside=Path(tempfile.mkdtemp(prefix='two-counter-portable-')).resolve();assert R not in outside.parents
with zipfile.ZipFile(package) as z:
    assert set(z.namelist())==set(files)
    for name in z.namelist():
        assert '/' not in name and '\\' not in name and name not in ('.','..')
        (outside/name).write_bytes(z.read(name))
for row in manifest['files']:assert sha((outside/row['name']).read_bytes())==row['sha256']
tasks=read_jsonl(D/'diagnostic-eval-inputs.jsonl');write_jsonl(outside/'inputs.jsonl',tasks)
mapping={t['id']:'moved-'+str(i) for i,t in enumerate(tasks)}
renamed=[{**t,'id':mapping[t['id']]} for t in tasks];write_jsonl(outside/'renamed-inputs.jsonl',renamed)
results=[]
env=dict(os.environ);env.pop('PYTHONPATH',None);env['PYTHONNOUSERSITE']='1'
def run(args,log):
    with log.open('xb') as output:
        result=subprocess.run([sys.executable,'-B','-E','-s','-X','utf8',*args],cwd=outside,env=env,stdout=output,stderr=subprocess.STDOUT)
    assert result.returncode==0,(result.returncode,log)
for p in sorted((L/'controls-v2').glob('*.responses.jsonl')):
    label=p.name.removesuffix('.responses.jsonl');responses=read_jsonl(p);target=outside/p.name;shutil.copyfile(p,target)
    requested=policies()[label];flags=['--mode',requested['mode'],'--max-new-tokens',str(requested['max_new_tokens'])]
    if requested['thinking_budget'] is not None:flags+=['--thinking-budget',str(requested['thinking_budget'])]
    score_name=label+'.score.json'
    run(['score_cli.py','--inputs','inputs.jsonl','--responses',target.name,'--out',score_name,*flags],outside/(label+'.log'))
    expected=json.loads((L/'controls-v2'/score_name).read_text(encoding='utf8'));actual=json.loads((outside/score_name).read_text(encoding='utf8'));assert expected==actual
    moved=[{**x,'id':mapping[x['id']]} for x in responses];write_jsonl(outside/(label+'.renamed.responses.jsonl'),moved)
    run(['score_cli.py','--inputs','renamed-inputs.jsonl','--responses',label+'.renamed.responses.jsonl','--out',label+'.renamed.score.json',*flags],outside/(label+'.renamed.log'))
    other=json.loads((outside/(label+'.renamed.score.json')).read_text(encoding='utf8'))
    normalized=json.loads(canonical(other));reverse={v:k for k,v in mapping.items()}
    for row in normalized['details']:row['id']=reverse[row['id']]
    assert normalized==expected
    results.append({'condition':label,'rows':len(tasks),'original_score_equal':True,'renamed_score_equal':True,
                    'outside_score_sha256':sha((outside/score_name).read_bytes())})
forged=read_jsonl(L/'controls-v2/S-16.responses.jsonl')
for row in forged:row['policy']=policies()['U']
write_jsonl(outside/'forged.responses.jsonl',forged)
run(['score_cli.py','--inputs','inputs.jsonl','--responses','forged.responses.jsonl','--out','forged.score.json','--mode','S','--thinking-budget','16','--max-new-tokens','128'],outside/'forged.log')
rejected=json.loads((outside/'forged.score.json').read_text(encoding='utf8'))
assert rejected['successes']==0 and all(r['error']=='requested policy mismatch' for r in rejected['details'])
# Neither the dataset generator nor controller exists on this interpreter's import path.
run(['-c',"import importlib.util; assert importlib.util.find_spec('generate_data') is None; assert importlib.util.find_spec('budget_controller') is None; print('independent package only')"],outside/'import-boundary.log')
record={'passed':True,'package':package.relative_to(R).as_posix(),'package_bytes':package.stat().st_size,'package_sha256':sha(package.read_bytes()),'members':len(files),
 'outside_directory':str(outside),'conditions':results,'input_rows':len(tasks),'positive_score_runs':len(results)*2,'policy_forgery_rejected_rows':len(tasks),'score_runs':len(results)*2+1,'source_and_controller_absent':True,'neural_calls':0,'outside_artifacts_retained':True}
write_json(D/'portable-check-v2.json',record);write_json(L/'portable/manifest-v2.json',manifest)
print(json.dumps({k:v for k,v in record.items() if k!='conditions'},ensure_ascii=False))
