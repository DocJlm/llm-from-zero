"""Accept Lab110 original materials and complete B design, with model jobs unstarted."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
LAB='labs/110-diffusion-transformer/'
PARENT='c62f5b786919d956155077ddf6d3302b2aa3a305'
OUT=ROOT/'research/dit-b-design-acceptance-v1.json'
assert not OUT.exists()

def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def ident(p):
    b=(ROOT/p).read_bytes();return {'path':p,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def verify(row):assert ident(row['path'])=={k:row[k] for k in ('path','bytes','sha256')},row['path']
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT)

assert git('rev-parse','HEAD').decode().strip()==PARENT
assert not git('diff','--cached','--name-only')
mutable={'HANDOFF.md','research/implementation-log.md','research/curriculum-multimodal.md',
         'research/reading/multimodal-dit-intake-v1.md',LAB+'README.md'}
prior_name='research/dit-section7-acceptance-v1.json';prior=read(prior_name)
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved']+[ident(prior_name)] if r['path'] not in mutable}
for row in preserved.values():verify(row)
verify(prior['candidate'])
assert not (ROOT/'docs/zh-cn/course/16-multimodal/diffusion-transformer.md').exists()

material=read(LAB+'results/materials-first-v1/report.json')
visual=read(LAB+'results/materials-first-v1/visual-v2.json')
design=read('research/dit-b-design-check-v1.json')
contract=read(LAB+'b-artifact-contract-v1.json')
plan=read(LAB+'b-plan-v1.json')
for row in material['sources']+material['artifacts']+visual['prior_files_preserved']+[visual['new_contact']]+design['sources']+[design['script']]+contract['sources']:verify(row)
assert material['passed'] and len(material['checks'])==11
assert all(c['passed'] for c in material['checks'])
assert material['model_runs']==material['training_updates']==0 and material['gpu_used'] is False
assert design['passed'] and len(design['checks'])==9 and all(c['passed'] for c in design['checks'])
assert design['model_instances']==design['training_updates']==0 and design['gpu_used'] is False
assert design['material_checks_rerun'] is False and visual['material_checks_rerun'] is False
assert len(visual['prior_files_preserved'])==16 and len(list((ROOT/LAB/'results/materials-first-v1').iterdir()))==18
assert len(plan['jobs'])==419 and len(plan['aliases'])==3
assert all(j['status']=='not_started' and j['actual_results'] is None for j in plan['jobs'])
assert plan['runtime_gate_satisfied'] is False and contract['execution']['full_runner_present'] is False
assert not (ROOT/LAB/'results/b-runs-v1').exists()

marker='下方保留历史迁移记录。'.encode('utf-8')
suffix=(ROOT/'HANDOFF.md').read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
for f in ['README.md','B_SPEC_V1.md','B_NUMERIC_DETAILS_V1.md']:
    p=ROOT/LAB/f
    for link in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)',p.read_text(encoding='utf-8')):
        if not link.startswith(('https://','http://')):assert (p.parent/link).exists(),link

new={LAB+x for x in ['B_INPUTS_V1.md','B_SPEC_V1.md','B_NUMERIC_DETAILS_V1.md',
      'b-inputs-v1.json','b-layout-v1.json','b-plan-v1.json','b-artifact-contract-v1.json',
      'b_design.py','b_materials.py','b_materials_visual_v2.py','b_contract.py']}
new|={p.relative_to(ROOT).as_posix() for p in (ROOT/LAB/'results/materials-first-v1').iterdir() if p.is_file()}
new|={'research/check-dit-b-design-v1.py','research/dit-b-design-check-v1.json',
      'research/reading/multimodal-dit-b-design-review-v1.md','research/accept-dit-b-design-v1.py'}
untracked=set(git('ls-files','--others','--exclude-standard','-z').decode('utf-8').strip('\0').split('\0'))
changed=set(git('diff','--name-only','-z').decode('utf-8').strip('\0').split('\0'))
assert untracked==new,{'unexpected':sorted(untracked-new),'missing':sorted(new-untracked)}
assert changed==mutable,{'unexpected':sorted(changed-mutable),'missing':sorted(mutable-changed)}
files=sorted(new|mutable)
report={
  'created_at':datetime.now(timezone.utc).isoformat(),'parent':PARENT,'goal_status':'active',
  'previous_goal_turn_classification':'progress','current_goal_turn_classification':'progress',
  'scope':'Lab110 original 512-image materials and complete B experimental design',
  'B_design_complete':True,'B_runtime_verified':False,'candidate_unchanged':prior['candidate'],
  'materials':{'report':ident(LAB+'results/materials-first-v1/report.json'),'generation_tool':'53413e',
               'checks':11,'templates':512,'split_counts':{'train':288,'dev':96,'combination_holdout':128},
               'visual_patch':ident(LAB+'results/materials-first-v1/visual-v2.json'),
               'visual_patch_tool':'ca98cc','original_display_clipping_preserved':True,
               'adopted_images_viewed':['contact-v2.png','variants.png','controls.png'],'model_images':0},
  'B':{'spec':ident(LAB+'B_SPEC_V1.md'),'numeric_details':ident(LAB+'B_NUMERIC_DETAILS_V1.md'),
       'layout':ident(LAB+'b-layout-v1.json'),'plan':ident(LAB+'b-plan-v1.json'),
       'artifact_contract':ident(LAB+'b-artifact-contract-v1.json'),
       'numeric_details_jointly_required':True,'old_spec_and_contract_not_rewritten':True,
       'check':ident('research/dit-b-design-check-v1.json'),'check_tool':'933a6a','report_read_tool':'494080',
       'finite_design_check_groups':9,'new_numeric_details_not_claimed_tested_by_prior_report':True,
       'models':15,'jobs':419,'aliases':3,'all_jobs_not_started':True,'actual_results':None,
       'runtime_gate_satisfied':False,'full_runner_present':False,'totals':plan['totals']},
  'author_review':{'note':ident('research/reading/multimodal-dit-b-design-review-v1.md'),
                   'full_spec_sections1_5':'7a7875','full_spec_sections6_10':'619ad0',
                   'full_spec_sections11_15':'13c6b9','numeric_details_and_reader_entry':'312764',
                   'contract_read_tools':['13c6b9','312764'],'independent_review':False},
  'new_primary_source_reading_credit':False,'new_model_instances':0,'new_training_updates':0,
  'weights_or_external_dataset_downloaded':False,'gpu_used':False,'old_A_checks_rerun':False,
  'formal_1614':False,'site_content_pages':238,'site_navigation_pages':7,
  'frontend_changed':False,'full_site_build_run':False,'browser_review_run':False,'public_release':False,
  'pending':['C author protocol and artifact availability','D CPU to multi-GPU resources and recovery',
             'section8 and six full answers','six interactions','full chapter and formal site acceptance',
             'remaining book and public release'],
  'handoff_history':{'bytes':len(suffix),'sha256':hashlib.sha256(suffix).hexdigest()},
  'prior_bound_files_preserved':list(preserved.values()),'files':[ident(p) for p in files],
  'staged_validation':{'expected_files_with_receipt':len(files)+1,'require_index_exact_bytes':True}}
OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
print(json.dumps({'accepted':True,'prior_files_preserved':len(preserved),'files_including_receipt':len(files)+1,
                  'B_design_complete':True,'runtime_gate':False,'all_jobs_not_started':True},ensure_ascii=False))
