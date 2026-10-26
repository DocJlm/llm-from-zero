"""Seal actual report reading; selected implementation and whole book remain open."""
from pathlib import Path
import ast
import copy
from collections import Counter
import datetime
import hashlib
import json
import re
import subprocess

R=Path(__file__).resolve().parents[2]
D=Path(__file__).resolve().parent
N=D.name
BASE='ae74154e279af8fb283c6e4e3facd39160dd21fb'

def read(rel): return json.loads((R/rel).read_bytes())
def save(rel,obj):
    with (R/rel).open('x',encoding='utf-8',newline='\n') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def record(p):
    raw=p.read_bytes()
    return {'path':p.relative_to(R).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def check(rows):
    for x in rows:
        p=R/x['path'];raw=p.read_bytes()
        assert hashlib.sha256(raw).hexdigest()==x['sha256'],x['path']
        if 'bytes' in x: assert len(raw)==x['bytes'],x['path']
        if 'git_blob_sha1' in x:
            assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==x['git_blob_sha1']
    return len(rows)
def git(*args): return subprocess.check_output(['git',*args],cwd=R,text=True).strip()

assert git('rev-parse','HEAD')==BASE
assert not git('diff','--name-only')
assert not git('diff','--cached','--name-only')
assert not git('ls-files','.references')
assert len(list((R/'docs/zh-cn').rglob('*.md')))==393
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes()
for p in D.glob('*.py'): ast.parse(p.read_text('utf-8'),filename=str(p))

journal=[json.loads(x) for x in (D/'reading-progress.jsonl').read_text('utf-8').splitlines()]
batches=[]
for p in sorted(D.glob('reading-batch-*.json')): batches.extend(json.loads(p.read_bytes()))
assert journal==batches and len(journal)==len({x['id'] for x in journal})==90
assert all(x['observation'].strip() for x in journal)
old_journal=[json.loads(x) for x in (R/'research/reading/seed-vision-primary-v1.jsonl').read_text('utf-8').splitlines()]
def pages(rows,source,original=False):
    return sorted({r['page'] for r in rows if r['source']==source and
                   ('original' in r['status'] if original else r['status'] in ['text_read','text_and_original_read'])})
seed_new=pages(journal,'seedvl-v1.pdf');bagel_new=pages(journal,'bagel-v3.pdf')
assert seed_new==list(range(33,67)) and bagel_new==list(range(1,38))
seed_original_new=pages(journal,'seedvl-v1.pdf',True)
bagel_original_new=pages(journal,'bagel-v3.pdf',True)
assert seed_original_new==list(range(48,67))
assert bagel_original_new==[2,4,6,7,8,9,10,11,13,14,15,16,17,18,19,20,21,22,24,31,32,33,34,37]
seed_all=pages(old_journal+journal,'seedvl-v1.pdf')
seed_original_all=pages(old_journal+journal,'seedvl-v1.pdf',True)
assert seed_all==list(range(1,78)) and len(seed_original_all)==39
full_docs=[r['source'] for r in journal if r['status']=='full_text_read']
assert len(full_docs)==9
assert len([r for r in journal if r['status']=='deduplicated_against_previously_read_source'])==1

mechanisms=read(f'research/{N}/mechanisms-v2.json')
assert mechanisms['status']=='passed' and mechanisms['groups']==13
assert mechanisms['source_input_sha256']==record(D/'check-inputs.json')['sha256']
assert mechanisms['model_calls']==mechanisms['upstream_code_runs']==mechanisms['training_runs']==0
assert read(f'research/{N}/mechanisms-v1.status.json')['exit_code']==1
for label in ['mechanisms-v2','diagrams-v1']:
    assert read(f'research/{N}/{label}.status.json')['exit_code']==0
assert read(f'research/{N}/visual-inspection.json')['status']=='viewed_and_checked'
render=read(f'research/{N}/diagram-render.json')
for row in render['images']:
    actual=record(D/row['path'])
    assert actual['bytes']==row['bytes'] and actual['sha256']==row['sha256']

previous=read('research/manifests/seed-vision-primary-v1.json')
source_count=check(previous['primary_sources']+previous['derived_files'])
assert source_count==273
math_source_count=0
for name in ['seed-prover-primary-v1','seed-prover-search-v1']:
    m=read(f'research/manifests/{name}.json')
    math_source_count+=check(m['primary_sources']+m['derived_files'])
assert math_source_count==349
assert check(read('research/seed-prover-formal-v1/formal-lock.json')['files'])==14
lab_rows=read('research/seed-prover-formal-v1/lab-preservation.json')
assert check(lab_rows)==105
lab_counts=Counter('/'.join(x['path'].split('/')[:2]) for x in lab_rows)
assert lab_counts=={'labs/63-answer-verifiers':45,'labs/64-test-time-selection':60}
lab113=read('research/seed-vision-primary-v1/lab113-state-repair.json')
assert record(R/lab113['path'])['sha256']==lab113['after_sha256']

local_links=[]
for rel in [f'research/reading/{N}.md',f'research/{N}/adoption-next.md',f'research/{N}/experiment-design-addendum.md']:
    p=R/rel
    for target in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)',p.read_text('utf-8')):
        if target.startswith(('https://','http://','#')): continue
        assert (p.parent/target.split('#')[0]).exists(),(rel,target)
        local_links.append({'from':rel,'target':target})

papers=[
 {'name':'seedvl-v1','id':'2505.07062v1','pages':77,'text_pages_read':seed_all,
  'new_text_pages_read':seed_new,'original_pages_viewed':seed_original_all,'new_original_pages_viewed':seed_original_new,
  'unread_pages':[],'full_report_read':True,
  'inset_limits':['Figure2 small inset labels only selected fields','p59 draft photo layout and selected fields only','p60 receipt not exhaustively glyph-audited','p58 storyboard, not video playback']},
 {'name':'bagel-v3','id':'2505.14683v3','pages':37,'text_pages_read':bagel_new,
  'new_text_pages_read':bagel_new,'original_pages_viewed':bagel_original_new,'new_original_pages_viewed':bagel_original_new,
  'unread_pages':[],'full_report_read':True,
  'inset_limits':['Table12/13 full extracted text; no separate original image view credit','p24 static frames only; no video playback','All17 numbered figures and14 tables included; embedded/generated claims not independently fact-verified']}]
summary={
 'date':'2026-10-26','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'parent_commit':BASE,'status':'both_reports_and_selected_documents_read_implementation_pending','papers':papers,
 'new_paper_pages_actually_read':71,'cumulative_paper_pages_actually_read':114,
 'new_original_pages_actually_viewed':43,'cumulative_original_pages_actually_viewed':63,
 'new_pages_rendered':0,'inherited_pages_rendered':114,'journal_records':90,'inherited_journal_records':57,
 'unique_full_research_paper_completions_added':2,'new_Datawhale_credit':0,
 'new_full_text_documents':full_docs,'deduplicated_license_sources':1,
 'implementation_code_reading':'not_started','implementation_notebook_reading':'not_started',
 'mechanism_groups':13,'first_mechanism_attempt_failed':True,
 'first_failure_cause':'Invalid assumption that source caption implies scalar square count must differ from17; repaired our assertion, kept input and log.',
 'successful_mechanism_output':'mechanisms-v2.json','original_diagrams_rendered':2,'original_diagrams_actually_viewed':2,
 'upstream_code_runs':0,'model_calls':0,'training_runs':0,'GPU_runs':0,'weight_downloads':0,
 'dependency_installs':0,'paid_cloud_usage':0,'new_agents':0,'new_audio_listening':0,
 'formal_content':386,'navigation':7,'new_formal_pages':0,'docs_and_labs_changed':False,
 'Lab113_new_execution_credit':0,'prior_Lab113_README_hash_preserved':True,
 'prior_formal_files_rehashed':14,'prior_lab_files_rehashed':105,'prior_lab_file_distribution':dict(lab_counts),
 'prior_math_source_records_rehashed':349,'reused_vision_source_records_rehashed':273,
 'new_source_acquisitions':0,'source_snapshots_committed':False,
 'site_rebuild':False,'new_browser_or_preview':False,'public_release':False,'whole_goal_complete':False,
 'next':'Read selected pinned BAGEL implementation then formal family/paper pages and reuse Lab113; other family, Datawhale and whole-book gates remain.',
 'limits':['Full report reading does not imply linked bibliography/media/data/code were read or executed.',
           'Tiny inset scope and static-storyboard-only limits remain explicit.',
           'Manual grid enumeration yields17 with6/6/3/2, differing from response10/4/2/1 and caption failure classification; no official ground truth claimed.',
           'All arithmetic uses historical rounded source values or labelled constructed cases; not model reproduction.',
           'Figure-derived masks are not validated as production implementation.',
           'Saved configurations do not establish runtime overrides, full recovery or exact initialization provenance.']}
save(f'research/{N}/reading-summary.json',summary)
save(f'research/manifests/{N}.json',{'date':'2026-10-26','parent_commit':BASE,
 'source_manifest_reused':'research/manifests/seed-vision-primary-v1.json',
 'source_manifest_sha256':record(R/'research/manifests/seed-vision-primary-v1.json')['sha256'],
 'primary_sources':previous['primary_sources'],'derived_files':previous['derived_files'],
 'new_source_acquisitions':0,'source_snapshots_committed':False,
 'reading':summary,'journal':f'research/reading/{N}.jsonl'})
with (R/f'research/reading/{N}.jsonl').open('xb') as f: f.write((D/'reading-progress.jsonl').read_bytes())
save(f'research/{N}/mechanism-lock.json',{'script':record(D/'mechanism-checks.py'),
 'inputs':record(D/'check-inputs.json'),'results':[record(D/'mechanisms-v2.json')],
 'successful_logs':[record(D/'mechanisms-v2.log'),record(D/'mechanisms-v2.status.json')],
 'failed_logs':[record(D/'mechanisms-v1.log'),record(D/'mechanisms-v1.status.json')],
 'repair_record':record(D/'failure-repair.json'),
 'diagram_script':record(D/'render-check-diagrams.py'),
 'diagrams':[record(D/x['path']) for x in render['images']],
 'visual_inspection':record(D/'visual-inspection.json')})
save(f'research/{N}/preservation-check.json',{'baseline':BASE,'tracked_changes_before_maintenance':[],
 'docs_and_labs_unchanged_from_git_baseline':True,'prior_formal_files_rehashed':14,'prior_lab_files_rehashed':105,'prior_lab_file_distribution':dict(lab_counts),
 'prior_math_source_records_rehashed':349,'vision_source_records_rehashed':273,
 'Lab113_README_hash_preserved':record(R/lab113['path']),
 'upstream_snapshots_not_tracked':True,'local_markdown_links_checked':local_links})
save('research/seed-vision-reports-acceptance-v1.json',{'status':'report_reading_and_finite_checks_complete_implementation_and_formal_integration_pending',
 'summary':summary,'reading':f'reading/{N}.md','mechanisms':f'{N}/mechanisms-v2.json',
 'design':f'{N}/experiment-design-addendum.md','next':f'{N}/adoption-next.md',
 'full_reports_read':True,'implementation_audited':False,'formal_integration':False,'family_complete':False,
 'public_release':False,'whole_goal_complete':False})

paragraphs=[
 '**最新续作定位（Seed视觉两报告读齐）**：2026-10-26，Goal active，父ae74154e。本批补SeedVL33–66及BAGEL37页共71页；两报告累计114页全文、63原页（本批43）。90观察、2篇报告全文完成、9份文字/JSON全文与1重复许可映射；0Datawhale新增。正式386正文+7导航、docs/labs保持。详reading/seed-vision-reports-v1.md与seed-vision-reports-acceptance-v1.json。',
 '**实际检查**：13组原创CPU有限核查与2原创图查看通过；质数题唯一775×33=25575。数方块按手工转录两算法均17，分项6/6/3/2不同于模型10/4/2/1，保留与失败图注的差异；首次错误断言及修复日志保留。BAGEL两14槽mask按图392格一致，未冒充生产实现。273视觉源/派生、349旧数学源、14正式文件、105个Lab63/64文件及Lab113 README摘要保持。',
 '**直接下一与边界**：按seed-vision-reports-v1/adoption-next.md接固定BAGEL采用源码/Notebook、配置覆盖与评分范围，再做专题/带读并复用1617/Lab113；不能再按旧缺页重复计信用。微小收据字段/静态分镜等阅读边界保留，0上游代码运行/模型/训练/权重/安装/GPU/云费/新代理/试听/预览。其余Seed/家族17方向/Datawhale和全书性能/公开终验继续，私有备份，未complete。']
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    before=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==before
    at=before.index(b'\n')+1
    block=('\n'+'\n\n'.join('> '+x for x in paragraphs)+'\n\n').encode('utf-8')
    (R/rel).write_bytes(before[:at]+block+before[at:])
rel='research/implementation-log.md';before=(D/'before'/rel).read_bytes()
assert (R/rel).read_bytes()==before
(R/rel).write_bytes(before+('\n\n## 2026-10-26：Seed视觉两报告通读与案例复算\n\n'+'\n'.join('- '+x for x in paragraphs)+'\n').encode('utf-8'))
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes()
assert (R/rel).read_bytes()==raw
text=raw.decode('utf-8');obj=json.loads(text)
seed=next(x for x in obj['families'] if x['family']=='Seed');old_seed=copy.deepcopy(seed)
seed['state']='prior_formal_groups_checked_SeedVL_BAGEL_reports_read_selected_implementation_pending'
seed['next']='接seed-vision-reports-v1/adoption-next.md：两报告已全文，固定文档/配置已读；只接采用源码/Notebook与评分路径，再正式专题/带读并复用Lab113。其他Seed/家族17方向/Datawhale与全书终验继续。'
entry=next(x for x in seed['entries'] if x['name']=='Seed1.5-VL与统一多模态BAGEL')
entry['state']='SeedVL_77_of_77_BAGEL_37_of_37_reports_read_9_documents_read_implementation_pending'
entry['next']=seed['next']
seed['reading_records'] += [f'reading/{N}.md',f'reading/{N}.jsonl']
seed['seed_vision_full_reports_checkpoint']={
 'reading':f'reading/{N}.md','manifest':f'manifests/{N}.json','acceptance':'seed-vision-reports-acceptance-v1.json',
 'SeedVL_text_pages':77,'BAGEL_text_pages':37,'new_read_pages':71,'cumulative_original_pages':63,
 'observations':90,'new_full_paper_completions':2,'new_Datawhale_credit':0,'new_full_text_documents':9,
 'deduplicated_license_sources':1,'mechanism_groups':13,'original_diagrams_viewed':2,
 'implementation_audited':False,'formal_integration':False,'family_complete':False,'public_release':False}
pos=text.index('"family": "Seed"');start=text.rfind('{',0,pos)
decoded,length=json.JSONDecoder().raw_decode(text[start:]);assert decoded==old_seed
oldblock=text[start:start+length];nl='\r\n' if '\r\n' in oldblock else '\n'
prefix=text[text.rfind('\n',0,start)+1:start];assert not prefix.strip()
lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines()
replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:])
(R/rel).write_bytes((text[:start]+replacement+text[start+length:]).encode('utf-8'))
assert json.loads((R/rel).read_bytes())==obj
print(json.dumps({'status':'reports_reading_sealed','new_read_pages':71,'cumulative_read_pages':114,
 'new_original_pages':43,'cumulative_original_pages':63,'observations':90,'mechanism_groups':13,
 'new_full_paper_completions':2,'implementation_audited':False,'public_release':False}))
