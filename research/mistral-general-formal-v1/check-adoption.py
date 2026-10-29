from pathlib import Path
import hashlib,json,math
D=Path(__file__).resolve().parent;R=D.parents[1]
def read(rel):return json.loads((R/rel).read_bytes())
def rec(rel):
 b=(R/rel).read_bytes();return dict(path=rel,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def text(rel):return (R/rel).read_text('utf8')
model=text('docs/zh-cn/models/mistral-general-models.md');paper=text('docs/zh-cn/papers/mistral-general.md');lab=text('docs/zh-cn/labs/revision-ledger.md')
metrics=read('labs/162-revision-ledger/reference-run/metrics.json');checks=[]
names={'replay':'完整回放','last_arrival':'最后到达SET','ignore_cancel':'忽略撤销','right_value_last_reference':'正确值＋最后引用'}
for rule,name in names.items():
 row=next(x for x in metrics['rows'] if x['group']=='all' and x['rule']==rule)
 group=next(x for x in metrics['four_view_groups'] if x['split']=='all' and x['rule']==rule)
 line=f"| {name} | {row['value_correct']} | {row['exact']} | {group['all_four_exact']} | {group['all_four_predictions_identical']} |"
 assert line in lab,line
checks.append({'name':'four_rule_rows_from_complete_saved_metrics','rows':4,'passed':True})
for view,info in metrics['input_lengths'].items():assert f"{info['min']}–{info['max']}" in lab
invalid=32768-next(x for x in metrics['rows'] if x['group']=='all' and x['rule']=='right_value_last_reference')['format_valid'];assert invalid==2048 and '2048个格式关系错误' in lab
checks.append({'name':'four_length_ranges_and_invalid_unknown_relationships','passed':True})
params=read('research/mistral-general-adopted-v1/parameter-accounting.json')
small=next(x for x in params if x['model']=='Mistral-Small-4-119B-2603')
for field in ['total','active_body_per_token','active_with_both_IO_banks']:assert str(small[field]) in model
draft=next(x for x in read('research/mistral-general-backends-v1/cpu-checks-v1.json')['checks'] if x['name']=='three_draft_geometry_accounts')['rows']
for row in draft:
 assert str(row['additional_parameters_excluding_shared_IO']) in model
 assert str(row['KV_elements_per_token_all_draft_layers']) in model
assert str(draft[0]['fusion_2H_to_H']) in paper
checks.append({'name':'adopted_parameter_and_draft_rows','passed':True,'draft_rows':3})
ffn=3*128*128;dense=3*128*384;library=ffn*9+128*8;active=ffn*3+128*8
assert (dense,library,active)==(147456,443392,148480)
for n in [dense,library,active]:assert str(n) in paper and str(n) in lab
gqa=4*128*1024*4;mla=4*48*1024*4;assert gqa/2**20==2 and mla/2**20==.75 and 1-mla/gqa==.625
router=10*30/59+2;assert abs(router-7.0847)<.0001
amplitude=1+.1*math.log(64);assert abs(amplitude**2-2.0047)<.0001
reduction=100*(2.11-1.29)/2.11;assert abs(reduction-38.86)<.01
checks.append({'name':'new_published_hand_calculations','passed':True,'dense':dense,'library':library,'active':active,'GQA_MiB':gqa/2**20,'MLA_MiB':mla/2**20,'KV_reduction':1-mla/gqa,'routed_plus_shared':router,'yarn_amplitude_square':amplitude**2,'repetition_percent_reduction':reduction})
assert '0.19496949473302969' in paper and '0.08838834764831845' in paper and '2.205828' in paper
assert '不能据此断言预训练结果必然不同' in paper and '训练入口尚未实现' in lab
assert '集合无条目' in model and '不补写专家数量' in model
checks.append({'name':'adoption_boundaries_retained','passed':True})
references=[
 'research/reading/mistral-general-primary-v1.md','research/mistral-general-primary-v1/text-observations.json','research/mistral-general-primary-v1/version-matrix.json','research/mistral-general-primary-v1/image-observations.json',
 'research/reading/mistral-general-adopted-v1-phase1.md','research/mistral-general-adopted-v1/interpretation.md','research/mistral-general-adopted-v1/parameter-accounting.json','research/mistral-general-adopted-v1/figure-observations.json','research/mistral-general-adopted-v1/cpu-checks-v1.json',
 'research/reading/mistral-general-backends-v1.md','research/mistral-general-backends-v1/interpretation.md','research/mistral-general-backends-v1/cpu-checks-v1.json','research/mistral-general-backends-v1/protocol-checks-v1.json',
 'labs/162-revision-ledger/DESIGN.md','labs/162-revision-ledger/reference-run/metrics.json','research/revision-ledger-cpu-v1/package-check.json','research/revision-ledger-cpu-v1/controls-check.json',
]
result={'passed':True,'checks':checks,'reused_evidence':[rec(p) for p in references],'new_paper_or_Datawhale_or_upstream_code_read_credit':0,'new_model_forwards':0,'new_training_steps':0,'scope':'Checks adoption into the new prose; does not rerun or expand the earlier source/mechanism acceptance.'}
with (D/'adoption-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'groups':len(checks),'reused_evidence':len(references),'new_reading_credit':0}))
