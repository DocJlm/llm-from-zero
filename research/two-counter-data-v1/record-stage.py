from pathlib import Path
import datetime,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter'
def info(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def write(p,obj):
    with p.open('x',encoding='utf8',newline='\n') as f:f.write(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
records=[
 {'date':'2026-10-26','source':'research/manifests/seed-oss-primary-v1.json','status':'reused_prior_reading_no_new_external_reading','observation':'采用显式head_dim、软预算提示/独立生成上限、0预算预填和逐token计数边界；本轮原创数据与程序，不额外记来源全文信用。'},
 {'date':'2026-10-26','source':'labs/158-two-counter/AMENDMENTS_01.md','status':'original_implementation_contract','observation':'明确U与H不同总量上限、F强制不带logprob、片段保留和组合OOD长度混杂；发现并修复响应policy自证问题。'},
 {'date':'2026-10-26','source':'research/two-counter-data-v1/data-audit-v2.json','status':'executed_original_data_audit','observation':'2816任务独立表评分/参考轨迹、11264负对照、16干预对和24文件重建；40诊断为子集。无模型成绩。'},
 {'date':'2026-10-26','source':'research/two-counter-data-v1/portable-check-v2.json','status':'executed_original_portability_audit','observation':'6成员评分包，13条件原ID/改ID完整结果一致，另16篡改policy拒绝；无生成器/控制器/模型，标准库项目外运行。'}]
for row in records:
    row.update(new_full_paper_credit=0,new_Datawhale_credit=0,source_lock=info(R/row['source']))
p=R/'research/reading/two-counter-data-v1.jsonl'
with p.open('x',encoding='utf8',newline='\n') as f:
    for row in records:f.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n')
write(D/'lab-source-lock.json',{'files':[info(p) for p in sorted(L.rglob('*')) if p.is_file()],'actual_model_forward_calls':0})
write(R/'research/manifests/two-counter-data-v1.json',{'date':'2026-10-26','reused_manifests':['seed-oss-primary-v1.json'],'new_external_sources':[],
 'new_full_paper_credit':0,'new_Datawhale_credit':0,'original_lab':'labs/158-two-counter','lab_lock':info(D/'lab-source-lock.json'),
 'original_protocol_preserved':info(R/'research/seed-oss-primary-v1/experiment-design.md'),'adoption_records':records,'upstream_snapshots_committed':False,'neural_calls':0})
print({'lab_files':len([p for p in L.rglob('*') if p.is_file()]),'new_reading_credit':0,'neural_calls':0})
