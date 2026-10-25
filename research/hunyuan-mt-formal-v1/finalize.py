from pathlib import Path
import copy,datetime,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=read(D/'start.json')['parent_commit'];assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
assert read(D/'finish-v1.status.json')['exit_code']==0 and read(D/'closure.json')['passed']
content=read(D/'content-check-v1.json');manifest=read(R/'research/manifests/hunyuan-mt-formal-v1.json')
assert content['content']==366
maintenance=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in maintenance:assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes(),rel
block=f'''\n> **最新续作定位（混元翻译/Lab156五正式页完成）**：2026-10-26，Goal active，父c222d26b。翻译家族专题、Hunyuan-MT/HY-MT1.5/Hy-MT2带读、预约通知实验页与三交互/18下载资源完成本地验收。正式366正文+7导航（180课程/49模型/69带读/67实验/1资源）。详reading/hunyuan-mt-formal-v1.md与hunyuan-mt-formal-acceptance-v1.json。

> **实际检查**：402测试、1构建、40种22px明暗布局、30答案/{content['strict_formulas']}公式/{content['local_links']}本地链接、6搜索、5收藏/进度恢复/互链、2复制/3下载通过。355成员源码数据包项目外354文件摘要、三计划源码/数据一致，标准库对照评分6/8；原25成员PTQ包与评分包字节不变。合同/KL/packed均为明确教学算例，0新神经调用/反向/更新。下载HTTP18资源摘要一致；完整CPU三seed/GPU仍设计，六条件0/16不作无损或能力收益结论。

> **直接下一与边界**：按hunyuan-mt-formal-v1/adoption-next.md转Seed既有阅读对账与官方历史/现代关键分支，再其余必需家族、专用模型、17方向、Datawhale逐篇/Notebook/练习/去重与最终公开验收。原Lab757文件、266源锁、4候选/原协议、5旧正文保持；只增加9条related连接。首轮包校验脚本误读summary层级，原评分成功，失败已保留修正；大chunk提示留整书性能门。浏览器与4216预览已关闭，包外目录与下载保留。0新全文/Datawhale信用/上游权重/安装/模型API/GPU/代理/云费/听核。私有备份，未公开/complete。

'''
p=R/maintenance[3];raw=p.read_bytes().decode('utf8');obj=json.loads(raw);original=copy.deepcopy(obj)
family=next(f for f in obj['families'] if f['family']=='混元 Hunyuan');old_family=copy.deepcopy(family)
entry=next(e for e in family['entries'] if e.get('name')=='翻译与专用模型');old_entry=copy.deepcopy(entry)
next_text='按hunyuan-mt-formal-v1/adoption-next.md转Seed既有阅读对账与一手关键演进，再其余必需家族/专用方向、17方向、Datawhale逐篇及整书最终公开验收；混元保留各批范围与发布前终审。'
entry['state']='translation_four_guides_and_Lab156_formal_local_acceptance_done';entry['next']=next_text
formal={'reading':'reading/hunyuan-mt-formal-v1.md','manifest':'manifests/hunyuan-mt-formal-v1.json','acceptance':'hunyuan-mt-formal-acceptance-v1.json',
 'pages':[r['path'] for r in content['new_pages']],'widgets':3,'static_assets':18,'formal_content':366,'navigation':7,'unit_tests':402,'production_builds':1,
 'layout_combinations':40,'answers':30,'formulas':content['strict_formulas'],'local_links':content['local_links'],'searches':6,'favorites_and_bookmarks':5,
 'crosslinks':5,'code_copies':2,'downloads':3,'source_package_members':355,'PTQ_package_members':25,'source_package_hashes':354,'outside_scorer_joint':.75,
 'outside_scorer_rows':8,'new_model_calls':0,'new_optimizer_updates':0,'six_diagnostic_conditions_joint':0,'diagnostic_rows_each':16,
 'complete_training_executed':False,'GPU_DDP_runtime_implemented':False,'formal_integration':True,'whole_book_complete':False,'public_release':False}
entry['formal_translation']=formal
family['state']='selected_language_multimodal_translation_formal_coverage_done_family_release_audit_pending';family['next']=next_text
family['reading_records'].append('reading/hunyuan-mt-formal-v1.md')
start=raw.rfind('{',0,raw.index('翻译与专用模型'));decoded,extent=json.JSONDecoder().raw_decode(raw[start:]);assert decoded==old_entry
end=start+extent-1;prefix=raw[:end];trim=prefix.rstrip();tail=prefix[len(trim):]
lines=json.dumps({'formal_translation':formal},ensure_ascii=False,indent=2).splitlines()[1:-1]
updated=trim+',\n'+'\n'.join('        '+line for line in lines)+tail+raw[end:]
def replace_value(s,a,b,n):
 a=json.dumps(a,ensure_ascii=False);b=json.dumps(b,ensure_ascii=False);assert s.count(a)==n;return s.replace(a,b)
updated=replace_value(updated,old_entry['state'],entry['state'],1);updated=replace_value(updated,old_family['state'],family['state'],1)
assert old_entry['next']==old_family['next'];updated=replace_value(updated,old_entry['next'],next_text,2)
record='        '+json.dumps('reading/reservation-translation-ptq-v1.md');assert updated.count(record)==1
updated=updated.replace(record,record+',\n        '+json.dumps('reading/hunyuan-mt-formal-v1.md'),1)
assert json.loads(updated)==obj
for a,b in zip(original['families'],obj['families']):
 if a['family']!='混元 Hunyuan':assert a==b
 else:
  for ae,be in zip(a['entries'],b['entries']):
   if ae['name']!='翻译与专用模型':assert ae==be
for rel in maintenance[:2]:
 p=R/rel;head,tail=p.read_bytes().split(b'\n',1);p.write_bytes(head+b'\n'+block.encode('utf8')+tail)
p=R/maintenance[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-26：混元翻译五正式页与Lab156交互\n\n'+block.replace('> ','').rstrip()+'\n').encode('utf8'))
(R/maintenance[3]).write_bytes(updated.encode('utf8'))
save(D/'maintenance-update.json',{'files':[lock(R/rel) for rel in maintenance],'other_families_and_historical_stages_preserved':True})
evidence=[lock(R/'research/manifests/hunyuan-mt-formal-v1.json'),lock(R/'research/reading/hunyuan-mt-formal-v1.md')]
evidence += [lock(p) for p in sorted(D.iterdir()) if p.is_file() and p.suffix in {'.json','.log','.md'} and not p.name.startswith('finalize-')]
save(R/'research/hunyuan-mt-formal-acceptance-v1.json',{'date':'2026-10-26','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'goal':'active','parent_commit':parent,
 'passed_formal_local_acceptance':True,'formal_content':366,'navigation':7,'counts':content['counts'],'new_pages':5,'translation':formal,
 'actual_execution_scope':read(D/'execution-summary.json'),'old_Lab_files_unchanged':757,'source_locks':266,'old_candidates_unchanged':4,'old_prose_unchanged':5,
 'new_full_reading_credit':0,'new_Datawhale_credit':0,'unexpected_browser_errors':0,'family_complete':False,'whole_book_complete':False,'public_release':False,
 'browser_closed':True,'preview_stopped':True,'next':'research/hunyuan-mt-formal-v1/adoption-next.md','evidence':evidence})
print(json.dumps({'passed':True,'formal_content':366,'new_pages':5,'goal':'active'}))
