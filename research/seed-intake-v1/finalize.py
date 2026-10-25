from pathlib import Path
import copy,datetime,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=read(D/'start.json')['parent_commit'];assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
for label in ['acquire-v1','indexes-v1','extract-v1','arithmetic-v1','content-v1']:assert read(D/(label+'.status.json'))['exit_code']==0,label
sources=read(D/'acquisition.json')['files']+read(D/'index-acquisition.json')['files'];assert len(sources)==43
assert not read(D/'acquisition.json')['failures'] and not read(D/'index-acquisition.json')['failures']
for row in sources:
 p=R/row['path'];assert p.stat().st_size==row['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'],row['path']
mapping=read(D/'existing-reading-map.json')
for row in mapping['matches']:assert lock(R/row['path'])==row,row['path']
content=read(D/'content-check.json');reading=read(D/'reading-summary.json');arithmetic=read(D/'explanation-checks.json');queue=read(D/'family-queue.json')
assert content['passed'] and arithmetic['passed'] and arithmetic['checks']==42 and reading['new_full_paper_reading_credit']==1 and len(queue['branches'])==11
assert len(list((R/'docs/zh-cn').rglob('*.md')))==373
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
save(D/'tool-events.json',{'events':[
 {'tool':'mcp__github__list_commits','calls':2,'outcome':'Authentication Failed: Bad credentials','resolution':'Existing configured gh CLI queried the same public repositories successfully; no credentials changed or copied'},
 {'tool':'web model-card fetch','outcome':'Seed2.1 and1.8 timeout; Seed2.0 content-length tool limit','resolution':'Ordinary download of exactly the same official public URLs succeeded; no access-control bypass'},
 {'operation':'initial local convention lookup','outcome':'PROJECT.md and EDITORIAL.md were not at root','resolution':'rg located research/PROJECT.md and research/EDITORIAL.md; actual conventions read'}],
 'dependencies_installed':0,'weights_downloaded':0,'model_API_calls':0,'GPU_runs':0,'agents_spawned':0})
save(D/'preservation-check.json',{'passed':True,'old_related_records_or_prose_unchanged':len(mapping['matches']),'old_all_tracked_files_unchanged_before_maintenance':True,
 'old_formal_manifest':lock(R/'research/manifests/hunyuan-mt-formal-v1.json'),'formal_content':366,'navigation':7,'new_formal_pages':0,'new_Datawhale_credit':0})
save(D/'execution-summary.json',{'standard_library_explanation_checks':42,'integer_sequence_exhaustion_max_length':10,'paper_text_pages':19,'arxiv_page_images_viewed':9,'repository_page_images_viewed':1,
 'model_forward_calls':0,'neural_backward_calls':0,'optimizer_updates':0,'GPU_runs':0,'model_API_calls':0,'dependency_installs':0,'upstream_weights_downloaded':0,
 'complete_training_run':False,'Lab157_implemented':False,'site_builds':0,'browser_sessions':0})
block=f'''\n> **最新续作定位（Seed入口与早期推理研究）**：2026-10-26，Goal active，父bfecee0a。Seed1.5-Thinking v3全部19页文字、9页原图（2图/8表）已核；仓库PDF另看第16页并做版本映射，不重复全文信用。两篇八节六答案候选及原创仓库取件路线八节实验设计已落盘，尚未正式整合。详reading/seed-intake-v1.md/jsonl与seed-intake-acceptance-v1.json。

> **实际检查**：42项裁剪/GAE/token分母/二元采样/整数递推与评测算术通过，{content['strict_formulas']}严格公式、{content['local_links']}本地链接通过；0神经前向/反向/更新。43快照/派生文件核SHA，固定两个仓库；现代三模型卡仅缓存未读，1.6/1.8落地页仅导航壳。既有6记录/正文对账：BAGEL只曾发现、Seedream为他家对照图，0新增Datawhale信用；全文新增仅1篇。人评8%与图2标签各合97%、456特选难例/多响应预算、150B限步消融与SRS未知保留。

> **直接下一与边界**：按seed-intake-v1/adoption-next.md先对账并核实际采用的VAPO/DAPO/优势和系统定义/代码，再Lab157独立评分/精确基线/神经诊断恢复/包与正式整合；不用全框架审计替代教学。随后按11分支family-queue接Seed-OSS、1.6/1.8/2.x、代码/证明及多模态。正式366+7不变，旧正文/Lab/依赖未改。GitHub连接器凭据错误用现有CLI，web超时/体积限制用同一官方URL下载解决；无权重/安装/API/GPU/代理/试听/云费。其余家族/17方向/Datawhale逐篇/最终公开验收继续，私有备份，未公开/complete。

'''
maintenance=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in maintenance:
 assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes()
 assert (D/'before'/rel).read_bytes()==subprocess.check_output(['git','show',parent+':'+rel],cwd=R)
p=R/maintenance[3];raw=p.read_bytes().decode('utf8');obj=json.loads(raw);original=copy.deepcopy(obj);family=next(f for f in obj['families'] if f['family']=='Seed');old_family=copy.deepcopy(family)
family['entries']=[{'name':branch['name'],'state':branch['state'],'next':branch['next'],'discovery_sources':branch['sources']} for branch in queue['branches']]
family['state']='initial_reasoning_report_read_family_inventory_registered_original_lab_and_other_branches_pending'
family['next']='按seed-intake-v1/adoption-next.md核本实验实际采用的VAPO/DAPO/优势与系统来源，再Lab157与两候选正式整合；随后按family-queue续Seed其余关键路线及全书范围。'
family['last_checked']='2026-10-26';family['reading_records']=['reading/seed-intake-v1.md','reading/seed-intake-v1.jsonl'];family['existing_reading_mapping']='seed-intake-v1/existing-reading-map.json';family['family_queue']='seed-intake-v1/family-queue.json'
family['initial_reasoning']={'reading':'reading/seed-intake-v1.jsonl','manifest':'manifests/seed-intake-v1.json','acceptance':'seed-intake-acceptance-v1.json','paper_version':'2504.13914v3',
 'text_pages':19,'arxiv_page_images':9,'repository_extra_page_images':1,'figures':2,'tables':8,'new_full_paper_reading_credit':1,'new_Datawhale_credit':0,'arithmetic_checks':42,
 'candidate_pages':2,'candidate_answers':12,'experiment_design_sections':8,'Lab_implemented':False,'formal_integration':False,'model_runs':0,'family_complete':False}
start=raw.rfind('{',0,raw.index('"family": "Seed"'));decoded,extent=json.JSONDecoder().raw_decode(raw[start:]);assert decoded==old_family
updated=raw[:start]+json.dumps(family,ensure_ascii=False,indent=2).replace('\n','\n    ')+raw[start+extent:];assert json.loads(updated)==obj
for a,b in zip(original['families'],obj['families']):
 if a['family']!='Seed':assert a==b
for rel in maintenance[:2]:
 p=R/rel;head,tail=p.read_bytes().split(b'\n',1);p.write_bytes(head+b'\n'+block.encode('utf8')+tail)
p=R/maintenance[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-26：Seed入口与早期推理报告\n\n'+block.replace('> ','').rstrip()+'\n').encode('utf8'))
(R/maintenance[3]).write_bytes(updated.encode('utf8'))
save(D/'maintenance-update.json',{'files':[lock(R/rel) for rel in maintenance],'only_Seed_family_updated':True,'other_families_and_old_root_fields_preserved':True})
extraction=read(D/'extraction.json');rendered=extraction['rendered_images']+[lock(R/'.references/seed-intake-v1/rendered/repository-thinking/page-16.png')]
for row in rendered:
 p=R/row['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256']
save(R/'research/manifests/seed-intake-v1.json',{'version':'seed-intake-v1','parent_commit':parent,'source_locks':sources,'extracted_paper_texts':extraction['papers'],'rendered_images':rendered,
 'actual_reading_summary':reading,'reading_record':lock(R/'research/reading/seed-intake-v1.jsonl'),'reading_explanation':lock(R/'research/reading/seed-intake-v1.md'),
 'candidate_and_design_locks':[lock(R/row['path']) for row in content['records']],'family_queue':lock(D/'family-queue.json'),'existing_reading_map':mapping,
 'arithmetic':arithmetic,'formal_content':366,'navigation':7,'new_formal_pages':0,'Lab157_implemented':False,'whole_book_complete':False,'public_release':False})
evidence=[lock(R/'research/manifests/seed-intake-v1.json'),lock(R/'research/reading/seed-intake-v1.jsonl'),lock(R/'research/reading/seed-intake-v1.md')]
evidence += [lock(p) for p in sorted(D.iterdir()) if p.is_file() and p.suffix in {'.json','.log','.md'} and not p.name.startswith('finalize-')]
save(R/'research/seed-intake-acceptance-v1.json',{'date':'2026-10-26','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'goal':'active','parent_commit':parent,
 'passed_initial_research_checks':True,'formal_acceptance':False,'formal_content':366,'navigation':7,'new_full_paper_reading_credit':1,'new_Datawhale_credit':0,
 'arithmetic_checks':42,'candidate_pages':2,'candidate_answers':12,'strict_formulas':content['strict_formulas'],'local_links':content['local_links'],'family_branches_registered':11,
 'source_snapshot_files':43,'existing_records_mapped':6,'Lab157_implemented':False,'model_forward_calls':0,'GPU_runs':0,'model_API_calls':0,'public_release':False,'whole_book_complete':False,
 'next':'research/seed-intake-v1/adoption-next.md','evidence':evidence})
print(json.dumps({'passed':True,'source_snapshot_files':43,'paper_text_pages':19,'new_full_paper_credit':1,'candidate_pages':2,'formal_content':366,'goal':'active'}))
