"""Aggregate only final-production evidence; no gate is inferred from intent."""
from pathlib import Path
import hashlib,json,re,subprocess,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
def read(name):return json.loads((D/name).read_bytes())
def record(p):
    raw=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def check(rows):
    for row in rows:
        raw=(R/row['path']).read_bytes();assert hashlib.sha256(raw).hexdigest()==row['sha256'],row['path']
        if 'bytes' in row:assert len(raw)==row['bytes']
    return len(rows)
assert check(read('lab-preservation.json'))==105
sources=0
for name in ['seed-prover-primary-v1','seed-prover-search-v1']:
    m=json.loads((R/f'research/manifests/{name}.json').read_bytes());sources+=check(m['primary_sources']+m['derived_files'])
assert sources==349
for name in ['tests-v1','tests-v2','build-v1','build-v2','build-v3','oracles-v1','js-check-v1']:
    assert read(name+'.status.json')['exit_code']==0,name
assert '# tests 448' in (D/'tests-v2.log').read_text('utf-8')
assert '# fail 0' in (D/'tests-v2.log').read_text('utf-8')
content=read('content-check-v2.json');assert content['passed'] and content['markdown_files']==393
assert content['kinds']=={'course':180,'navigation':7,'lab':70,'model':56,'paper':79,'resource':1}
for page in content['pages']:
    check([{'path':page['file'],'bytes':page['bytes'],'sha256':page['sha256']}])
proof=read('browser-proof-v2.json');assert proof['passed'] and proof['cases']==7 and proof['states']==26
assert len(proof['rows'])==26 and proof['keyboard_focus']['active']
budget_cases=budget_states=0
for strategy in ['forward','best_first','repair','lemmas']:
    result=read(f'browser-budget-{strategy}-v2.json');assert result['passed']
    assert len(result['rows'])==result['prefix_states'];budget_cases+=result['cases'];budget_states+=result['prefix_states']
assert budget_cases==48 and budget_states==412
layout=read('browser-layout-v2.json');assert layout['passed'] and layout['layout_combinations']==24
assert layout['answers_opened']==18 and layout['bookmarks_restored']==3
for row in layout['rows']:
    if 'metrics' not in row:continue
    assert row['metrics']['document']<=row['width']+1
    assert all(w['font']=='22px' and w['scroll']<=w['width']+1 for w in row['metrics']['widgets'])
reader=read('browser-reader-v2.json');assert reader['passed'] and reader['code_copies']==reader['downloads']==1
assert len(reader['search_queries'])==3 and len(reader['crosslinks'])==5 and reader['favorites']==3
for query,suffix in zip(reader['search_queries'],['models/seed-formal-math','papers/seed-prover','papers/seed-prover-15']):
    assert any(x['href'].split('#')[0]=='/llm-from-zero/zh-cn/'+suffix for x in query['options'])
clean=read('browser-clean-v2.json');assert clean['passed'] and clean['display_formulas']==5
assert len(clean['anchors'])==2 and all(-10<=x['top']<200 for x in clean['anchors'])
anchors=read('browser-anchor-final-v1.json');assert anchors['passed'] and anchors['actual_anchor_navigations']==4
assert all(x['tag']=='DIV' and x['childLoaded'] and -10<=x['top']<200 for x in anchors['rows'])
runtime=read('browser-runtime-final-v1.json');assert runtime['passed'] and not runtime['unexpected_failed_requests']
assert not runtime['audit']['errors'] and not runtime['audit']['consoleErrors']
download=read('download-check-v2.json');assert download['passed'] and download['zip_members']==37
assert download['http']['sha256']=='0d6642338a6c253463b7aaebd3832108253826cecb6bd04e539b6aab19e0a642'
check(download['files'])
visual=read('visual-review.json');assert visual['passed'] and not visual['all_generated_images_claimed_viewed']
assert all((R/p).is_file() for p in visual['images_actually_viewed'])
current_files=[
 'docs/.vitepress/theme/components/ProofDependencyLab.vue','docs/.vitepress/theme/components/ProofBudgetLab.vue',
 'docs/.vitepress/theme/components/proof-lab.css','docs/.vitepress/theme/utils/proof-lab.mjs',
 'docs/.vitepress/theme/data/proof-lab.json','tests/proof-lab.test.mjs',
 'docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json',
 'docs/zh-cn/models/seed-formal-math.md','docs/zh-cn/papers/seed-prover.md','docs/zh-cn/papers/seed-prover-15.md',
 'docs/zh-cn/course/11-reinforcement/answer-verifiers.md','docs/zh-cn/course/11-reinforcement/test-time-compute.md',
 'docs/public/labs/proof-search/proof-search-v1.zip']
out={'passed':True,'final_source_files':[record(R/p) for p in current_files],
 'formal_content':386,'navigation':7,'kinds':content['kinds'],'strict_formulas':5,'local_links':13,
 'tests':448,'proof_cases':7,'proof_states':26,'budget_cases':48,'budget_prefix_states':412,
 'layout_combinations':24,'answers':18,'reading_positions':3,'favorites':3,'search_queries':3,'crosslinks':5,
 'actual_anchor_positions':clean['anchors'],'actual_anchor_navigations':4,'copied_code_blocks':1,'browser_downloads':1,
 'canonical_package_sha256':download['http']['sha256'],'package_members':37,
 'protected_lab_files':105,'prior_source_records':349,
 'initial_countermodel_label_and_font_issue_fixed':True,'async_anchor_issue_fixed_with_static_parent':True,
 'initial_preview_startup_connection_failure_preserved':True,
 'large_chunk_warning_present':True,'whole_book_performance_acceptance':False,
 'new_paper_credit':0,'new_Datawhale_credit':0,'Lean_compilations':0,'model_calls':0,'training_runs':0,
 'public_release':False,'whole_goal_complete':False}
with (D/'final-evidence.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in out.items() if k!='final_source_files'},ensure_ascii=False,indent=2))
