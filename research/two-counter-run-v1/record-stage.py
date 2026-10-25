from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def info(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def write(p,obj):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
q=read(D/'queue-check.json');p=read(D/'portable-check.json');report=read(D/'report-check.json')
parts=[{'name':name,**cost} for name,cost in q['runtime_costs'].items()]
parts += [{'name':'uncommitted_measured_before_termination',**q['fault']['uncommitted_work_delta']},
          {'name':'portable_partial_creation',**p['partial_creation']['new_runtime_cost']}]
parts += [{'name':'portable_resume_'+str(i),**r['new_runtime_cost']} for i,r in enumerate(p['outside_resumes'])]
parts += [{'name':'32_intervention_requests',**report['intervention_queue_cost']}]
totals={key:sum(x[key] for x in parts) for key in ['forward_calls','input_token_positions','prefix_recompute_positions','model_loads']}
assert totals['forward_calls']==6431
write(D/'actual-work.json',{'parts':parts,'totals':totals,'actual_generated_tokens_including_uncommitted':6431,'backwards':0,'optimizer_updates':0,
  'copied_state_is_not_new_generation':True,'reused_old_main_responses':208,'reused_old_generated_tokens':19559,'full_training_completed_seeds':[],
  'upstream_weights_downloaded':0,'dependency_installs':0,'model_API_calls':0,'GPU_runs':0})
sources=[
 {'url':'https://learn.microsoft.com/en-us/windows/win32/procthread/process-security-and-access-rights','scope':'standard SYNCHRONIZE and process QUERY_LIMITED_INFORMATION/TERMINATE rights table, web lines36–63',
  'observation':'对本次测试worker申请0x100000/0x1000/0x1并持有句柄；不申请所有权限或终止无关进程。'},
 {'url':'https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-getexitcodeprocess','scope':'parameters and remarks, web lines43–68',
  'observation':'非零返回才读取退出码；259为STILL_ACTIVE，持有同一句柄等待终态并核86。ready文件只定位worker，不代替存活证明。'}]
for row in sources:row.update(status='selected_API_section_read',new_full_paper_credit=0,new_Datawhale_credit=0)
records=sources+[{'source':'research/warehouse-route-queue-v1/run-queue-checks.py','status':'selected_prior_project_harness_inspected',
  'observation':'仅复用本项目实际worker而非venv launcher的查询/等待做法；本轮采用外部TerminateProcess，未声称完整重读旧队列实现。',
  'new_full_paper_credit':0,'new_Datawhale_credit':0},
 {'source':'labs/158-two-counter/RUN_GUIDE.md','status':'original_implementation_and_evidence','observation':'记录逐事务提交、孤立响应保留、前缀重算成本、ID-only迁移和未完成三seed均值null；0新论文/Datawhale信用。',
  'new_full_paper_credit':0,'new_Datawhale_credit':0}]
with (R/'research/reading/two-counter-run-v1.jsonl').open('x',encoding='utf8',newline='\n') as f:
    for row in records:f.write(json.dumps({'date':'2026-10-26',**row},ensure_ascii=False,separators=(',',':'))+'\n')
write(D/'lab-source-lock.json',{'files':[info(f) for f in sorted(L.rglob('*')) if f.is_file()],'old_files':180,'old_docs_modified':['README.md','NEURAL_GUIDE.md']})
write(R/'research/manifests/two-counter-run-v1.json',{'date':'2026-10-26','reused_manifests':['two-counter-core-v1.json','two-counter-data-v1.json','seed-oss-primary-v1.json'],
 'new_selected_API_sections':sources,'new_upstream_snapshot_files':0,'new_full_paper_credit':0,'new_Datawhale_credit':0,
 'lab_lock':info(D/'lab-source-lock.json'),'work':info(D/'actual-work.json'),'original_model_file':info(L/'neural-runs/core-v1/continuous/inference.pt')})
print({'lab_files':len([f for f in L.rglob('*') if f.is_file()]),'work':totals,'backwards':0,'updates':0})
