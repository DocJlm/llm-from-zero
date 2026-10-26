"""Seal verified formal pages and local UI evidence; do not release publicly."""
from pathlib import Path
import ast,copy,datetime,hashlib,json,shutil,socket,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
def read(rel):return json.loads((R/rel).read_bytes())
def save(rel,obj):
    with (R/rel).open('x',encoding='utf-8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def check(rows):
    for x in rows:
        raw=(R/x['path']).read_bytes();assert hashlib.sha256(raw).hexdigest()==x['sha256'],x['path']
        if 'bytes' in x:assert len(raw)==x['bytes']
    return len(rows)
def record(p):
    raw=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
base=read(f'research/{N}/start.json')['parent_commit'];assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==base
content=read(f'research/{N}/content-check.json');assert content['formal_content']==383 and content['strict_formulas']==18
assert len(list((R/'docs/zh-cn').rglob('*.md')))==390
for x in content['pages']:
    assert hashlib.sha256((R/x['file']).read_bytes()).hexdigest()==x['sha256']
for label in ['tests-v1','build-v1']:assert read(f'research/{N}/{label}.status.json')['exit_code']==0
assert '# tests 441' in (D/'tests-v1.log').read_text('utf-8') and '# fail 0' in (D/'tests-v1.log').read_text('utf-8')
labels=['browser-interactions-v3','browser-layout-v1','browser-formulas-v1','browser-reader-v1',
        'browser-visual-v2','browser-details-v1','browser-clean-v1','browser-runtime-final-v1']
browser={k:read(f'research/{N}/{k}.json') for k in labels}
assert all(x['passed'] for x in browser.values())
assert browser['browser-interactions-v3']['flow_cases']==11 and browser['browser-interactions-v3']['default_event_steps']==17
assert browser['browser-layout-v1']['layout_combinations']==16 and browser['browser-layout-v1']['answers_opened']==12
assert browser['browser-layout-v1']['bookmarks_restored']==2 and browser['browser-formulas-v1']['display_formulas']==6
assert len(browser['browser-reader-v1']['search_queries'])==3 and browser['browser-reader-v1']['downloads']==1
served=read(f'research/{N}/served-artifacts.json');assert served['passed']
assert "Browser 'colaformal' closed" in (D/'browser-close-v1.log').read_text('utf-8')
sock=socket.socket();sock.settimeout(2);code=sock.connect_ex(('127.0.0.1',4223));sock.close();assert code!=0
save(f'research/{N}/runtime-closure.json',{'browser_session':'colaformal','browser_closed':True,
 'preview_port':4223,'preview_connection_result_after_stop':code,'preview_closed':True,
 'preview_terminal_status':read(f'research/{N}/preview-v1.status.json'),
 'termination_note':'Owned preview process intentionally stopped after successful UI and HTTP checks; nonzero termination exit is not a build failure.'})
preservation={'old_Lab52_Cola_and_SeedCode':check(read(f'research/{N}/old-lab-lock.json')['files'])}
for label,path in [('Lab159','research/belief-query-data-v1/lab-source-lock.json'),
 ('Lab158','research/two-counter-run-v1/lab-source-lock.json'),('Lab157','research/warehouse-route-queue-v1/lab-source-lock.json')]:
    preservation[label]={'lock':path,'checked':check(read(path)['files'])}
sources=read('research/manifests/cola-code-v1.json');preservation['source_and_derived_hashes']=check(sources['primary_sources']+sources['derived_files'])
for p in D.glob('*.py'):ast.parse(p.read_text('utf-8'),filename=str(p))
shots=sorted((R/'output/playwright/cola-formal-v1').glob('*.png'))
(D/'screenshots').mkdir(exist_ok=False)
for p in shots:shutil.copyfile(p,D/'screenshots'/p.name)
viewed=['papers-cola-320-dark.png','papers-cola-1365-light.png','models-seed-continuous-390-light.png',
 'formula-papers-cola-2-320-dark.png','formula-papers-cola-2-right.png','formula-papers-cola-5-320-dark.png',
 'block-v2-320-light.png','block-ledger-v2-320-dark.png','probability-results-v2-390-light.png',
 'block-ledger-v2-1365-light.png','formula-elbo-middle.png','probability-constant-manual-320.png',
 'probability-constant-posterior-320.png','models-seed-continuous-evidence-v2-320.png',
 'models-seed-continuous-evidence-v2-1365.png','table-models-seed-continuous-1-right.png',
 'model-score-table-320-left.png','model-evidence-heading-320.png']
assert len(viewed)==len(set(viewed))==18 and all((D/'screenshots'/x).exists() for x in viewed)
save(f'research/{N}/visual-review.json',{'reviewer':'Main agent manual image inspection','screenshots_generated':len(shots),
 'images_actually_viewed':viewed,'unique_images_viewed':18,'all_generated_images_claimed_viewed':False,
 'findings':['Probability controls and results fit320 and1365, with textual red/blue labels.',
 'EOS case visibly returns2 while keeping17 calls; keyboard focus and step labels are clear.',
 'Long ELBO formula left/middle/right and underbrace text visible within horizontal scrolling.',
 'At320, table left/right views intentionally expose different columns; whole document stays320.',
 'Evidence section heading recaptured after progress restore settled; top110.23 and root320.',
 '22px article setting checked; controls use established component typography rather than claiming every widget glyph is22px.'],
 'accepted':True})
save(f'research/{N}/screenshot-lock.json',{'files':[record(p) for p in sorted((D/'screenshots').glob('*.png'))]})
save(f'research/{N}/preservation-check.json',preservation)
formal_paths=['docs/zh-cn/models/seed-continuous.md','docs/zh-cn/papers/cola.md',
 'docs/.vitepress/theme/components/ColaProbabilityLab.vue','docs/.vitepress/theme/components/ColaBlockLab.vue',
 'docs/.vitepress/theme/components/cola-lab.css','docs/.vitepress/theme/utils/cola-lab.mjs',
 'tests/cola-lab.test.mjs','docs/public/labs/cola/cola-companion-v1.zip']
save(f'research/{N}/formal-lock.json',{'files':[record(R/x) for x in formal_paths]})
summary={'date':'2026-10-26','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':base,
 'status':'two_formal_pages_two_interactions_canonical_download_local_acceptance_passed',
 'formal_content':383,'navigation':7,'counts':content['counts'],'new_pages':2,'interactive_components':2,
 'complete_answers':12,'tests_passed':441,'strict_formulas':18,'display_formulas_checked':6,
 'Python_probability_references':48,'Python_flow_references':12,'closed_form_flow_combinations':1248,
 'browser_probability_states':4,'browser_flow_cases':11,'browser_default_steps':17,
 'layout_combinations':16,'article_font_setting':22,'additional_block_layouts':8,
 'search_queries':3,'bookmarks_and_progress_restored':2,'code_copies':1,'downloads':1,
 'download_bytes':27454,'download_sha256':served['SHA256'],'source_package_members':12,
 'screenshots_generated':len(shots),'screenshots_actually_viewed':18,
 'build_seconds':read(f'research/{N}/build-v1.status.json')['seconds'],
 'new_unique_full_paper_credit':0,'new_Datawhale_credit':0,'new_neural_calls':0,'new_training_steps':0,
 'new_weights':0,'new_installs':0,'GPU_runs':0,'paid_cloud_usage':0,'new_agents':0,'new_audio_listening':0,
 'preview_and_browser_closed':True,'public_release':False,'goal_complete':False,
 'next':'Seed-Prover and formal mathematics original sources, then remaining Seed/families/17 directions/Datawhale and whole-edition gates'}
save(f'research/{N}/production-summary.json',summary)
save('research/cola-formal-acceptance-v1.json',{'status':summary['status'],'summary':summary,'content':content,
 'browser_records':labels,'download':served,'preservation':preservation,'visual_review':f'{N}/visual-review.json',
 'source_reading_reused':['reading/cola-primary-v1.md','reading/cola-code-v1.md'],
 'companion_evidence_reused':'cola-companion-acceptance-v1.json',
 'repairs':['integration-repair.json','browser-command-repair.json','browser-selector-repair.json','visual-check-repair.json'],
 'limits':['No new neural model run','No additional reading credit','Only local acceptance, no public release',
           'Existing large-chunk warning remains a whole-edition performance gate','Self-review, no new independent subagent review'],
 'next':f'{N}/adoption-next.md','public_release':False,'whole_goal_complete':False})
paragraphs=[
 '**最新续作定位（Cola两正式页）**：2026-10-26，Goal active，父d42fc06f。models/seed-continuous与papers/cola、两原创交互及Lab52独立包下载完成本地局部验收。正式383正文+7导航（180课程/55模型/77原文/70实验/1资源），不新增阅读信用。详reading/cola-formal-v1.md与cola-formal-acceptance-v1.json。',
 '**实际检查**：441测试、18严格公式/6本地链接；48概率与12流程Python参照、1248闭式条件通过。16明暗22px正文布局、12答案、11浏览器流程/17逐步状态、3搜索、2收藏/进度/互链、复制与下载通过；12成员包27454字节与源包/HTTP/浏览器同SHA。旧61实验文件、另三Lab643文件及293源摘要保持。',
 '**直接下一与边界**：按cola-formal-v1/adoption-next.md先对账Seed-Prover/形式数学既有材料，再固定关键报告与证明/预算协议真实阅读；其余Seed/全家族17方向/Datawhale及全书终验继续。大chunk留性能门；colaformal浏览器与4223预览已关，0新模型/权重/安装/GPU/代理/试听/云费。私有备份，未公开/complete。'
]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old;at=old.index(b'\n')+1
    addition=('\n'+'\n\n'.join('> '+x for x in paragraphs)+'\n\n').encode('utf-8');(R/rel).write_bytes(old[:at]+addition+old[at:])
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
(R/rel).write_bytes(old+('\n\n## 2026-10-26：Cola两正式页、原创交互与下载验收\n\n'+'\n'.join('- '+x for x in paragraphs)+'\n').encode('utf-8'))
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw
text=raw.decode('utf-8');obj=json.loads(text);seed=next(x for x in obj['families'] if x['family']=='Seed');old_seed=copy.deepcopy(seed)
seed['state']='early_modern_code_Cola_formal_groups_local_checked_remaining_Seed_branches_pending'
seed['next']='按cola-formal-v1/adoption-next.md接Seed-Prover/形式数学，先对账旧阅读再固定原文与协议；其余Seed/全家族17方向/Datawhale及全书终验继续。'
entry=next(x for x in seed['entries'] if x['name']=='Seed-Coder与代码扩散')
entry['state']='Coder_Diffusion_Stable_Cola_formal_local_checked';entry['next']='已完成代码三路线和独立Cola连续latent专题；保留未知内部配方与全书最终来源/性能/公开验收。'
seed['reading_records'].append(f'reading/{N}.md')
seed['cola_formal_checkpoint']={'record':f'reading/{N}.md','acceptance':'cola-formal-acceptance-v1.json',
 'new_pages':2,'widgets':2,'tests':441,'formal_content':383,'new_reading_credit':0,
 'new_neural_calls':0,'local_acceptance':True,'family_complete':False,'public_release':False}
pos=text.index('"family": "Seed"');begin=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[begin:]);assert decoded==old_seed
oldblock=text[begin:begin+length];nl='\r\n' if '\r\n' in oldblock else '\n';prefix=text[text.rfind('\n',0,begin)+1:begin];assert not prefix.strip()
lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:])
(R/rel).write_bytes((text[:begin]+replacement+text[begin+length:]).encode('utf-8'));assert json.loads((R/rel).read_bytes())==obj
print(json.dumps({'sealed':True,'formal_content':383,'tests':441,'screenshots':len(shots),'actually_viewed':18,'goal':'active'},ensure_ascii=False))
