from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,j):
 assert not p.exists(),p
 p.write_bytes((json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode())
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert parent=='8ac11cff96fb7cf9c3da6b113013a2d81e1a33ca'
reading=read(D/'reading-summary.json');static=read(D/'content-checks.json')
cpu=read(D/'cpu-checks.json');flash=read(D/'flash-mhc-checks.json');cache=read(D/'cache-inventory.json')
assert reading['pages_text_read']==19 and len(reading['pages_png_actually_viewed'])==14
assert reading['bibliography_items']==44 and static['passed'] and static['strict_katex_formulas']==5
for row in static['rows']:assert sha(R/row['file'])==row['sha256']
for row in cache:assert sha(R/row['path'])==row['sha256']
assert len(cache)==83
manifest=read(R/'research/manifests/mhc-primary-v1.json');assert all(x['status']==200 for x in manifest['sources'])
render=read(D/'render-v1.json');assert len(render)==19 and all(r['exit_code']==0 for r in render)
assert cpu['result_byte_identical'] and all(x['returncode']==x['expected'] for x in cpu['commands'])
lab=R/'labs/135-mhc-mixing';result=read(lab/'cpu-run-v1/results.json');prov=read(lab/'cpu-run-v1/provenance.json')
assert sha(lab/'run.py')==prov['script_sha256']
assert sha(lab/'cpu-run-v1/results.json')==prov['results_sha256']==cpu['result_sha256']
assert result['vector_contraction_checks']==1134 and result['product_closure_checks']==196
assert len(result['finite_normalization_cases'])==100 and result['invalid_input_rejections']==6
assert flash['autograd_grad_calls']==24 and flash['upstream_hyperconnection_forward_calls']==12
assert len(flash['cases'])==12 and sha(R/flash['source_path'])==flash['source_sha256']
assert 4**8==65536 and 49152+8192+8192==65536
assert 18*200*64==230400 and 230400*8==1843200
assert 18*10*8192==1474560 and 18*8192==147456
assert not subprocess.check_output(['git','diff','--name-only','--','docs'],cwd=R).strip()
assert subprocess.check_output(['git','check-ignore','.references/mhc-primary-v1/paper.pdf'],cwd=R).strip()
freeze=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(lab.rglob('*')) if p.is_file()]
assert len(freeze)==5;save(D/'lab-freeze.json',freeze)
acceptance={'parent_commit':parent,'scope':'mHC v2 primary reading, original Lab135 and bounded Flash class checks; formal pages pending',
 'reading':reading,'source_objects_HEAD_revalidated_http200':3,'ignored_cache_objects':len(cache),
 'static_content':static,'cpu_portability':cpu,'lab_files':5,
 'unique_vector_checks':1134,'unique_product_checks':196,'unique_finite_cases':100,
 'finite_difference_components_per_run':4,'finite_difference_components_two_runs':8,
 'cpu_function_rejections_per_run':6,'cpu_CLI_rejections':2,
 'Flash_source_SHA256':flash['source_sha256'],'Flash_upstream_class_forwards':12,'original_formula_forwards':12,
 'autograd_grad_calls':24,'gradient_tensor_pairs':48,
 'full_model_calls':0,'tokenizer_calls':0,'real_weights_loaded':False,'cache_or_decoder_execution':False,
 'optimizer_steps':0,'GPU_calls':0,'fees':0,'new_dependencies':0,'new_agents':0,
 'training_design_only':{'task_keys':65536,'split':[49152,8192,8192],'settings':6,'seeds':[135,136,137],
  'runs':18,'steps_per_run':200,'batch_size':64,'sequence_length':8,'training_example_presentations':230400,
  'training_token_presentations':1843200,'validation_example_presentations':1474560,
  'test_example_presentations':147456,'generator_and_trainer_implemented':False},
 'no_active_browser_preview_or_CPU_commands':True,'formal_content_count_unchanged':288,'navigation':7,
 'public_release':False,'full_edition_acceptance':False,'goal_status':'active'}
save(R/'research/mhc-primary-acceptance-v1.json',acceptance)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
text='''

> **最新续作定位（mHC全文与Lab135）**：2026-10-22，Goal active，父8ac11cff。mHC 2512.24880v2的19页文字已读，19页渲染/14页PNG实际查看，8图5表20式/44书目条目；带读8节6答案5公式、原创Lab135与GLM53候选补充完成研究批。正式仍288内容+7导航，详research/reading/mhc-primary-v1.md与mhc-primary-acceptance-v1.json。
>
> **实际检查**：Lab135两成功运行各1134精确向量/196乘积/100有限归一化/4差分组件，仓库外中文空格目录复跑同SHA；2CLI拒绝及每run6函数拒绝。Flash固定源码两个类12上游/12独立前向、24次反向、48对梯度通过。0完整模型/分词/权重/decoder/cache/优化器/GPU/费用/新依赖/新代理，不能把本批写成零上游执行或零反向。
>
> **解释边界**：双随机保持路均值但可丢路间差异；有限20轮不是理想极限，Flash顺序/epsilon另核；A(x)x导数还含权重变化。表1为HC消融，MATH非逐项胜出，6.7%与I/O/重算均保留系统范围。18个抽取落单码元显式标记并回看像素，未猜补；许可nonexclusive，不提交上游原图/PDF。
>
> **设计与直接下一步**：Lab135的65536任务键/18训练run/1843200训练token全为设计，生成器和训练器未实现。继续Flash配置迁移/缓存/视觉链路、原创IndexPool Lab133，以及SAO134/mHC135/GLM53正式页、交互、包和浏览器验收。全家族/多模态/Datawhale正文Notebook练习媒体/全书范围保留；B音频确认沿用。
>
> **收尾**：3来源HEAD200/83缓存ignored；19渲染和全部CPU命令终态已收，无浏览器/预览或待poll。首LF插入、历史12558B尾、实施日志前缀保护；持续私有commit/push，完整首版验收前不公开、不启Pages、不标complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();n=old.index(b'\n')+1;add=text.replace('\n','\r\n').encode()
p.write_bytes(old[:n]+add+old[n:]);assert p.read_bytes()[n+len(add):]==old[n:]
assert hashlib.sha256(p.read_bytes()[-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
p=R/'research/implementation-log.md';old=p.read_bytes()
text='''

## 2026-10-22 mHC v2全文、矩阵边界与Lab135

父8ac11cff。19页文字/14页实际PNG，8图5表20式44参考条目；19页渲染全终态0。3来源HEAD复核200/83缓存ignored，原PDF nonexclusive许可不再分发。旧抽取950代理码元仅合并466对，18落单显式标记并回看像素，不猜公式；失败获取/恢复过程保留。

带读候选8节6答案5公式，Lab135标准库两成功运行各1134向量/196乘积/100有限归一化/4差分组件，同SHA；2CLI拒绝及每run6函数拒绝。固定DS收缩、均值与信息损失、20轮列误差0.0243902、动态Jacobian范数5、整数重算与I/O元素量分别解释，不冒充训练或硬件测量。

Flash固定源码两类12上游/12独立前向、24次autograd.grad、48对梯度张量通过；最大前向差2.98e-7/梯度差9.54e-7。0完整模型/分词/真实权重/decoder/cache/优化器/GPU/费用/新依赖/新代理，明确本批有有限上游执行和反向。GLM53候选补mHC来源与理论边界，原字节存before。

65536任务键、六设置三种子18run/1843200训练token均设计未执行，验证与测试预算另列。五文档16本地文件链接/5严格KaTeX通过，非浏览器/全站验收；正式288内容+7导航不变。继续Flash配置/缓存/视觉、IndexPool133及SAO134/mHC135/GLM53正式集成，全家族/多模态/Datawhale与整书验收继续。

无待poll/预览；HANDOFF首LF与历史尾、日志前缀、inbox非GLM对象保护。B听核确认沿用，持续私有备份。详reading/mhc-primary-v1.md、mhc-primary-acceptance-v1.json。Goal active。
'''
p.write_bytes(old+text.replace('\n','\r\n').encode());assert p.read_bytes().startswith(old)
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();n=old.index(b'\n')+1
add='\r\n> 2026-10-22续更：mHC v2共19页文字/14页PNG实际阅读，带读候选/Lab135及Flash两类12组前向梯度对照完成研究批；正式仍288内容+7导航。继续Flash配置迁移/缓存/视觉、IndexPool133和SAO134/mHC135/GLM53正式集成；其余全书范围保留，详reading/mhc-primary-v1.md。\r\n'.encode()
p.write_bytes(old[:n]+add+old[n:]);assert p.read_bytes()[n+len(add):]==old[n:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n'
start=s.rfind('{',0,s.index('"family": "GLM"'));obj,length=json.JSONDecoder().raw_decode(s[start:]);end=start+length
entry=next(x for x in obj['entries'] if x['name']=='GLM-5.3 and GLM-5.3-Flash selected primary research')
entry['state']='blogs_cards_selected_code_candidate_SAO_mHC_full_read_bounded_checks_done_full_pipeline_formal_pending'
entry['pending']='full configuration/cache/vision path,original IndexPool experiment,formal integration;unread linked media and full family scope'
entry['mHC_followup']='reading/mhc-primary-v1.md'
obj['entries'].append({'name':'mHC original v2 and Lab135','url':'https://arxiv.org/abs/2512.24880v2',
 'state':'full_19_printed_pages_14_PNGs_read_paper_candidate_original_Lab135_and_bounded_Flash_checks_done_formal_pending',
 'source_manifest':'manifests/mhc-primary-v1.json','reading_record':'reading/mhc-primary-v1.md',
 'acceptance':'mhc-primary-acceptance-v1.json','paper_candidate':'research/mhc-primary-v1/paper-candidate.md',
 'lab':'labs/135-mhc-mixing','execution':'2 matrix runs;1134 unique vector/196 product/100 finite cases;12 bounded Flash class forwards and 24 reverse passes;no full model or GPU',
 'pending':'formal page,interaction,portable package,browser acceptance;network/distributed training design unimplemented'})
obj['next']='Flash完整配置迁移/缓存/视觉链路与原创IndexPool Lab133；SAO134/mHC135/GLM53候选正式集成；全家族/多模态/旧新媒体/Datawhale与全书验收继续。'
obj['reading_records']+=['reading/mhc-primary-v1.md','reading/mhc-v2-pages.jsonl']
lines=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();rep=nl.join([lines[0]]+['    '+x for x in lines[1:]])
p.write_bytes((s[:start]+rep+s[end:]).encode())
assert p.read_bytes().startswith(s[:start].encode()) and p.read_bytes().endswith(s[end:].encode())
save(D/'maintenance-preservation.json',{'handoff_historical_tail_sha256':hashlib.sha256((R/'HANDOFF.md').read_bytes()[-12558:]).hexdigest(),
 'handoff_first_LF_only_insertion':True,'implementation_old_prefix_preserved':True,'inbox_outside_GLM_preserved':True,
 'remaining_first_LF_only_insertion':True,'GLM_candidate_old_bytes_preserved':True})
print(json.dumps({'bounded_research_accepted':True,'pages':19,'viewed_PNGs':14,'lab_files':5,'formal_content_unchanged':288,'goal':'active'}))
