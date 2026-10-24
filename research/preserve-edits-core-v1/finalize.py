from pathlib import Path
import json,hashlib,subprocess,re,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/151-preserve-edits'
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
for stage in ['data','data-check-v2','model-check','score-check','protocol-v2','estimates','package','package-final','preservation']:
    name=stage if stage.endswith('-v2') else stage+'-v1'
    assert read(D/(name+'.status.json'))['exit_code']==0,name
assert read(D/'data-check-v1.status.json')['exit_code']==1
data=read(L/'data-v1/manifest.json');assert data['counts']['unique_pixel_images']==4096 and data['counts']['requests']==3584
results={name:read(L/'results'/name/'result.json') for name in ['data-check-v2','model-check-v1','score-check-v1','protocol-v2','estimates-v1']}
for name,x in results.items():assert x.get('passed',name=='estimates-v1'),name
assert results['model-check-v1']['check_count']==51 and results['protocol-v2']['check_count']==22 and results['score-check-v1']['check_count']==11
assert results['estimates-v1']['parameter_count']==155744
package=read(D/'package-final-check.json');assert package['passed'] and read(D/'package-check.json')['passed']
for item in package['final_files']:assert rec(R/item['path'])['sha256']==item['sha256'],item['path']
for item in results['model-check-v1']['sources']:assert rec(L/item['path'])['sha256']==item['sha256'],item['path']
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
labfiles=[rec(p) for p in sorted(L.rglob('*')) if p.is_file()]
assert not any(Path(r['path']).suffix in {'.pt','.pyc','.bin','.safetensors'} for r in labfiles)
save(D/'lab-file-index.json',labfiles);save(D/'cache-file-index.json',[])
locked=sorted(D.glob('*.py'))+sorted(D.glob('*.md'))+sorted(L.glob('*.py'))+sorted(L.glob('*.md'))+[L/'plan-v1.json',R/'research/reading/preserve-edits-core-v1.md']
save(D/'final-draft-source-lock.json',[rec(p) for p in locked])
counts={'worlds':512,'unique_pixel_images':4096,'requests':3584,'physical_data_PNGs':4608,'visual_PNGs':2,'train_val_test_worlds':[402,53,57],'parameters':155744,'model_checks':51,'protocol_checks':22,'score_checks':11,'local_Editor_calls':22,'local_standalone_Attention_calls':1,'local_autograd_calls':3,'package_Editor_calls':22,'package_standalone_Attention_calls':1,'package_autograd_calls':3,'optimizer_updates':0}
save(D/'counts.json',counts)
manifest={'date':'2026-10-24','parent_commit':parent,'original_lab':151,'full_design':rec(L/'training-design.md'),'plan':rec(L/'plan-v1.json'),'lab_file_index':rec(D/'lab-file-index.json'),'draft_lock':rec(D/'final-draft-source-lock.json'),'counts':counts,'data_manifest':rec(L/'data-v1/manifest.json'),'inherited_primary_sources':rec(R/'research/manifests/hunyuan-image-code-v1.json'),'new_external_source_reading_credit':0,'visual_review':rec(D/'visual-review.json'),'package_initial':rec(D/'package-check.json'),'package_final':rec(D/'package-final-check.json'),'source_corrections':rec(D/'core-corrections.json'),'license_scope':'Original rules, glyphs, pixel assets, model and checks. No upstream code snapshots, weights, fonts or dependencies redistributed.'}
save(R/'research/manifests/preserve-edits-core-v1.json',manifest)
accept={'date':'2026-10-24','parent_commit':parent,'goal':'active','passed_bounded_original_core_stage':True,'counts':counts,'complete_experiment_design':True,'data_and_model_core_implemented':True,'training_optimizer_loop_implemented':False,'full_checkpoint_recovery_implemented':False,'file_level_prediction_evaluation_implemented':False,'runtime_file_open_role_audit_implemented':False,'learning_quality_claim':False,'full_learning_GPU_status':'design_only','formal_content':337,'navigation':7,'new_formal_pages':0,'whole_book_complete':False,'family_complete':False,'public_release':False,'new_GPU':0,'new_inference_APIs':0,'weights_downloaded':0,'dependencies_installed':0,'new_agents':0,'fees':0,'new_Datawhale_credit':0,'preservation':rec(D/'preservation-check.json'),'evidence':{p.name:rec(p) for p in [D/'counts.json',D/'lab-file-index.json',D/'final-draft-source-lock.json',D/'visual-review.json',D/'package-final-check.json',D/'core-corrections.json']},'failure_history':'First data-check launched before generator terminal, missing completion manifest; retained. Waited original live session to exit0, then data-check-v2 passed. Label validation/docs correction and bounded repack disclosed.','new_browser_preview':False,'old_Chrome_blank_page_closure':'unknown after prior tool removal','next':'preserve-edits-core-v1/adoption-next.md: actual short training, full-state and generation recovery, file-level scoring/read isolation, then formal four pages and two interactions; all goal scope retained.'}
save(R/'research/preserve-edits-core-acceptance-v1.json',accept)
note=f'''
> **最新续作定位（Lab151完整设计与核心完成）**：2026-10-24，Goal active，父{parent[:8]}。原创“改一格，留住其他格”512世界/4096像素图/3584请求，402/53/57世界划分；155744参数小模型、51模型/22协议/11评分检查，核心包外重建通过。详reading/preserve-edits-core-v1.md与preserve-edits-core-acceptance-v1.json。
>
> **直接下一**：按preserve-edits-core-v1/adoption-next.md接真实短训练、6与2+4完整状态、Euler生成0/1/7及跨请求恢复、文件级评分和实际读审计，再模型/两带读/Lab151四正式页与两交互。当前0优化器更新；oracle/copy/white是评分校验，不是模型质量。完整3000步三种子/1至8GPU仅设计。
>
> **保持与边界**：正式337+7、2920旧缓存/65历史/26锁/六旧Lab/240正式源/78张量保持。首次数据校验提前启动失败保留，原生成结束后v2成功；标签单字符校验修订、包外重建/针对性重包有记录。无GPU/API/下载权重/安装/新代理/费用/Datawhale信用，旧审阅试听不扩，未新开browser/preview，旧Chrome空白页关闭未知。私有备份，全部家族/多模态/17方向/阅读/公开验收继续，未complete。
>

'''
changes={}
for name,addition in [('HANDOFF.md',note),('research/first-edition-remaining-20261021.md','\n> 2026-10-24续更：原创Lab151完整设计/512世界4096图3584请求/155744参数核心、51模型22协议11评分与包外通过；0更新，正式337+7。下一preserve-edits-core-v1/adoption-next.md接训练/生成完整恢复、文件评分/实际读审计，再图像四正式页两交互；全部其他家族、多模态、Datawhale、17方向与验收公开保留。Goal active、私有备份。\n\n')]:
    p=R/name;before=p.read_bytes();i=before.index(b'\n')+1;addition=addition.encode('utf8');p.write_bytes(before[:i]+addition+before[i:]);assert p.read_bytes().replace(addition,b'',1)==before
    changes[name]={'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':rec(p)['sha256'],'reversible_addition':True}
p=R/'research/implementation-log.md';before=p.read_bytes();addition=('\n\n## 2026-10-24 原创条件编辑Lab151设计与核心\n'+note).encode('utf8').rstrip(b'\r\n')+b'\n';p.write_bytes(before+addition);assert p.read_bytes()[:-len(addition)]==before
changes[p.relative_to(R).as_posix()]={'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':rec(p)['sha256'],'append_only':True}
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode('utf8');decoder=json.JSONDecoder();start=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));family,n=decoder.raw_decode(s[start:]);end=start+n;part=s[start:end];expected=copy.deepcopy(family)
a=part.rfind('{',0,part.index('"name": "图像生成"'));entry,z=decoder.raw_decode(part[a:]);b=a+z;new=copy.deepcopy(entry)
new.update(state='source_and_original_Lab151_core_done_training_recovery_and_formal_pending',next='按preserve-edits-core-v1/adoption-next.md接训练/生成恢复、文件评分和实际读审计，再四正式页两交互；所有既定范围保留。',reading='reading/preserve-edits-core-v1.md',acceptance='preserve-edits-core-acceptance-v1.json',manifest='manifests/preserve-edits-core-v1.json',experiment_full_design_complete=True,experiment_implemented=False,original_lab_core={'lab':151,'path':'labs/151-preserve-edits','worlds':512,'images':4096,'requests':3584,'parameters':155744,'model_checks':51,'protocol_checks':22,'score_checks':11,'optimizer_updates':0,'full_learning_GPU':'design_only','training_and_recovery_pending':True},formal_integration=False)
part=part[:a]+json.dumps(new,ensure_ascii=False,indent=2).replace('\n','\n        ')+part[b:];expected['entries']=[new if x.get('name')=='图像生成' else x for x in expected['entries']]
updates={'state':'language_and_OCR_formal_done_image_Lab151_core_done_recovery_and_remaining_multimodal_pending','next':'完成图像Lab151训练/生成恢复、文件评分读审计与正式集成，继续其他多模态/家族/Datawhale逐篇阅读/17方向/整书验收公开。','last_checked':'2026-10-24','reading_records':family['reading_records']+['reading/preserve-edits-core-v1.md']}
for key,value in updates.items():
    m=re.search(r'(?m)^      "'+re.escape(key)+r'": ',part);assert m,key;pos=m.end();_,length=decoder.raw_decode(part[pos:]);part=part[:pos]+json.dumps(value,ensure_ascii=False,indent=2).replace('\n','\n      ')+part[pos+length:];expected[key]=value
assert json.loads(part)==expected
new_s=s[:start]+part+s[end:];all_expected=copy.deepcopy(json.loads(s));all_expected['families']=[expected if x['family']=='混元 Hunyuan' else x for x in all_expected['families']];assert json.loads(new_s)==all_expected
assert new_s[:start]==s[:start] and new_s[start+len(part):]==s[end:];p.write_bytes(new_s.encode('utf8'))
changes['research/model-source-inbox.json']={'before_sha256':hashlib.sha256(s.encode('utf8')).hexdigest(),'after_sha256':rec(p)['sha256'],'outside_family_bytes_unchanged':True,'other_entries_semantically_unchanged':True}
save(D/'maintenance-preservation.json',{'passed':True,'changes':changes})
print({'bounded_core_complete':True,'lab_files':len(labfiles),'source_lock_files':len(locked),**counts,'goal':'active'})
