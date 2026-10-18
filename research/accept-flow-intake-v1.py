"""Accept actual primary reading, candidate sections1-2 and finite A evidence only."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
PARENT='08bd61ddda0435243ea7e0751915ee9ee5b1d648'
LAB='labs/111-flow-matching/'
CANDIDATE='research/reading/multimodal-flow-course-candidate.md'
BASE='.references/multimodal-flow/primary-v1/'
OUT='research/flow-intake-acceptance-v1.json'
assert not (ROOT/OUT).exists()

def raw(p):return (ROOT/p).read_bytes()
def read(p):return json.loads(raw(p))
def sha(b):return hashlib.sha256(b).hexdigest()
def ident(p):
    b=raw(p);return dict(path=p,bytes=len(b),sha256=sha(b))
def verify(r):assert ident(r['path'])=={k:r[k] for k in ('path','bytes','sha256')},r['path']
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT)
def old(p):return git('show',PARENT+':'+p)
def paths(*args):return set(filter(None,git(*args).decode('utf-8').split('\0')))

assert git('rev-parse','HEAD').decode().strip()==PARENT
assert not git('diff','--cached','--name-only')
mutable={'HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md'}
prior_name='research/dit-formal-acceptance-v1.json'
prior=read(prior_name)
preserved={r['path']:r for r in prior['prior_bound_files_preserved']+prior['files']+[ident(prior_name)] if r['path'] not in mutable}
for r in preserved.values():verify(r)
assert raw('research/implementation-log.md').startswith(old('research/implementation-log.md'))
assert raw('docs/.vitepress/theme/data/catalog.json')==old('docs/.vitepress/theme/data/catalog.json')
assert not (ROOT/'docs/zh-cn/course/16-multimodal/flow-matching.md').exists()
catalog=read('docs/.vitepress/theme/data/catalog.json')
assert len(catalog)==246 and sum(p['kind']!='navigation' for p in catalog)==239

paper_manifest=read('research/manifests/multimodal-flow-primary-v1.json')
code_manifest=read('research/manifests/multimodal-flow-code-v1.json')
outputs=read('research/manifests/multimodal-flow-notebook-outputs-v1.json')
assert paper_manifest['complete'] and code_manifest['complete']
assert paper_manifest['paper_pages']==28 and paper_manifest['model_runs']==code_manifest['model_runs']==0
assert len(paper_manifest['files'])==1 and len(code_manifest['files'])==13
assert paper_manifest['commit']==code_manifest['commit']=='11568d37f8d5a080e12aa7b5305d9c35ae07d136'
for r in paper_manifest['files']+paper_manifest['derived']+code_manifest['files']+outputs['files']:verify(r)
assert not paper_manifest['failures'] and not code_manifest['failures']
tree={r['path']:r for r in read(BASE+'tree.json')['tree'] if r['type']=='blob'}
for r in code_manifest['files']:
    b=raw(r['path'])
    assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==r['blob_sha']==tree[r['upstream_path']]['sha']
assert sha(raw(BASE+'repo/examples/2d_flow_matching.ipynb'))==outputs['source_notebook_sha256']
assert len(outputs['files'])==5 and sum(r['path'].endswith('.png') for r in outputs['files'])==2

ledger=read('research/reading/multimodal-flow-primary-v1-ledger.json')
verify(ledger['paper']['source']);verify(ledger['research_note'])
assert ledger['paper']['complete_pdf_read'] and not ledger['paper']['authors_tables_are_project_results']
assert [p['page'] for p in ledger['paper']['pages']]==list(range(1,29))
for p in ledger['paper']['pages']:
    verify(p['text']);verify(p['image'])
    assert p['state']=='text_and_rendered_page_read' and p['observation'] and p['text_tool']
assert ledger['full_text_files']==12 and ledger['full_text_lines']==1532
assert ledger['notebook_cell_sources_read']==22 and ledger['notebook_source_lines']==213
assert not ledger['new_Datawhale_reading_credit'] and not ledger['new_other_paper_body_credit']
assert len(ledger['code_records'])==13
for r in ledger['code_records']:
    verify(r['source']);assert r['observation'] and not r['execution']
texts=[r for r in ledger['code_records'] if r['state']=='full_text_read']
assert len(texts)==12 and sum(r['lines'][1] for r in texts)==1532
nb_record=next(r for r in ledger['code_records'] if r['state']=='all_22_cell_sources_read')
nb=read(BASE+'repo/examples/2d_flow_matching.ipynb')
assert len(nb['cells'])==22 and sum(len(''.join(c['source']).splitlines()) for c in nb['cells'])==213
assert nb_record['saved_output_images_viewed'] and not nb_record['saved_outputs_are_project_runs']

numerical=read(LAB+'results/a-foundations-v1.json')
verify(numerical['script'])
for r in numerical['sources']:verify(r)
assert numerical['passed'] and len(numerical['checks'])==11 and all(c['passed'] for c in numerical['checks'])
assert numerical['model_runs']==numerical['optimizer_steps']==numerical['network_calls']==0
assert not numerical['GPU_used'] and not numerical['old_checks_rerun'] and not numerical['upstream_saved_logs_are_this_run']
cases={c['name']:c['result'] for c in numerical['checks']}
assert cases['affine_pair_and_MSE']['mean_loss']==.75
assert cases['conditional_mean_loss_decomposition']['irreducible_variance']==3
assert cases['straight_conditionals_do_not_make_one_step_marginal']['one_Euler_step']==[2.0,-1.0]
assert cases['straight_conditionals_do_not_make_one_step_marginal']['exact_endpoint']==[3.0,0.0]
assert cases['Gaussian_mass_conservation']['max_absolute_residual']<1e-8
assert cases['paper_score_sign_audit']['velocity_from_affine_path']==1.3125
assert not cases['paper_score_sign_audit']['historical_training_code_checked']
assert cases['upstream_notebook_density_label']['density_exact']=='81/3200'
assert len(cases['steps_versus_NFE'])==12

static=read('research/flow-candidate-static-v1.json')
verify(static['candidate'])
assert (static['completed_sections'],static['subsections'],static['math'],static['display_math'],static['tables'],static['sources'])==(2,28,146,33,1,3)
assert not static['warnings'] and static['formal_page_absent']
review=read('research/reading/multimodal-flow-author-review-sections12-v1.json')
verify(review['candidate'])
assert review['full_candidate_text_read_tool']=='2d42a9' and review['corrections_after_review']==0
assert not review['independent_review'] and not review['whole_chapter_complete'] and not review['formal_page_review']
for link in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)',raw(LAB+'README.md').decode()):
    if not link.startswith(('http://','https://')):assert (ROOT/LAB/link).exists(),link
suffix=raw('HANDOFF.md').split('下方保留历史迁移记录。'.encode(),1)[1]
assert len(suffix)==12558 and sha(suffix)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'

new={LAB+p for p in ['README.md','a_foundations.py','results/a-foundations-v1.json']}
new|={'research/'+p for p in [
 'accept-flow-intake-v1.py','acquire-flow-primary-v1.py','acquire-flow-code-v1.py','check-flow-candidate-v1.mjs','flow-candidate-static-v1.json',
 'manifests/multimodal-flow-primary-v1.json','manifests/multimodal-flow-code-v1.json','manifests/multimodal-flow-notebook-outputs-v1.json',
 'reading/multimodal-flow-author-review-sections12-v1.json','reading/multimodal-flow-course-candidate.md',
 'reading/multimodal-flow-intake-v1.md','reading/multimodal-flow-primary-v1.md','reading/multimodal-flow-primary-v1-ledger.json']}
assert paths('ls-files','--others','--exclude-standard','-z')==new
assert paths('diff','--name-only','-z')==mutable
files=sorted(new|mutable)
report={
 'created_at':datetime.now(timezone.utc).isoformat(),'parent':PARENT,'goal_status':'active',
 'previous_goal_turn_classification':'progress','current_goal_turn_classification':'progress',
 'scope':'FM v2 whole-paper reading, selected later Guide source/Notebook reading, original finite A checks, candidate sections1-2',
 'paper_read':{'version':'arXiv2210.02747v2 Preprint','pages_text_and_images':28,'manifest':ident('research/manifests/multimodal-flow-primary-v1.json')},
 'code_read':{'repository':code_manifest['repository'],'commit':code_manifest['commit'],'full_text_files':12,'full_text_lines':1532,
              'notebook_cells':22,'notebook_source_lines':213,'notebook_saved_text_outputs_read':3,'notebook_saved_images_viewed':2,
              'whole_repository_read':False,'notebook_executed':False},
 'reading_ledger':ident('research/reading/multimodal-flow-primary-v1-ledger.json'),
 'candidate':ident(CANDIDATE),'sections_completed':2,'subsections':28,
 'static':ident('research/flow-candidate-static-v1.json'),'static_tool':'6c9c29',
 'author_review':ident('research/reading/multimodal-flow-author-review-sections12-v1.json'),'author_review_tool':'2d42a9',
 'numerical':ident(LAB+'results/a-foundations-v1.json'),'numerical_tool':'3b7a21','numerical_readback_tool':'4418b7','finite_checks_passed':11,
 'model_runs':0,'optimizer_steps':0,'GPU_used':False,'historical_experiment_execution_verified':False,
 'source_discrepancies_recorded':['paper score signs vs definition and probability-flow equation','Notebook density comment vs generator scale','setup classifier vs explicit license'],
 'new_Datawhale_reading_credit':False,'new_independent_review':False,
 'formal1615':False,'site_content_pages':239,'site_navigation_pages':7,'site_build_or_browser_rerun':False,
 'private_repo_check_tool':'372672','public_release':False,
 'pending':['RF paper and author code','Guide continuous theory adopted sections','sections3-8 and six full answers',
            'original Lab111 materials and full A/B/C/D designs','interactions and formal1615 integration/browser validation',
            'remaining multimodal,part17,families,paper/blog and Datawhale reading, complete first-edition public release'],
 'handoff_history':dict(bytes=len(suffix),sha256=sha(suffix)),
 'prior_bound_files_preserved':list(preserved.values()),'files':[ident(p) for p in files],
 'staged_validation':{'expected_files_with_receipt':len(files)+1,'require_index_exact_bytes':True}}
(ROOT/OUT).write_bytes((json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode())
print(json.dumps({'accepted':True,'files_including_receipt':len(files)+1,'prior_files_preserved':len(preserved),
                  'paper_pages_read':28,'source_text_files_read':12,'notebook_cells_read':22,'finite_checks':11,
                  'candidate_subsections':28,'formal1615':False},ensure_ascii=False))
