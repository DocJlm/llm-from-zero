from pathlib import Path
import ast,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert parent=='8c2d43019dfca1f79751342e29fe6a5f1e38727d'
legacy=read(D/'legacy-check.json');native=read(D/'native-check.json');stress=read(D/'cache-stress.json')
for name,data in [('check-legacy.py',legacy),('check-native.py',native),('check-cache-stress.py',stress)]:
 assert sha(D/name)==data['script_sha256'],name
assert len(legacy['numeric_cases'])==18 and sum(r['resume_split']>0 for r in legacy['numeric_cases'])==16
assert legacy['calls']=={'lightning':54,'eager':1,'decoder_with_spy_backend':1,'moe':1}
assert legacy['decoder_flash_spy_masks'][0] is None and legacy['decoder_flash_spy_masks'][1] is not None
assert native['counts']=={'model_entered':30,'model_completed':28,'backwards':1,'optimizer_steps':0}
assert stress['calls']=={'entered':5,'completed':5}
assert all(x['explicit']['result']['allclose'] for x in native['cases'])
assert [x['automatic']['outcome'] for x in native['cases']]==['exception','exception','returned','returned']
assert native['reordering']=={'linear_matches_expected':False,'linear_unchanged':True,'softmax_matches_expected':True}
assert native['reset']=={'linear_state_still_present':True,'softmax_length_after_reset':0}
assert native['training_backward']['finite_gradient_tensors']==75 and native['training_backward']['nonzero_gradient_tensors']==75
assert stress['automatic_suffix_max_abs_error']>1e-4 and stress['explicit_suffix_max_abs_error']<3e-5
assert stress['reordered_cache_suffix_max_abs_error']>1e-4
for p in D.glob('*.py'):ast.parse(p.read_text(encoding='utf8'))
assert not subprocess.check_output(['git','diff','--name-only','--','docs','labs','tests'],cwd=R).strip()
old_cache=read(R/'research/minimax01-primary-v1/cache-file-index.json')
for x in old_cache:assert sha(R/x['path'])==x['sha256']
manifest_path=R/'research/manifests/minimax01-code-v1.json';m=read(manifest_path)
assert m['file_records']==14
for x in m['read_sources']:
 p=R/x['source_path'];assert sha(p)==x['source_sha256']
 total=len(p.read_text(encoding='utf8').splitlines());assert total==x['total_lines']
 assert all(1<=a<=b<=total for a,b in x['new_read_ranges'])
 if x['status']=='full_text_read':assert x['new_read_ranges']==[[1,total]]
for x in m['new_acquisitions']['sources']:
 assert x['status']==200 and sha(R/x['path'])==x['sha256']
 x['read_scope']='revision_and_metadata_only' if x['path'].endswith('meta.json') else ('duplicate_template_values_read_and_mapped' if 'tokenizer_config' in x['path'] else 'full_122_line_config_read_and_loaded')
content=read(D/'content-checks.json');assert content['passed'] and content['local_file_links']==22
for x in content['rows']:assert sha(R/x['path'])==x['sha256']
cache_root=R/'.references/minimax01-code-v1'
assert subprocess.check_output(['git','check-ignore',str(cache_root/'hf-native-config.json')],cwd=R).strip()
cache=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(cache_root.rglob('*')) if p.is_file()]
resource={'kind':'arithmetic_estimate_not_measured_memory','sequence_batch':1,'linear_layers':70,'linear_heads':64,'key_dim':128,'value_dim':128,'linear_state_bytes_per_element':4,
 'linear_state_bytes':70*64*128*128*4,'softmax_layers':10,'KV_heads':8,'KV_dim':128,'KV_bytes_per_element':2,
 'KV_bytes_at_1048576_tokens':2*10*8*128*2**20*2,'KV_bytes_at_4194304_tokens':2*10*8*128*2**22*2,'weight_bytes_at_reported_456B_BF16':456_000_000_000*2,
 'excluded':'weights except separately listed payload, activations, allocator, communication, quantization metadata, vision, and beam/batch duplication'}
assert resource['linear_state_bytes']==280*2**20 and resource['KV_bytes_at_1048576_tokens']==40*2**30
accept={'date':'2026-10-23','parent_commit':parent,'goal_status':'active','previous_goal_turn':'progress',
 'scope':'Bounded historical and native text-code reading, original reference comparisons, actual tiny native model checks and two research manuscripts; not family/formal/full-edition acceptance',
 'file_read_records':14,'cumulative_legacy_text_model_lines':1701,'native_model_full_read_lines':889,'new_Datawhale_credit':0,'new_paper_full_read_credit':0,'new_images_viewed':0,
 'fixed_revisions':m['fixed_revisions'],'new_source_acquisitions':3,'legacy_numeric_cases':18,'legacy_prefix_resume_cases':16,'legacy_linear_entry_calls':54,'legacy_MoE_reference_tokens':6,
 'legacy_execution_scope':legacy['scope'],'native_model_instances':2,'native_parameters_each':22492,'native_full_model_entries':35,'native_full_model_completions':33,
 'native_forward_exceptions':2,'generation_calls_returned':3,'backwards':1,'finite_nonzero_gradient_tensors':75,'optimizer_updates':0,
 'native_real_release_config_loads':2,'first_script_config_validation_failure_before_model':True,
 'native_checked_lengths':[9,255,256,257],'explicit_caller_mask_position_matches_full':True,'default_cache_path_fully_passed':False,
 'known_limits':['legacy cached mask ignored','legacy training/do_eval returns None','legacy ordinary eager reshape incompatible projected width; not default decoder selection','legacy Decoder mask keyword lost before Flash backend','legacy linear-state cache reorder wrong axis','native default cache length reads empty layer0 slot','native multi-token automatic continuation mask failure','native single-token default position error exposed by synthetic amplified q/k','native inherited reorder/reset omit linear state','native batch repeat/select tail slot IndexError','native crop explicitly unsupported','native full-head RoPE differs from legacy rotary_dim64 consumption; weight conversion not assessed'],
 'native_execution_scope':native['scope'],'stress_scope':stress['scope'],'new_packages':[{'name':'einops','version':'0.8.1','location':'.references/minimax01-code-v1/runtime-deps','old_environment_modified':False}],
 'new_tokenizer_or_processor_calls':0,'production_weights_downloaded':False,'GPU_calls':0,'cloud_fees':0,'new_agents':0,
 'content_checks':content,'resource_estimate':'research/minimax01-code-v1/resource-estimates.json','original_source_cache_files_unchanged':251,
 'formal_content_unchanged':294,'navigation_unchanged':7,'site_build':False,'browser_acceptance':False,'public_release':False,'full_edition_acceptance':False,
 'all_started_tool_processes_observed_terminal':True,'live_browser_preview_or_agent_created':False,
 'pending':['VL processor/image/model/vision adopted source paths and real shape checks','MR-NIAH real data and response adapter','complete original Lab136 CPU-to-multiGPU training/resource design and package','formal model/paper/lab UI integration and browser checks','M1/CISPO through later families and multimodal, all remaining full-book scope']}
writes={manifest_path:pack(m),D/'cache-file-index.json':pack(cache),D/'resource-estimates.json':pack(resource),R/'research/minimax01-code-acceptance-v1.json':pack(accept)}
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note='''

> **最新续作定位（MiniMax文本缓存与生成）**：2026-10-23，Goal active，父8c2d4301。旧Text补357—1701累计全读，原生Transformers模型889行与配置全读；14范围账含4重复/差异映射、2依赖局部。模型候选和代码伴读各8节6答案/22本地引用，正式仍294+7。详research/reading/minimax01-code-v1.md与minimax01-code-acceptance-v1.json。
>
> **版本与执行**：旧Text a7351bf2/VL308b7993；原生360d22e2及-hf配置f7ce0136。旧版18数值场景/16前缀、54线性入口、6词MoE参考及遮罩参数记录器；不是完整旧模型/Flash内核。原生两个22492参数7线性+1softmax模型35入口33完成，3 generate返回；1反向75有限非零梯度/0优化器。独立target新增einops0.8.1一包，0GPU/费用/新代理/分词图像运行。
>
> **必须保留的边界**：旧版缓存忽略新段mask、训练/do_eval返回None、Decoder mask参数丢失、线性cache reorder越界；普通eager投影reshape问题并非默认Flash路径。原生默认长度读空layer0，多词续算2报错；显式位置/mask四组一致。单词错位置被放大诊断证实；reorder/reset遗漏线性状态，batch repeat/select尾槽越界，crop明确不支持。generate返回不抵消边界。原生实际全128维RoPE与旧rotary_dim64不同，转换权重语义未评。
>
> **直接下一步**：读VL图像/处理器/模型视觉合并与采用编码器链路，核MR-NIAH真实数据/响应适配，完成Lab136训练/资源设计、包、交互与正式集成。M1/CISPO至后续全部版本、多模态、其他家族、Datawhale和全书范围继续；B音频确认沿用。
>
> **收尾**：251旧缓存/4采用原生文件SHA未变，新增来源3项HTTP200；所有命令终态，无浏览器/预览/代理待poll。维护首LF、历史12558B尾、日志前缀、非MiniMax对象；持续私有commit/push，首版验收前不公开/启Pages/标complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();n=old.index(b'\n')+1;add=note.replace('\n','\r\n').encode();writes[p]=old[:n]+add+old[n:]
assert hashlib.sha256(writes[p][-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
p=R/'research/implementation-log.md';old=p.read_bytes()
note='''

## 2026-10-23 MiniMax文本源码、缓存与生成核查

父8c2d4301。旧版Text补完至1701，原生固定360d22e2模型889行/配置131行，14范围记录含4重复映射/2依赖局部，0新Datawhale信用。新增-hf固定f7ce0136元数据/配置/模板三项200；VL视觉处理链未冒称读完。模型候选/代码伴读各8节6答案、22本地引用检查；未改正式docs/labs/tests，仍294+7。

旧AST18数值场景16续算、54线性入口、6词MoE独立参考；Flash底层仅参数记录器，非GPU数值。保留缓存mask忽略/训练返回None/参数丢失/重排错误。原生2×22492参数模型35入口33完成，3 generate返回，1反向75有限非零梯度、0更新。多词自动缓存2失败，显式位置/mask四组一致；放大Q/K诊断位置0应8和批重排遗漏。reset残留线性、repeat/select越界、crop不支持均记录。真实配置两次加载（一次首跑小配置整数0类型错误在模型前），全头RoPE与旧部分旋转差异不推断权重语义。

只新增einops0.8.1单包ignored target，旧环境不变。0权重/分词图像/GPU/费用/新代理。251旧缓存与4采用原生文件不变，全部命令终态，无预览浏览器待poll。下一VL处理链/MR-NIAH适配、完整Lab136及正式集成，再全家族与整书范围；B音频沿确认。维护历史保护并持续私有备份，Goal active。详reading/minimax01-code-v1.md与minimax01-code-acceptance-v1.json。
'''
writes[p]=old+note.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();n=old.index(b'\n')+1
add='\r\n> 2026-10-23续更：MiniMax旧Text源码累计1701行/原生模型889行、14范围账和两个8节6答案候选完成本批；真实小模型35入口33完成/1反向，缓存失败与显式诊断分开保留。正式仍294+7。下一VL处理链、MR-NIAH适配、完整Lab136/正式验收；所有家族、多模态、Datawhale与整书范围保留。详reading/minimax01-code-v1.md。\r\n'.encode();writes[p]=old[:n]+add+old[n:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n'
start=s.rfind('{',0,s.index('"family": "MiniMax"'));obj,length=json.JSONDecoder().raw_decode(s[start:]);end=start+length
entry=obj['entries'][0];assert entry['name']=='MiniMax-01 Text and VL'
entry['text_code_followup']={'manifest':'manifests/minimax01-code-v1.json','reading':'reading/minimax01-code-v1.md','acceptance':'minimax01-code-acceptance-v1.json','model_candidate':'research/minimax01-code-v1/model-candidate.md','code_study':'research/minimax01-code-v1/code-study.md','state':'bounded_text_code_and_CPU_checks_done_known_cache_limits_preserved_VL_and_complete_lab_formal_pending'}
entry['state']='report_text_and_text_code_bounded_CPU_checks_done_VL_processing_complete_lab_and_formal_pending'
entry['execution']='Prior:2 Fraction runs and bounded MR-NIAH scorer. Current:legacy18 numeric cases/54 linear entries;native2 tiny models35 entries33 completed/1 backward75 finite nonzero gradients/0 optimizer;known cache failures preserved;no GPU/weights/tokenizer/vision.'
entry['pending']='VL adopted processor/image/model/vision paths;MR-NIAH response adapter/data;complete Lab136 design/package and formal integration;native weight conversion semantics unresolved.'
obj['state']='MiniMax01_report_text_code_bounded_CPU_done_VL_complete_lab_formal_and_rest_of_family_pending'
obj['reading_records']+=['reading/minimax01-code-v1.md','reading/minimax01-code-files-v1.jsonl']
obj['next']='VL图像处理器/处理器/模型合并与采用视觉编码器，MR-NIAH真实响应适配，完整Lab136训练/资源/包与正式集成；M1/CISPO至各现代版本、多模态及全部家族范围保留。文本缓存发现不扩张成无关后端全面审计。'
obj['last_checked']='2026-10-23'
encoded=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();replacement=encoded[0]+''.join(nl+'    '+line for line in encoded[1:]);new=s[:start]+replacement+s[end:]
assert new[:start]==s[:start] and new[start+len(replacement):]==s[end:];json.loads(new);writes[p]=new.encode()
preservation={'HANDOFF_first_lf_insertion':True,'HANDOFF_tail_bytes':12558,'HANDOFF_tail_sha256':hashlib.sha256(writes[R/'HANDOFF.md'][-12558:]).hexdigest(),'implementation_log_prefix_preserved':writes[R/'research/implementation-log.md'].startswith((D/'before/research/implementation-log.md').read_bytes()),'non_MiniMax_inbox_prefix_suffix_preserved':True,'source_cache_unchanged':len(old_cache),'formal_docs_labs_tests_unchanged':True}
writes[D/'maintenance-preservation.json']=pack(preservation)
for p,b in writes.items():p.write_bytes(b)
print(json.dumps({'reading_records':14,'model_entries':35,'model_completed':33,'backwards':1,'new_cache_files':len(cache),'formal':294,'goal':'active'}))
