"""Seal this actual reading scope, then update four existing maintenance files."""
from pathlib import Path
import copy,datetime,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
BASE='4ae336472243752fa0a4ebec79c8d7a1808e9835'
def read(rel):return json.loads((R/rel).read_bytes())
def save(rel,obj):
    with (R/rel).open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def check(rows):
    for x in rows:
        b=(R/x['path']).read_bytes();assert hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
        if 'bytes' in x:assert len(b)==x['bytes']
    return len(rows)
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==BASE
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
journal=[json.loads(x) for x in (D/'reading-progress.jsonl').read_text('utf8').splitlines()]
assert len(journal)==77 and all(x['observation'].strip() for x in journal)
paper_scope={}
for source,total in [('seed-coder-v2',46),('seed-diffusion-v1',11)]:
    rows=[x for x in journal if x['source']==source]
    pages=sorted({x['page'] for x in rows});assert pages==list(range(1,total+1))
    original=sorted({x['page'] for x in rows if x['status'] in ('text_and_original_page_read','original_page_read_after_text')})
    paper_scope[source]={'text_pages':pages,'original_pages':original,'journal_rows':len(rows),'full_work_credit':1}
assert len(paper_scope['seed-coder-v2']['original_pages'])==26,paper_scope
assert len(paper_scope['seed-diffusion-v1']['original_pages'])==6
records=read(f'research/{N}/acquisition.json')['files']+read(f'research/{N}/paper-preparation.json')['files']+read(f'research/{N}/supplement-acquisition.json')['files']+[read(f'research/{N}/config-inspection.json')['index']['file']]
assert len(records)==207 and len({x['path'] for x in records})==207
check(records)
disk={p.relative_to(R).as_posix() for p in (R/'.references'/N).rglob('*') if p.is_file()}
assert disk=={x['path'] for x in records},disk^{x['path'] for x in records}
derived=[x for x in records if '/extracted/' in x['path'] or '/rendered/' in x['path'] or x.get('kind','').startswith('derived_')]
primary=[x for x in records if x not in derived]
assert (len(primary),len(derived))==(31,176)
mechanisms=read(f'research/{N}/mechanism-results.json');assert mechanisms['status']=='passed' and len(mechanisms['authored_counterexamples'])==10
assert mechanisms['authored_counterexamples']['fixed_template_rendering']['successful_renders']==6
preservation={}
for label,path in [('Lab159','research/belief-query-data-v1/lab-source-lock.json'),('Lab158','research/two-counter-run-v1/lab-source-lock.json'),('Lab157','research/warehouse-route-queue-v1/lab-source-lock.json')]:
    preservation[label]={'lock':path,'files_checked':check(read(path)['files'])}
for path in ['research/manifests/seed-2x-primary-v1.json','research/manifests/seed-21-primary-v1.json']:
    old=read(path);preservation[path]=check(old['primary_sources']+old['derived_files'])
assert len(list((R/'docs/zh-cn').rglob('*.md')))==384
summary={'date':'2026-10-26','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':BASE,'stage_state':'two_papers_read_fixed_config_and_mechanisms_checked_formal_integration_pending','journal_records':77,'papers':paper_scope,'unique_full_research_papers_added':2,'duplicate_repo_pdf_credit':0,'blog_body_texts_read':2,'blog_images_separately_reviewed':False,'landing_body_status':'not_returned_navigation_footer_only','new_Datawhale_credit':0,'formal_content':377,'navigation':7,'new_formal_pages':0,'primary_records':31,'derived_records':176,'model_calls':0,'training_runs':0,'upstream_benchmark_runs':0,'hardware_benchmark_runs':0,'weight_downloads':0,'dependency_installs':0,'GPU_runs':0,'paid_cloud_usage':0,'new_agents':0,'new_audio_listening':0,'new_video_playbacks':0,'public_release':False,'whole_goal_complete':False,'limits':['No full upstream filtering/training implementation in the fixed Coder repository','Diffusion verifier, sampling, size and training hyperparameters not fully disclosed','Source table and formula inconsistencies retained','No BPE/tokenizer or neural execution','No new companion package or formal pages yet']}
save(f'research/{N}/reading-summary.json',summary)
save(f'research/{N}/preservation-check.json',preservation)
save(f'research/manifests/{N}.json',{'date':'2026-10-26','parent_commit':BASE,'primary_sources':primary,'derived_files':derived,'reading':summary,'journal':f'research/reading/{N}.jsonl','source_snapshots_committed':False})
p=R/f'research/reading/{N}.jsonl';assert not p.exists();p.write_bytes((D/'reading-progress.jsonl').read_bytes())
save('research/seed-code-primary-acceptance-v1.json',{'status':'reading_configuration_mechanisms_checked_formal_pending','parent_commit':BASE,'reading':summary,'source_and_derived_hashes':207,'preservation':preservation,'mechanisms':f'{N}/mechanism-results.json','mechanism_groups':10,'site_rebuild':False,'formal_integration':False,'whole_goal_complete':False,'public_release':False,'next':f'{N}/adoption-next.md'})
paragraphs=[
'**最新续作定位（Seed代码原文与采用边界）**：2026-10-26，Goal active，父4ae33647。Coder v2全46页/26原图、Diffusion v1全11页/6原图已读，仓库PDF去重；两发布文正文、四HF配置与必要CRUX定义已核。77条观察、2篇去重全文，正式377正文+7导航不变。详reading/seed-code-primary-v1.md与seed-code-primary-acceptance-v1.json。',
'**实际检查**：207源/派生摘要；十组机制含506字符切分、961距离对、80精确mask转移与当前6模板成功/8预期拒绝。公开32层/8250462208参数与索引一致，报告36层差异保留；CRUX定义/汇总/3.8百分点及未公开扩散实现不补编。旧三Lab643文件及320/163源记录保持。',
'**直接下一与边界**：按seed-code-primary-v1/adoption-next.md做一模型/两原文候选、复用Lab34/52的原创伴随包及正式整合，再代码余支与其余Seed/全家族17方向/Datawhale逐篇和最终公开验收。实验设计含CPU至多GPU，不强制大训练；0模型/权重/安装/API/GPU/代理/新听核/云费。私有备份，未公开/complete。'
]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old;at=old.index(b'\n')+1
    block=('\n'+'\n\n'.join('> '+x for x in paragraphs)+'\n\n').encode('utf8');(R/rel).write_bytes(old[:at]+block+old[at:])
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
(R/rel).write_bytes(old+('\n\n## 2026-10-26：Seed代码原文与评分/扩散边界\n\n'+'\n'.join('- '+x for x in paragraphs)+'\n').encode('utf8'))
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw
text=raw.decode('utf8');obj=json.loads(text);seed=next(x for x in obj['families'] if x['family']=='Seed');previous=copy.deepcopy(seed)
seed['state']='prior_formal_groups_checked_code_two_papers_and_config_read_code_formal_pending_other_branches_pending'
seed['next']='按seed-code-primary-v1/adoption-next.md制作代码一模型/两原文候选与复用伴随包及正式整合，再其余Seed/全家族17方向/Datawhale逐篇与最终公开验收。'
entry=next(x for x in seed['entries'] if x['name']=='Seed-Coder与代码扩散')
entry['state']='Coder_v2_46pages_Diffusion_v1_11pages_full_read_fixed_configs_and_mechanisms_checked_formal_pending'
entry['next']='先用已读两报告及公开配置做候选/伴随包/正式整合；Stable-DiffCoder/Cola-DLM仍待身份与教学增量核查，不将其当已读。'
entry['discovery_sources']+=['https://arxiv.org/abs/2506.03524v2','https://github.com/ByteDance-Seed/Seed-Coder/tree/0a7e8026d77d9d9aebac6fdb55e6eb3a160446c0']
seed['reading_records'] += [f'reading/{N}.md',f'reading/{N}.jsonl']
seed['seed_code_reading_checkpoint']={'reading':f'reading/{N}.md','manifest':f'manifests/{N}.json','acceptance':'seed-code-primary-acceptance-v1.json','text_pages':57,'original_pages':32,'journal_records':77,'new_full_paper_credit':2,'new_Datawhale_credit':0,'mechanism_groups':10,'model_calls':0,'formal_integration':False,'family_complete':False,'public_release':False}
pos=text.index('"family": "Seed"');start=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[start:]);assert decoded==previous
oldblock=text[start:start+length];nl='\r\n' if '\r\n' in oldblock else '\n';prefix=text[text.rfind('\n',0,start)+1:start];assert not prefix.strip()
lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:])
(R/rel).write_bytes((text[:start]+replacement+text[start+length:]).encode('utf8'))
assert json.loads((R/rel).read_bytes())==obj
print(json.dumps({'status':'sealed','records':207,'journal':77,'new_full_papers':2,'formal_content':377,'public_release':False},ensure_ascii=False))
