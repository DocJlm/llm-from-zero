from pathlib import Path
import ast,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='94da8880cc6190e3a9cf6c5fa946b227d1d617c8'
processor=read(D/'processor-check.json');geo=read(D/'geometry-check.json');visual=read(D/'visual-chain.json');content=read(D/'content-checks.json')
for script,data in [('check-processor.py',processor),('check-geometry.py',geo),('check-visual-chain.py',visual)]:assert sha(D/script)==data['script_sha256']
assert len(geo['geometry_cases'])==geo['unique_sizes']==41
assert len({(x['width'],x['height']) for x in geo['geometry_cases']})==41
assert all(x['all_feature_values_match'] for x in geo['geometry_cases']) and len(geo['merge_cases'])==3
assert [x['placeholder_count'] for x in processor['cases']]==[1176,1752,1776,4080,4104,11016,11088]
assert [x['tiles_including_thumbnail'] for x in processor['cases']]==[2,3,3,10,10,19,19]
assert processor['token_checks']['fast']['ids']==processor['token_checks']['slow']['ids']
assert [x['outcome'] for x in processor['diagnostics']]==['exception','exception','returned']
assert visual['counts']=={'vision_entries':9,'vision_completed':8,'reference_attention_segments':29,'VL_method_entries':4,'language_capture_calls':3}
assert visual['expanded_vs_legacy_valid_embedding_error']==0 and visual['extra_image_silently_unused_in_expanded_route']
assert visual['packed_lengths']==[1176,1752] and visual['full_model_forwards']==0
assert content['passed'] and content['local_file_links']==19
for row in content['rows']:assert sha(R/row['path'])==row['sha256']
for p in D.glob('*.py'):ast.parse(p.read_text(encoding='utf8'))
assert not subprocess.check_output(['git','diff','--name-only','--','docs','labs','tests'],cwd=R).strip()
oldcache=read(R/'research/minimax01-primary-v1/cache-file-index.json')
for x in oldcache:assert sha(R/x['path'])==x['sha256']
m=read(R/'research/manifests/minimax01-vision-v1.json');assert m['file_records']==15
for x in m['sources']:
 p=R/x['source_path'];assert sha(p)==x['sha256']
 assert all(1<=a<=b<=x['total_lines'] for a,b in x['read_ranges'])
 if x['status']=='full_text_read':assert x['read_ranges']==[[1,x['total_lines']]]
cfg=read(R/'.references/minimax01-primary-v1/hf-vl/config.json');pcfg=read(R/'.references/minimax01-primary-v1/hf-vl/preprocessor_config.json')
assert cfg['image_grid_pinpoints']==pcfg['image_grid_pinpoints'] and len(cfg['image_grid_pinpoints'])==28
assert max(w*h//336**2 for w,h in cfg['image_grid_pinpoints'])==18
clip=next(x for x in m['sources'] if x['source_path'].endswith('/modeling_clip.py'));assert sum(b-a+1 for a,b in clip['read_ranges'])==850
for x in m['payload_acquisition']['sources']:
 assert sha(R/x['path'])==x['sha256']
 if 'status' in x:assert x['status']==200
cache_root=R/'.references/minimax01-vision-v1'
assert subprocess.check_output(['git','check-ignore',str(cache_root/'tokenizer/tokenizer.json')],cwd=R).strip()
cache=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(cache_root.rglob('*')) if p.is_file()]
accept={'date':'2026-10-23','parent_commit':parent,'goal_status':'active','previous_goal_turn':'progress',
 'scope':'Fixed VL source adopted paths, actual CPU processor/tokenizer, independent coordinate/merge references and visual-chain diagnostic with explicit CPU attention substitute plus capture-only language endpoint; not full VL or formal edition acceptance',
 'fixed_VL_revision':m['fixed_VL_revision'],'new_source_records':15,'full_VL_core_files_lines':[616,355,985],'CLIP_read_lines':850,'CLIP_total_lines':1922,
 'new_payload_downloads':4,'copied_read_config':1,'new_weights_downloaded':False,'new_Datawhale_credit':0,'new_paper_full_read_credit':0,'new_manual_image_reviews':0,
 'geometry_unique_sizes':41,'all_packed_coordinate_values_match':True,'merge_reference_cases':3,'real_processor_calls':13,'real_processor_returns':11,'real_processor_exceptions':2,
 'real_processor_calls_breakdown':{'single_image_size_cases':7,'multi_image_batch':1,'processor_contract_diagnostics':3,'visual_chain_cases':2},'extra_direct_image_processor_calls':1,
 'tokenizer_loads':3,'tokenizer_template_calls':1,'tokenizer_symbol_encode_cases':10,'additional_direct_tokenizer_batch_calls':1,
 'vision_AST_module_instances':1,'vision_parameters':9892,'projector_parameters':264,'capture_only_embedding_parameters':2400312,
 'vision_entries':9,'vision_completions':8,'CPU_reference_attention_segments':29,'VL_forward_method_entries':4,'capture_only_language_calls':3,
 'original_FlashAttention_execution':False,'full_VL_or_language_model_execution':False,'backwards':0,'optimizer_updates':0,'GPU_calls':0,'cloud_fees':0,'new_dependencies':0,'new_agents':0,
 'new_tokenizer_or_processor_execution':True,'known_limits':['image-only processor None text indexing error','too many image markers IndexError','extra image can survive processing and be unused by expanded masked_scatter','full visual feature strategy retains CLS incompatible with576 grid packing','generation preparation len(None) error','original Flash backend not available; CPU segmented SDPA used only as explicit diagnostic substitute'],
 'source_cache_files_unchanged':251,'runtime_versions':m['runtime_versions'],'content_checks':content,'new_candidate_version':'research/minimax01-vision-v1/model-candidate.md','previous_candidate_unchanged':True,
 'formal_content_unchanged':294,'navigation_unchanged':7,'site_build':False,'browser_acceptance':False,'public_release':False,'full_edition_acceptance':False,
 'all_execution_sessions_observed_terminal':True,'live_browser_preview_or_agent_created':False,
 'pending':['MR-NIAH real data/response adaptation adopted scope','complete Lab136 CPU to multiGPU training/resource design and portable package','formal MiniMax01 model/paper/lab pages and interactive acceptance','later MiniMax versions/multimodal, all remaining families/Datawhale/full-book scope'],
 'optional_unexecuted_deployment_scope':['original GPU Flash backend','production VL weights/full language model','native text weight conversion semantic equivalence']}
writes={D/'cache-file-index.json':pack(cache),R/'research/minimax01-vision-acceptance-v1.json':pack(accept)}
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note='''

> **最新续作定位（MiniMax‑VL视觉链路）**：2026-10-23，Goal active，父94da8880。固定308b7993的图像616/处理器355/模型985行全读，CLIP采用850/1922行；15范围账，不冒充整个CLIP或词表通读。新视觉伴读/更新模型候选各8节6答案、19本地引用，正式仍294+7。详research/reading/minimax01-vision-v1.md与minimax01-vision-acceptance-v1.json。
>
> **实际证据**：41尺寸全特征坐标排列/3合并参考一致；真实处理器13调用11返回2诊断异常，另1直接图像处理；真实分词器3加载/1模板。7实际图像尺寸占位1176/1752/1776/4080/4104/11016/11088，最多18局部+1缩略图。新tokenizer载荷4下载/1旧配置副本，0权重/新依赖/代理/费用。
>
> **视觉执行边界**：9892参数AST小视觉模块9入口8完成，缺原Flash时确报错；之后用明示的CPU分段SDPA参考（29段），不是原GPU后端。真实VL forward方法4次，264参数投影，语言端仅捕获（3次、2400312参数随机查表）；0完整VL/LM/反向/更新/GPU。先展开/后合并有效嵌入误差0。
>
> **保留失败**：图片only报text[0]错、多标记少图片越界；多图片少标记可静默忽略额外特征。full策略含CLS不符576打包；prepare cache=None触发len(None)。快慢分词器在完整载荷下5标记一致，不把附属added_tokens旧式字符串单独当实际编码错误。
>
> **直接下一步**：核MR-NIAH真实数据与响应适配采用范围，制作完整原创Lab136训练/资源设计、便携包及正式MiniMax01模型/带读/交互验收。原GPU和完整权重未跑，不默认产生费用；M1/CISPO至后续全部版本、多模态/其他家族/Datawhale/整书范围继续，B音频沿确认。
>
> **收尾**：251旧缓存SHA未改；所有执行命令终态，无浏览器/预览/代理待poll。旧候选版本保留，新候选在research/minimax01-vision-v1；维护首LF/历史12558B尾/日志前缀/非MiniMax对象。持续私有commit/push，首版验收前不公开/启Pages/标complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();i=old.index(b'\n')+1;add=note.replace('\n','\r\n').encode();writes[p]=old[:i]+add+old[i:]
assert hashlib.sha256(writes[p][-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
p=R/'research/implementation-log.md';old=p.read_bytes()
note='''

## 2026-10-23 MiniMax‑VL图像、特征合并与CPU诊断

父94da8880。固定VL308b7993图像616/处理355/模型985全读、CLIP采用850/1922，15条实际范围与重复/局部记录；GitHub推理124行全读/main同字节。4固定tokenizer载荷200、1旧配置复制，词表/merge不冒称全文；0新Datawhale/论文/媒体信用。

41尺寸独立坐标参考全部位置一致，3merge参考含左右/训练padding。真实processor13调用11返回2异常，另1直接图像；3实际分词器加载/1模板，5标记快慢一致。局部图18+缩略1；336²为1176词元、672×336/336×672为1752/1776，最大所测11088。新视觉伴读和模型候选各8节6答案/19本地引用，原候选未改；正式仍294+7，无docs/labs/tests新验收。

9892参数AST视觉9入口8完成；原Flash缺失确报错，之后明示CPU分段SDPA29段。VL forward方法4次，投影264参数；语言捕获3次/2400312随机嵌入查表，非完整LM。先后展开有效嵌入误差0。保留多余图片静默忽略、图片only/多标记异常、full含CLS打包失败、len(None)生成准备失败。0完整VL/LM/反向/训练更新/GPU/费用/新依赖/新代理。CLIP头Apache2，其他代码MIT，权重独立；上游全在ignored。

所有命令终态，无预览/浏览器待poll，251缓存未改，维护历史保护后持续私有备份。下一MR-NIAH真实数据/适配、完整Lab136设计/包与正式集成，再M1/CISPO至后续、多模态、其他家族、Datawhale与全书公开范围。B音频沿确认。Goal active，详reading/minimax01-vision-v1.md及minimax01-vision-acceptance-v1.json。
'''
writes[p]=old+note.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();i=old.index(b'\n')+1
add='\r\n> 2026-10-23续更：MiniMax‑VL三核心文件/CLIP采用850行、41尺寸坐标/3合并参考、真实处理器与分词器完成有界检查；CPU视觉明确替代Flash且语言端仅捕获，已记录静默漏图等失败。新版模型与视觉伴读各8节6答案，正式仍294+7。下一MR-NIAH适配与完整Lab136设计/包/正式集成，再全家族、Datawhale与整书范围。详reading/minimax01-vision-v1.md。\r\n'.encode();writes[p]=old[:i]+add+old[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';start=s.rfind('{',0,s.index('"family": "MiniMax"'));obj,n=json.JSONDecoder().raw_decode(s[start:]);end=start+n
entry=obj['entries'][0];assert entry['name']=='MiniMax-01 Text and VL'
entry['vision_followup']={'manifest':'manifests/minimax01-vision-v1.json','reading':'reading/minimax01-vision-v1.md','acceptance':'minimax01-vision-acceptance-v1.json','model_candidate':'research/minimax01-vision-v1/model-candidate.md','vision_study':'research/minimax01-vision-v1/vision-study.md','state':'adopted_VL_paths_and_bounded_CPU_checks_done_original_GPU_full_model_not_executed'}
entry['state']='report_text_code_and_VL_adopted_paths_bounded_checks_done_complete_lab_formal_pending'
entry['execution']='Prior Fraction/scorer/text-code batches retained. Current VL:41 coordinate cases/3 merge references;13 real processor calls11 returns;3 tokenizer loads1 template;visual AST with explicit CPU attention substitute9 entries8 completions;VL forward method4 calls with capture-only LM. No full VL/LM/backward/GPU/weights.'
entry['pending']='MR-NIAH adopted real-data/response adapter;complete Lab136 CPU-to-multiGPU training/resource design/package;formal model/paper/lab integration. Original GPU/full weights and native text conversion semantics remain unexecuted, not default paid prerequisites.'
obj['state']='MiniMax01_report_text_and_VL_bounded_checks_done_complete_lab_formal_and_rest_of_family_pending'
obj['next']='MR-NIAH真实数据/响应适配采用范围；完整原创Lab136训练/资源设计、包与MiniMax01正式集成。继续M1/CISPO至各现代版本、多模态及全部家族/Datawhale/整书范围，不扩张为所有后端全面审计。'
obj['reading_records']+=['reading/minimax01-vision-v1.md','reading/minimax01-vision-files-v1.jsonl'];obj['last_checked']='2026-10-23'
lines=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();rep=lines[0]+''.join(nl+'    '+x for x in lines[1:]);new=s[:start]+rep+s[end:]
assert new[:start]==s[:start] and new[start+len(rep):]==s[end:];json.loads(new);writes[p]=new.encode()
preservation={'HANDOFF_first_lf_insertion':True,'HANDOFF_tail_bytes':12558,'HANDOFF_tail_sha256':hashlib.sha256(writes[R/'HANDOFF.md'][-12558:]).hexdigest(),'implementation_log_prefix_preserved':writes[R/'research/implementation-log.md'].startswith((D/'before/research/implementation-log.md').read_bytes()),'non_MiniMax_inbox_prefix_suffix_preserved':True,'source_cache_unchanged':251,'formal_docs_labs_tests_unchanged':True}
writes[D/'maintenance-preservation.json']=pack(preservation)
for p,b in writes.items():p.write_bytes(b)
print(json.dumps({'source_records':15,'geometry_cases':41,'processor_calls':13,'CPU_reference_segments':29,'new_ignored_files':len(cache),'goal':'active'}))
