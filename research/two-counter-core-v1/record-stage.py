from pathlib import Path
import collections,hashlib,json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter';sys.path.insert(0,str(L))
from counter_io import write_json
def read(p):return json.loads(p.read_text(encoding='utf8'))
def info(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
mechanisms=read(D/'mechanisms-v1.json');recovery=read(D/'recovery-check.json');outputs=read(D/'neural-output-check.json');portable=read(D/'portable-check.json');replay=read(D/'probability-replay.json')
pieces=[{'name':'mechanisms','forwards':mechanisms['model_forward_calls'],'positions':mechanisms['input_token_positions'],'backwards':mechanisms['backward_calls'],'updates':0},
 {'name':'continuous_and_split_training','forwards':recovery['two_run_work']['forward_calls'],'positions':recovery['two_run_work']['input_token_positions'],'backwards':96,'updates':24},
 {'name':'13_neural_conditions','forwards':outputs['actual_forward_calls'],'positions':outputs['actual_input_token_positions'],'backwards':0,'updates':0},
 {'name':'outside_original_and_renamed','forwards':portable['model_work']['forward_calls'],'positions':portable['model_work']['input_token_positions'],'backwards':0,'updates':0},
 {'name':'outside_CLI','forwards':portable['cli_work']['forward_calls'],'positions':portable['cli_work']['input_token_positions'],'backwards':0,'updates':0},
 {'name':'probability_replay','forwards':replay['model_work']['forward_calls'],'positions':replay['model_work']['input_token_positions'],'backwards':0,'updates':0}]
ledger={'parts':pieces,'model_forward_calls':sum(p['forwards'] for p in pieces),'model_input_token_positions':sum(p['positions'] for p in pieces),'backward_calls':sum(p['backwards'] for p in pieces),
 'pure_tensor_backward_calls':1,'optimizer_updates':24,'single_model_max_updates':12,'full_training_completed_seeds':[],
 'generation_scope':'13-condition batch=19559; outside original/renamed=39118; outside CLI=1640. Mechanism and validation generations are separate; no fabricated stage-wide token total.',
 'new_upstream_weights':0,'dependency_installs':0,'model_API_calls':0,'GPU_runs':0}
assert (ledger['model_forward_calls'],ledger['model_input_token_positions'],ledger['backward_calls'])==(68575,131156,103)
write_json(D/'actual-work.json',ledger)
cache=R/'.references/two-counter-core-v1'
sources=[
 {**info(cache/'context7-0.json'),'url':'https://github.com/pytorch/pytorch/tree/v2.9.1','status':'returned_excerpts_not_adopted','observation':'首个CE查询返回NLL benchmark和functorch遮罩例子，未用作cross_entropy参数定义，另核官方API及安装函数。'},
 {**info(cache/'context7-1.json'),'url':'https://github.com/pytorch/pytorch/blob/v2.9.1/docs/source/notes/serialization.rst','status':'returned_API_excerpts_read','observation':'仅返回的weights_only限制、model/optimizer state_dict片段；不声称整页/安全文档通读。保存tensor/primitive完整状态，外部包只给推理参数。'},
 {**info(cache/'cross-entropy-source.txt'),'url':'https://github.com/pytorch/pytorch/blob/v2.9.1/torch/nn/functional.py','status':'selected_function_read','line_ranges':[[3375,3467]],'observation':'安装torch2.9.1来自既有.venv-dense包路径；仅cross_entropy函数。ignore_index针对类索引，sum先求和，再除全局有效token，不按微批各自平均。'}]
for s in sources:s.update(new_full_paper_credit=0,new_Datawhale_credit=0)
rows=sources+[{'source':'https://docs.pytorch.org/docs/2.9/generated/torch.nn.functional.cross_entropy.html','status':'selected_API_section_read','scope':'signature, parameters, shape and examples, web lines68–119',
 'observation':'官方2.9页面与安装2.9.1函数核对ignore_index/reduction，非全站阅读。','new_full_paper_credit':0,'new_Datawhale_credit':0},
 {'source':'labs/157-warehouse-route/neural_state.py','source_lock':info(R/'labs/157-warehouse-route/neural_state.py'),'status':'reused_project_helper_read',
 'observation':'复用项目原子状态/摘要与Win5/32/33有界重命名重试，新增Lab158适配，不新增外部阅读信用。','new_full_paper_credit':0,'new_Datawhale_credit':0}]
with (R/'research/reading/two-counter-core-v1.jsonl').open('x',encoding='utf8',newline='\n') as f:
    for row in rows:f.write(json.dumps({'date':'2026-10-26',**row},ensure_ascii=False,separators=(',',':'))+'\n')
write_json(D/'lab-source-lock.json',{'files':[info(p) for p in sorted(L.rglob('*')) if p.is_file()],'old_data_stage_files':102,'old_modified_files':['labs/158-two-counter/README.md']})
write_json(R/'research/manifests/two-counter-core-v1.json',{'date':'2026-10-26','reused_manifests':['seed-oss-primary-v1.json','two-counter-data-v1.json'],'sources':sources,
 'official_API_page':'https://docs.pytorch.org/docs/2.9/generated/torch.nn.functional.cross_entropy.html','new_full_paper_credit':0,'new_Datawhale_credit':0,'upstream_snapshots_committed':False,
 'lab_lock':info(D/'lab-source-lock.json'),'actual_work':info(D/'actual-work.json')})
print({'lab_files':len([p for p in L.rglob('*') if p.is_file()]),'forward_calls':68575,'backwards':103,'optimizer_updates':24,'new_full_paper_credit':0})
