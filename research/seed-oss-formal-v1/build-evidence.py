from pathlib import Path
import sys,json,hashlib,shutil,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter';P=R/'docs/public/labs/158-two-counter';P.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(L))
from counter_io import TOKEN_ID,TOKENS,policy
from budget_controller import run_producer
from independent_score import score_one,audit_events
def write(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
task={'id':'teaching-example-only','version':'two-counter-v1','initial':[2,4],'operations':['ADD0_3','SWAP','SUM0'],'registers':['A','B']}
cases=[]
for mode in ['U','S','F','H']:
 for budget in [0,3,7,16,32,64]:
  for reflection in [False,True]:
   names=['THINK','STATE','5','4','SEP']+(['REFLECT','2','ENDREFLECT'] if reflection else [])+['STATE','4','5','SEP','STATE','9','5','SEP','ENDTHINK','ANSWER','9','5','4','EOS']
   whole=[TOKEN_ID[x] for x in names];answer=[TOKEN_ID[x] for x in ['9','5','4','EOS']]
   def producer(prefix):
    prefix=list(prefix)
    if TOKEN_ID['ANSWER'] in prefix:return answer[len(prefix)-prefix.index(TOKEN_ID['ANSWER'])-1]
    if prefix and prefix[-1]==TOKEN_ID['ENDTHINK']:return TOKEN_ID['ANSWER']
    assert prefix==whole[:len(prefix)]
    return whole[len(prefix)]
   p=policy(mode,budget if mode in ['S','F'] else None,budget if mode=='H' else 128)
   response=run_producer(task,p,producer);score=score_one(task,response,p)
   prefixes=[]
   for i in range(len(response['events'])+1):
    a=audit_events(response['events'][:i],p,response['stop_reason'] if i==len(response['events']) else 'cancelled')
    prefixes.append({k:a[k] for k in ['counts','trace_fragment','reflection_fragments','self_report_max_abs_error','self_reports']})
   cases.append({'mode':mode,'budget':budget,'reflection':reflection,'policy':p,'events':[dict(e,token=TOKENS[e['token_id']]) for e in response['events']],'stop_reason':response['stop_reason'],'success':score['success'],'format_ok':score['format_ok'],'prefixes':prefixes})
write(R/'docs/.vitepress/theme/data/seed-oss-budget-examples.json',{'provenance':'scripted_fixture; exact arithmetic continuation, no neural inference','task':task,'cases':cases})
neural=json.loads((L/'neural-outputs/core-v1/summary.json').read_bytes())
queue=json.loads((R/'research/two-counter-run-v1/queue-check.json').read_bytes())
rows=[]
for key,label in [('continuous','连续完成'),('split','第7事务后重开'),('interrupted','响应写出后终止并恢复')]:
 c=queue['runtime_costs'][key];lost=1 if key=='interrupted' else 0
 rows.append({'key':key,'label':label,**c,'lost_generated_tokens':lost,'actual_forward_calls':c['forward_calls']+lost,'actual_input_token_positions':c['input_token_positions']+lost})
observed={'provenance':'actual CPU diagnostic results; reused evidence, zero new neural work in page preparation','trained_step':12,'conditions':neural['conditions'],'logical_cost':queue['logical_cost'],'transactions':queue['transactions'],'recovery':rows,'source_hashes':{str(p.relative_to(R)).replace('\\','/'):sha(p) for p in [L/'neural-outputs/core-v1/summary.json',R/'research/two-counter-run-v1/queue-check.json']}}
write(R/'docs/.vitepress/theme/data/seed-oss-observation.json',observed);write(P/'observations.json',observed)
for name in ['two-counter-score-v2.zip','two-counter-neural-v1.zip','two-counter-queue-v1.zip']:shutil.copyfile(L/'portable'/name,P/name)
for src,name in [(L/'reports/run-v1/diagnostic-report.json','diagnostic-report.json'),(L/'full-plan-v1/plan.json','full-plan.json'),(R/'research/two-counter-run-v1/queue-requests.jsonl','queue-requests.jsonl')]:shutil.copyfile(src,P/name)
# Preserve source/data bytes and fixed relative paths. No upstream snapshots or environments.
members={}
for pattern in ['*.py','*.md','input-contract-v1.json','configs/*.json','data-v1/**/*','fixtures-v2/**/*','full-plan-v1/*','reports/run-v1/*']:
 for path in L.glob(pattern):
  if path.is_file():members[path.relative_to(R).as_posix()]=path.read_bytes()
for rel in ['LICENSE.md','THIRD_PARTY_NOTICES.md','labs/158-two-counter/neural-runs/core-v1/continuous/inference.pt','labs/158-two-counter/neural-outputs/core-v1/summary.json','research/two-counter-run-v1/queue-requests.jsonl','research/seed-oss-primary-v1/experiment-design.md']:
 p=R/rel
 if p.exists():members[rel]=p.read_bytes()
members['START_HERE.md']=('''# 双计数器源码与数据包

本包保留项目根目录布局。数据/评分仅需Python标准库；神经路径采用已验证的Python3.13.7、PyTorch2.9.1+cpu与NumPy2.3.5。没有打包依赖、上游模型或虚拟环境。

从解压根目录执行：

    python -B labs/158-two-counter/test_counter.py
    python -B labs/158-two-counter/neural_train_cli.py --config labs/158-two-counter/configs/diagnostic-sft.json --data labs/158-two-counter/data-v1 --out labs/158-two-counter/neural-runs/new-diagnostic --until 12

数据、配置和源码版本原样保留。源码/数据可重建新的训练运行；没有打包旧优化器检查点，不能用新目录冒充续跑原12步。随附inference.pt是本项目25,312参数诊断权重，13条件均0/16，不是Seed-OSS权重或能力复现。

完整三seed CPU计划在labs/158-two-counter/full-plan-v1/plan.json，2000更新尚未执行。GPU/DDP为research/seed-oss-primary-v1/experiment-design.md中的设计，当前CLI固定CPU。

六请求队列例在research/two-counter-run-v1/queue-requests.jsonl，复制后按RUN_GUIDE运行。训练/队列输出必须用新目录；同一身份的续跑按各CLI说明进行。

根LICENSE.md规定本项目原创内容许可；依赖和参考资料保留各自许可。SHA256SUMS.json记录除其自身外每个包内文件的字节摘要。完整过程证据仍在项目research中；包没有声称包含全部历史失败或源码阅读快照。
''').encode('utf8')
members['SHA256SUMS.json']=(json.dumps({k:hashlib.sha256(v).hexdigest() for k,v in sorted(members.items())},indent=2)+'\n').encode()
archive=P/'two-counter-source-v1.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for name,b in sorted(members.items()):
  info=zipfile.ZipInfo(name,(2026,10,26,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,b)
write(D/'evidence-build.json',{'scripted_cases':len(cases),'neural_calls':0,'source_archive_members':len(members),'assets':{p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(P.iterdir()) if p.is_file()}})
print(json.dumps({'scripted_cases':len(cases),'source_members':len(members),'source_bytes':archive.stat().st_size,'assets':len(list(P.iterdir()))}))
