from pathlib import Path
import sys,json,hashlib,ast
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/148-rule-drafts';sys.path.insert(0,str(L));import checkpoint
def read(p):return json.loads(p.read_bytes())
def put(p,x):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
assert all(read(L/p/'results.json')['passed'] for p in ['boundaries-v1','generation-check-v1','probability-v1','isolation-v2','scoring-controls-v1'])
table=['\n本次三条完整路径的实际结果如下。各有18请求、同一世界、相同6步模型；证书分母12，直接模式不计证书。\n','| 路径 | 输出词元 | 提出候选 | 接受候选 | 格式/答案/联合正确 |','|---|---:|---:|---:|---|']
for k in ['base','single','double']:
 samples=read(L/f'generate-greedy-{k}-v1/samples.json');score=read(L/f'score-greedy-{k}-v1/scores.json')['overall'];assert score['requests']==18 and score['parseable']==score['answer_correct']==score['joint_correct']==0
 table.append(f"| {k} | {sum(len(r['output_ids']) for r in samples)} | {sum(r['stats']['proposed'] for r in samples)} | {sum(r['stats']['accepted'] for r in samples)} | 0 / 0 / 0 |")
p=L/'README.md';s=p.read_text(encoding='utf8');needle='## 7. 哪些证据支持哪些结论';assert needle in s;p.write_text(s.replace(needle,'\n'.join(table)+'\n\n'+needle),encoding='utf8',newline='\n')
files=sorted(L.glob('*.py'))
for p in files:ast.parse(p.read_text(encoding='utf8'))
runtime={'version':'rule-drafts148-recovery-v1','runtime':checkpoint.runtime(),'source_sha256':checkpoint.source_identity(),'bound_runtime_modules':checkpoint.SOURCES,'files':[{'name':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files],'runtime_modules_unchanged_since_first_training':True,'local_checkpoints_excluded':True}
trained=checkpoint.load(L/'train-full-v1/checkpoint.pt','training148-v1');assert trained['source_sha256']==runtime['source_sha256'];put(L/'runtime-source-v5.json',runtime)
# Only the checker changed after its first successful children; no runtime edit.
put(D/'manual-and-failed-runs.json',{'manual_probe':{'description':'Unwrapped actual greedy smoke cache replay from the preceding context; terminal session77257 exit0, printed smoke_state_replayed true','captured_model_counters':False,'derived_model_calls':{'main':3,'draft':3},'optimizer_updates':0,'scope':'Counts derived from the three-request replay path, not a captured counter snapshot'},'failures':[{'run':'isolation-v1','cause':'Checker wrote the same exclusive results.json twice; actual training1update and generation both exit0; source snapshot preserved','fix':'Separate child result filenames, isolation-v2 succeeds','runtime_changed':False},{'run':'random-ready-resume-v1','cause':'Dependent resume launched before paused producer reached terminal status; checkpoint did not yet exist','fix':'Waited for pause exit0, reran resume-v2 in fresh output; succeeded','neural_forwards_before_failure':0,'optimizer_updates':0,'runtime_changed':False}]})
print({'runtime_sources':len(files),'bound_runtime':len(checkpoint.SOURCES),'source_sha256':runtime['source_sha256'],'full_greedy_tokens':3825})
