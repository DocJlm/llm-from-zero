from pathlib import Path
import copy,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name;BASE='b377ad5b7ae1ff112796ff147a4ed8dbf01cae37'
def read(p):return json.loads((R/p).read_bytes())
def save(p,obj):
    with (R/p).open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def check(rows):
    for x in rows:
        b=(R/x['path']).read_bytes();assert hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
        if 'bytes' in x:assert len(b)==x['bytes']
    return len(rows)
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==BASE
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
start=read(f'research/{N}/start.json');assert hashlib.sha256((R/start['source_manifest']).read_bytes()).hexdigest()==start['source_manifest_sha256']
manifest=read(start['source_manifest']);pres={'source_records':check(manifest['primary_sources']+manifest['derived_files'])}
for label,path in [('Lab159','research/belief-query-data-v1/lab-source-lock.json'),('Lab158','research/two-counter-run-v1/lab-source-lock.json'),('Lab157','research/warehouse-route-queue-v1/lab-source-lock.json')]:pres[label]={'lock':path,'files':check(read(path)['files'])}
assert len(list((R/'docs/zh-cn').rglob('*.md')))==384
content=read(f'research/{N}/content-check.json');package=read(f'research/{N}/package-check.json');assert content['passed'] and package['status']=='passed'
assert package['members']==13 and len(package['semantic_tampers_rejected'])==8 and len(package['identical_output_files'])==7
assert hashlib.sha256((R/package['archive']).read_bytes()).hexdigest()==package['archive_sha256']
lab=R/'labs/34-data-pipeline/seed-code-companion-v1';files=[]
for p in sorted(lab.rglob('*')):
    if p.is_file():files.append({'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
assert len(files)==26,len(files)
save(f'research/{N}/lab-source-lock.json',{'files':files,'current_reference':'results/reference-v2','previous_reference':'results/reference-v1','source_archive':package['archive']})
report=read('labs/34-data-pipeline/seed-code-companion-v1/results/reference-v2/report.json')
assert report['strategies']['matched_hash_sample']['all']['retained_correct']==93
old=read('labs/34-data-pipeline/seed-code-companion-v1/results/reference-v1/report.json');old['source_sha256']['verify_saved.py']=report['source_sha256']['verify_saved.py'];assert old==report
for name in ['inputs.jsonl','targets.jsonl','groups.json','details.jsonl','mechanisms.json']:assert (lab/'results/reference-v1'/name).read_bytes()==(lab/'results/reference-v2'/name).read_bytes()
summary={'parent_commit':BASE,'state':'three_complete_candidates_and_independent_companion_checked_formal_pending','candidate_pages':3,'sections':24,'answers':18,'strict_formulas':6,'candidate_local_links':13,'package_local_links':5,'companion_files':26,'original_programs':704,'semantic_groups':88,'group_splits':[64,8,16],'strategies':4,'unit_methods':5,'invalid_program_cases':21,'invalid_reference_cases':4,'invalid_edit_cases':4,'archive_members':13,'source_checksums':12,'external_identical_outputs':7,'semantic_tampers_rejected':8,'current_reference':'results/reference-v2','new_full_paper_credit':0,'new_Datawhale_credit':0,'model_calls':0,'training_runs':0,'weight_downloads':0,'dependency_installs':0,'paid_API_calls':0,'GPU_runs':0,'new_agents':0,'new_listening':0,'formal_content':377,'navigation':7,'site_build':False,'public_release':False,'whole_goal_complete':False}
save(f'research/{N}/summary.json',summary);save(f'research/{N}/preservation-check.json',pres)
save('research/seed-code-companion-acceptance-v1.json',{'status':'candidates_and_finite_companion_checked','summary':summary,'preservation':pres,'content':f'{N}/content-check.json','package':f'{N}/package-check.json','source_lock':f'{N}/lab-source-lock.json','formal_integration':False,'next':f'{N}/adoption-next.md','public_release':False,'whole_goal_complete':False})
paragraphs=[
'**最新续作定位（Seed代码候选与独立包）**：2026-10-26，Goal active，父b377ad5b。一模型/两原文完整候选24节18答案、Lab34独立704程序/88语义组/四策略伴随包已完成局部核验，正式377正文+7导航保持。详reading/seed-code-companion-v1.md与seed-code-companion-acceptance-v1.json。',
'**实际检查**：5测试方法、704逐条独立评分、6严格公式/13候选链接/5包内链接；13成员包外12摘要与7输出同字节，8篡改重算摘要后仍拒绝，拒绝覆盖。风格筛选88/176正确覆盖88组，抽样93/176覆盖62组，均解析对照；当前reference-v2。旧207源与三Lab643文件保持。',
'**直接下一与边界**：按seed-code-companion-v1/adoption-next.md接三正式页、共享交互和下载/站点验收，再代码余支及Seed其余分支/全家族17方向/Datawhale逐篇与最终公开验收。训练/多GPU仍完整设计，不强制大训练；0新全文/Datawhale/模型/权重/安装/API/GPU/代理/听核/云费。无预览；私有备份，未公开/complete。'
]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old;at=old.index(b'\n')+1
    (R/rel).write_bytes(old[:at]+('\n'+'\n\n'.join('> '+s for s in paragraphs)+'\n\n').encode()+old[at:])
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
(R/rel).write_bytes(old+('\n\n## 2026-10-26：Seed代码三候选与独立伴随包\n\n'+'\n'.join('- '+s for s in paragraphs)+'\n').encode())
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw
text=raw.decode('utf8');obj=json.loads(text);seed=next(x for x in obj['families'] if x['family']=='Seed');previous=copy.deepcopy(seed)
seed['state']='prior_formal_groups_checked_code_three_candidates_and_companion_checked_formal_pending'
seed['next']='按seed-code-companion-v1/adoption-next.md将代码三候选/伴随包正式接入并验收，再其余Seed/全家族17方向/Datawhale逐篇和最终公开验收。'
entry=next(x for x in seed['entries'] if x['name']=='Seed-Coder与代码扩散');entry['state']='two_reports_read_three_candidates_704_program_companion_checked_formal_pending';entry['next']='三候选/13成员独立包已核，直接三正式页/交互下载及站点验收；Stable-DiffCoder/Cola-DLM仍待身份与增量核查。'
seed['reading_records'].append(f'reading/{N}.md')
seed['seed_code_companion_checkpoint']={'reading':f'reading/{N}.md','acceptance':'seed-code-companion-acceptance-v1.json','candidate_pages':3,'answers':18,'programs':704,'groups':88,'strategies':4,'archive_members':13,'independent_tamper_rejections':8,'new_full_paper_credit':0,'new_Datawhale_credit':0,'model_calls':0,'formal_integration':False,'family_complete':False,'public_release':False}
pos=text.index('"family": "Seed"');at=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[at:]);assert decoded==previous
nl='\r\n' if '\r\n' in text[at:at+length] else '\n';prefix=text[text.rfind('\n',0,at)+1:at];assert not prefix.strip();lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines()
replacement=lines[0]+nl+nl.join(prefix+s for s in lines[1:]);(R/rel).write_bytes((text[:at]+replacement+text[at+length:]).encode('utf8'));assert json.loads((R/rel).read_bytes())==obj
print(json.dumps({'status':'sealed','summary':summary,'preservation':pres},ensure_ascii=False,indent=2))
