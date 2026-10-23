from pathlib import Path
import json,hashlib,ast,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-dense-a13b-code-v1';P=R/'.references/hunyuan-dense-a13b-intake-v1'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
progress=read(D/'reading-progress.json');cache=[rec(p) for p in sorted(C.rglob('*')) if p.is_file()];assert len(cache)==38;put(D/'cache-file-index.json',cache)
acq=read(D/'acquisition.json');assert len(acq)==27
for x in acq:assert x['status']==200 and sha(R/x['path'])==x['sha256']
native_notes={'hunyuan_v1_dense/configuration_hunyuan_v1_dense.py':'head_dim默认None而不是缺属性，RoPE校验未调用；公开检查点显式值与类默认分开。','hunyuan_v1_dense/modeling_hunyuan_v1_dense.py':'Q投影可不等于隐藏宽；先RoPE再Q/K独立RMS；DynamicCache逐层；alpha初始化与factor增长分叉；LM只CE。','hunyuan_v1_moe/configuration_hunyuan_v1_moe.py':'num_experts和TopK支持逐层列表；head_dim默认None；不是从类默认恢复原A13B配置。','hunyuan_v1_moe/modeling_hunyuan_v1_moe.py':'共享逐词元计算，TopK权重归一，仅命中专家gather/scatter；没有容量截断/辅助损失接入；padding仍算MLP。'}
ledger=[]
for x in read(D/'local-source-inventory.json'):
 p=R/x['path'];key=p.parent.name+'/'+p.name;source=R/'.venv-dense/Lib/site-packages/transformers/models'/key;assert sha(source)==sha(p)
 ledger.append({**rec(p),'status':'full_text_read' if key in native_notes else 'copied_not_read','actual_lines':[1,x['lines']] if key in native_notes else [],'note':native_notes.get(key,'生成用modular或惰性导入文件未采用/未读；不能因相邻运行文件已读就计全文。'),'new_Datawhale_credit':False})
partials={'modeling_rope_utils.py':([[1,305]],'动态增长/恢复、默认/linear/dynamic函数已读；Yarn开头只到305，未称全框架文件。'),'cache_utils.py':([[910,1031]],'DynamicCache配置建层、导出/从旧tuple恢复全文段，没读全缓存框架。'),'generation/stopping_criteria.py':([[452,498]],'EOS判断只比较最后token是否属于给定集合；Confidence段已读未运行。')}
for name,(ranges,note) in partials.items():
 p=C/'transformers4.57.3'/name;assert sha(p)==sha(R/'.venv-dense/Lib/site-packages/transformers'/name);ledger.append({**rec(p),'status':'partial_text_read','actual_lines':ranges,'note':note,'new_Datawhale_credit':False})
full={
 P/'Hunyuan-A13B/models/configuration_hunyuan.py':(319,'语言配置携带未启用MLA/视觉字段；不是模型已支持全部模态的证据。'),
 P/'Hunyuan-A13B/models/tokenization_hy.py':(298,'127957普通+210特殊，数字列被行序重编；原构造函数可运行；save名与vocab_files_names不同。'),
 P/'Hunyuan-7B/finetune/finetune.py':(328,'真实消息模板后扫描sep/eos设置标签，引用角色标记误监督/截断零目标已复现；只有本地权重入口，未执行train或DeepSpeed/LoRA。'),
 P/'hf-historical/Hunyuan-7B-Instruct-0124/configuration_hunyuan.py':(243,'独立attention_head_dim、融合投影配套、MLA/专家可选字段；首发Dense启用路径与未启用字段分开。'),
 P/'hf-historical/Hunyuan-7B-Instruct-0124/tokenization_hy.py':(296,'前155行前批读过，本批又完整核前155及余141；累积全文，210特殊符号与旧Large209不同。'),
 C/'tencent/Hunyuan-A13B-Instruct/hunyuan.py':(851,'语言包装器沿用容量MoE；logger未定义、旧cache API、分类/Multimodel分支静态读不当已实现多模态能力；仅语言小模型运行。')}
for p,(lines,note) in full.items():assert len(p.read_text(encoding='utf8').splitlines())==lines;ledger.append({**rec(p),'status':'full_text_read','actual_lines':[1,lines],'note':note,'new_Datawhale_credit':False})
maps=read(D/'legacy-mapping.json');reviewed={'a13b-model','a13b-train','0124-train','0124-model'}
for x in maps:
 if x['tag'] in reviewed:
  assert sha(R/x['base'])==x['base_sha256'] and sha(R/x['new'])==x['new_sha256'];ledger.append({**rec(R/x['new']),'status':'mapped_to_previously_read_base_all_changed_blocks_read','base':x['base'],'base_sha256':x['base_sha256'],'new_total_lines':x['new_lines'],'changed_blocks_read':x['changed_blocks'],'new_changed_lines_read':x['new_changed_lines'],'note':{'a13b-model':'10差异块21新行含容量、FP32RoPE、列表首项；另复读门控1–150与MLP406–532。','a13b-train':'14块22新行，包装器保存路径和类名/共享列表改变；公共SFT类依原Large全文映射。','0124-train':'3块仅1新增行，删除未用导入；不把复制版当独立新教材通读。','0124-model':'44块814新行全读，包括1172–1713的541行MLA段；MLA/Flash只静态，发布Dense小路径实际运行。'}[x['tag']],'new_Datawhale_credit':False})
known={sha(R/x['path']):x for x in ledger};data_groups={}
for x in acq:
 p=R/x['path']
 if p.suffix=='.py' and p not in full:
  match=known.get(sha(p))
  if match:ledger.append({**rec(p),'status':'byte_identical_to_read_source','mapped_to':match['path'],'note':'源文件字节相同，仅映射，不新增独立全文信用。','new_Datawhale_credit':False})
  elif p.name=='hunyuan.py':
   base=C/'tencent/Hunyuan-A13B-Instruct/hunyuan.py';assert p.read_text(encoding='utf8').splitlines()==base.read_text(encoding='utf8').splitlines();assert ast.dump(ast.parse(p.read_text(encoding='utf8')))==ast.dump(ast.parse(base.read_text(encoding='utf8')));ledger.append({**rec(p),'status':'all_lines_and_AST_equal_to_read_wrapper','mapped_to':base.relative_to(R).as_posix(),'note':'851行一致，仅终止换行字节不同；不新增独立全文信用。','new_Datawhale_credit':False})
  else:raise AssertionError(p)
 elif p.name in {'tokenizer.json','hy.tiktoken'}:
  data_groups.setdefault(sha(p),[]).append(p.relative_to(R).as_posix());ledger.append({**rec(p),'status':'structured_vocabulary_parsed_and_selected_contracts_executed','note':'数据不是教程正文；8JSON为6+2两个SHA组，6字典一个SHA组；实际构造/编码与缺模块分别记。','new_Datawhale_credit':False})
with (R/'research/reading/hunyuan-dense-a13b-code-files-v1.jsonl').open('x',encoding='utf8',newline='\n') as f:
 for row in ledger:f.write(json.dumps(row,ensure_ascii=False)+'\n')
put(D/'source-review-map.json',{'rows':len(ledger),'full_or_mapped_adopted_language_scope':True,'new_Datawhale_credit':0,'unread_native_modular_and_init':4,'vocabulary_groups':data_groups,'old_report_reread':False,'lookup_limit':'Exact version web pages inaccessible; Context7 unrelated NLLB result not relied on; fixed source identities authoritative'})
oldgroups=read(R/'research/hunyuan-dense-a13b-intake-v1/preservation-check.json')['old_cache']+[{'batch':'hunyuan-dense-a13b-intake-v1'}];total=0
for g in oldgroups:
 rows=read(R/'research'/g['batch']/'cache-file-index.json')
 for x in rows:assert sha(R/x['path'])==x['sha256']
 total+=len(rows)
assert total==1660
for p,n in [('research/expert-cache-lab-v1/lab-file-index.json',72),('research/hunyuan-large-formal-v1/final-source-lock.json',84)]:
 rows=read(R/p);assert len(rows)==n
 for x in rows:assert sha(R/x['path'])==x['sha256']
for batch in ['hunyuan-intake-v1','hunyuan-code-v1','expert-cache-lab-v1','hunyuan-dense-a13b-intake-v1']:
 for x in read(R/'research'/batch/'final-draft-source-lock.json'):assert sha(R/x['path'])==x['sha256']
assert not subprocess.check_output(['git','diff','--name-only','HEAD','--','docs','labs'],cwd=R).strip()
put(D/'preservation-check.json',{'passed':True,'old_cache':oldgroups,'old_cache_files':total,'Lab145_files':72,'latest_formal_source_files':84,'four_prior_draft_source_locks_unchanged':True,'docs_labs_unchanged':True})
counts={k:0 for k in ['root_forward_attempts','root_forward_completed','backward','optimizer_updates','direct_MoE_calls','direct_gate_calls','direct_RoPE_calls']};runs=[]
for name in ['native-check-v1','native-check-v2','native-tail-v1','legacy-check-v1']:
 x=read(D/(name+'.json'));runs.append({'name':name,'counts':x['counts'],'passed':x.get('passed')})
 for k,v in x['counts'].items():counts[k]+=v
boundary=read(D/'rope-boundary-v1.json')
for k in ['root_forward_attempts','root_forward_completed','backward','optimizer_updates']:counts[k]+=boundary[k]
assert counts=={'root_forward_attempts':97,'root_forward_completed':95,'backward':5,'optimizer_updates':0,'direct_MoE_calls':7,'direct_gate_calls':7,'direct_RoPE_calls':6}
assert all(read(D/(n+'.json'))['passed'] for n in ['native-tail-v1','legacy-check-v1','rope-boundary-v1','tokenizer-check-v3','stopping-check','draft-check','preservation-check'])
assert len(read(D/'native-check-v2.json')['checks'])==13 and len(read(D/'native-tail-v1.json')['checks'])==2
put(D/'execution-summary.json',{'passed_bounded_contracts':True,'counts_including_failed_runs':counts,'runs':runs,'native_contract_groups':15,'legacy_contract_groups':6,'RoPE_boundary_model_cases':2,'tokenizer_final_groups':6,'tokenizer_constructor_attempts_all_runs':10,'tokenizer_constructor_completed_all_runs':9,'tokenizer_v2_count_correction':'v2 original constructor succeeded before incorrect expected-error assertion; recorded constructed2 but actual3. Raw file retained. Totals2+3+4=9.','EOS_fixed_sequences':36,'EOS_config_snapshots':14,'direct_calls_do_not_include_nested_calls_in_root_forward':True,'source_data_execution':'Modern SFTDataset.encode_data called; DataCollator definition compiled but __call__ not exercised; no training program executed','native_failure_resolution':'v1 bit-equality was too strict, v2 measured MoE5.96e-8/2.235e-8; v2 Top1 gradient threshold failure retained, separate finite perturbation confirms unchanged outputs and reports2.3357e-8 residual. Earlier13passed groups plus2tail checks form final15groups.','tokenizer_failures':'v1 lacked tiktoken in resolution env; existing asr env used. v2 copied an expected Large failure that does not apply. v3 pristine constructors pass without patch.','parameter_counts':{'native_Dense':14744,'native_MoE':42584,'legacy_A13B':56768,'historical_0124_Dense':19648},'pretrained_weights':False,'model_generation_calls':0,'training_steps':0,'GPU':False,'new_dependencies':0,'new_agents':0,'fees':0,'scratch_preserved_not_published':True})
put(R/'research/manifests/hunyuan-dense-a13b-code-v1.json',{'date':'2026-10-24','parent_commit':read(D/'start.json')['parent_commit'],'public_downloads':acq,'local_source_inventory':read(D/'local-source-inventory.json'),'cache_index':rec(D/'cache-file-index.json'),'cache_files':len(cache),'primary_code_reading_ledger':'research/reading/hunyuan-dense-a13b-code-files-v1.jsonl','previous_pins':'research/manifests/hunyuan-dense-a13b-intake-v1.json','upstream_snapshots_committed':False,'weights_downloaded':False})
print({'passed':True,'cache_files':len(cache),'ledger_rows':len(ledger),'counts':counts,'old_cache_unchanged':total})
