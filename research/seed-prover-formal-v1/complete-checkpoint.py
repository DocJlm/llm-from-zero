"""Record local formal-page acceptance without completing or publishing the book."""
from pathlib import Path
import ast,copy,datetime,hashlib,json,socket,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
BASE='5aa95f3534049ef094e684c92171283f0ce2e2e4'
def read(rel):return json.loads((R/rel).read_bytes())
def save(rel,obj):
    with (R/rel).open('x',encoding='utf-8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def record(p):
    raw=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def check(rows):
    for row in rows:
        raw=(R/row['path']).read_bytes();assert hashlib.sha256(raw).hexdigest()==row['sha256'],row['path']
        if 'bytes' in row:assert len(raw)==row['bytes']
    return len(rows)
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==BASE
evidence=read(f'research/{N}/final-evidence.json');assert evidence['passed'] and not evidence['whole_goal_complete']
assert check(evidence['final_source_files'])==14
assert check(read(f'research/{N}/lab-preservation.json'))==105
assert check(read(f'research/{N}/screenshot-lock.json')['files'])==97
assert not subprocess.check_output(['git','ls-files','.references'],cwd=R).strip()
assert len(list((R/'docs/zh-cn').rglob('*.md')))==393
assert "Browser 'proofformal' closed" in (D/'browser-close-v1.log').read_text('utf-8')
assert read(f'research/{N}/preview-stop.json')['preview_stopped']
sock=socket.socket();sock.settimeout(2);closed=sock.connect_ex(('127.0.0.1',4224));sock.close();assert closed!=0
save(f'research/{N}/runtime-closure.json',{'browser_session':'proofformal','browser_closed':True,'preview_pid':8328,
 'preview_port':4224,'preview_closed':True,'port_connection_after_stop':closed,'active_build_or_browser_work':False})
before_catalog=json.loads(subprocess.check_output(['git','show',BASE+':docs/.vitepress/theme/data/catalog.json'],cwd=R))
after_catalog=read('docs/.vitepress/theme/data/catalog.json')
old={x['id']:x for x in before_catalog};new={x['id']:x for x in after_catalog}
assert len(old)==390 and len(new)==393
assert set(new)-set(old)=={'model-seed-formal-math','paper-seed-prover','paper-seed-prover-15'}
assert all(new[k]==v for k,v in old.items())
for rel in ['docs/zh-cn/course/11-reinforcement/answer-verifiers.md','docs/zh-cn/course/11-reinforcement/test-time-compute.md']:
    assert (R/rel).read_bytes().startswith((D/'before'/rel).read_bytes())
summary={
 'date':'2026-10-26','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':BASE,
 'status':'three_formal_pages_two_interactions_and_download_locally_verified',
 'formal_content':386,'navigation':7,'counts':evidence['kinds'],'new_pages':3,'interactive_components':2,
 'sections':34,'complete_answers':18,'tests_passed':448,'strict_formulas':5,'local_links':13,
 'Python_proof_cases':7,'Python_proof_states':26,'Python_budget_cases':48,'Python_budget_prefixes':412,
 'browser_proof_cases':7,'browser_proof_states':26,'browser_budget_cases':48,'browser_budget_prefixes':412,
 'layout_combinations':24,'article_and_widget_font_pixels':22,'bookmarks_restored':3,'favorites':3,
 'search_queries':3,'crosslinks':5,'actual_anchor_navigations':4,'code_copies':1,'downloads':1,
 'download_bytes':533350,'download_sha256':evidence['canonical_package_sha256'],'package_members':37,
 'screenshots_generated':97,'screenshots_actually_viewed':26,
 'builds':[{'label':name,**read(f'research/{N}/{name}.status.json')} for name in ['build-v1','build-v2','build-v3']],
 'final_build':'build-v3','final_content_check':'content-check-v2.json','final_browser_suffix':'v2',
 'repairs':['checked false-value label','widget reader-font inheritance','static anchor parents for actual SPA scroll positioning'],
 'initial_preview_connection_failure_preserved':True,'large_chunk_warning':True,'whole_book_performance_gate_complete':False,
 'protected_lab_files':105,'prior_source_records_rehashed':349,'old_catalog_entries_preserved':390,
 'new_unique_paper_credit':0,'new_Datawhale_credit':0,'new_neural_calls':0,'new_training_steps':0,'Lean_compilations':0,
 'weight_downloads':0,'dependency_installs':0,'GPU_runs':0,'paid_cloud_usage':0,'new_agents':0,'new_audio_listening':0,
 'preview_and_browser_closed':True,'public_release':False,'whole_goal_complete':False,
 'next':'Seed1.5-VL/BAGEL fixed primary reports and adopted paths after the bounded1617 handoff; then other Seed/families/17 directions/Datawhale and full-edition gates'}
save(f'research/{N}/production-summary.json',summary)
save(f'research/{N}/formal-lock.json',{'files':evidence['final_source_files']})
save(f'research/manifests/{N}.json',{'date':'2026-10-26','parent_commit':BASE,
 'formal_files':evidence['final_source_files'],'reference_data':[record(D/'python-oracles.json')],
 'screenshots_manifest':f'research/{N}/screenshot-lock.json','reading':f'research/reading/{N}.md',
 'inherited_source_manifests':['research/manifests/seed-prover-primary-v1.json','research/manifests/seed-prover-search-v1.json'],
 'source_records_rehashed':349,'new_reading_credit':0,'source_snapshots_committed':False})
save('research/seed-prover-formal-acceptance-v1.json',{'status':'local_formal_topic_acceptance_passed',
 'summary':summary,'evidence':f'{N}/final-evidence.json','visual_review':f'{N}/visual-review.json',
 'site_build':True,'browser_acceptance':True,'whole_book_performance_acceptance':False,'public_release':False,'whole_goal_complete':False})
paragraphs=[
 '**最新续作定位（Seed形式数学三正式页）**：2026-10-26，Goal active，父5aa95f35。models/seed-formal-math与papers/seed-prover、seed-prover-15、两原创交互及Lab63独立包下载完成本地局部验收。正式386正文+7导航（180课程/56模型/79原文/70实验/1资源），不新增阅读信用。详reading/seed-prover-formal-v1.md与seed-prover-formal-acceptance-v1.json。',
 '**实际检查**：448测试、5严格公式/13本地链接；7证据26状态、48预算412前缀与Python参照及浏览器一致。24明暗/屏宽22px布局、18答案、3搜索/收藏/进度、复制下载与4真实锚点跳转通过；97截图实际看26。假值标签、字号与异步组件锚点已修，3次构建/失败证据保留；37成员包533350B与HTTP/浏览器同SHA，105旧Lab文件/349源摘要保持。',
 '**直接下一与边界**：按seed-prover-formal-v1/adoption-next.md进入Seed1.5-VL/BAGEL；1617有界对账已做，BAGEL仍摘要/入口范围，不重做整章。其余Seed/家族17方向/Datawhale与全书终验继续。大chunk留性能门，proofformal浏览器与4224预览已关；0Lean/模型/训练/权重/安装/GPU/云费/新代理/试听。持续私有备份，未公开/complete。']
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    before=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==before;at=before.index(b'\n')+1
    (R/rel).write_bytes(before[:at]+('\n'+'\n\n'.join('> '+p for p in paragraphs)+'\n\n').encode('utf-8')+before[at:])
rel='research/implementation-log.md';before=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==before
(R/rel).write_bytes(before+('\n\n## 2026-10-26：Seed形式数学正式页面与证据/预算交互\n\n'+'\n'.join('- '+p for p in paragraphs)+'\n').encode('utf-8'))
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw
text=raw.decode('utf-8');obj=json.loads(text);seed=next(x for x in obj['families'] if x['family']=='Seed');previous=copy.deepcopy(seed)
seed['state']='language_code_continuous_and_formal_math_groups_local_checked_multimodal_and_other_branches_pending'
seed['next']='按seed-prover-formal-v1/adoption-next.md进入Seed1.5-VL/BAGEL；1617已有范围已做有界对账，BAGEL仍摘要入口，先固定官方关键版本/采用路径；其余Seed、全家族17方向、Datawhale与最终验收继续。'
entry=next(x for x in seed['entries'] if x['name']=='Seed-Prover与形式化数学')
entry['state']='five_reports_three_formal_pages_two_interactions_and_finite_companion_local_verified'
entry['next']='本分支三正式页/两交互与规范包已局部核验；保留完整训练/Lean设计和全书来源/性能/公开终验，不重复已完成候选与正式接入。'
seed['reading_records'].append(f'reading/{N}.md')
seed['seed_prover_formal_checkpoint']={'reading':f'reading/{N}.md','manifest':f'manifests/{N}.json',
 'acceptance':'seed-prover-formal-acceptance-v1.json','formal_pages':3,'interactions':2,'answers':18,'tests':448,
 'proof_states':26,'budget_prefixes':412,'layout_combinations':24,'actual_anchor_navigations':4,
 'formal_content':386,'navigation':7,'new_full_paper_credit':0,'new_Datawhale_credit':0,
 'family_complete':False,'public_release':False}
pos=text.index('"family": "Seed"');start=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[start:]);assert decoded==previous
oldblock=text[start:start+length];nl='\r\n' if '\r\n' in oldblock else '\n'
prefix=text[text.rfind('\n',0,start)+1:start];assert not prefix.strip()
lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:])
(R/rel).write_bytes((text[:start]+replacement+text[start+length:]).encode('utf-8'));assert json.loads((R/rel).read_bytes())==obj
for p in D.glob('*.py'):ast.parse(p.read_text('utf-8'),filename=str(p))
print(json.dumps({'status':'sealed','formal_content':386,'navigation':7,'new_pages':3,'tests':448,'source_records':349,'preview_closed':True,'public_release':False}))
