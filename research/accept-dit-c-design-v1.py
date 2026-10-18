"""Accept Lab110 C sources, complete design, finite checks and selected classmap errata."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,subprocess

ROOT=Path(__file__).resolve().parents[1]
LAB='labs/110-diffusion-transformer/'
PARENT='3805628589ef48fe06d0c104e7bae70429d0811c'
OUT=ROOT/'research/dit-c-design-acceptance-v1.json'
assert not OUT.exists()
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def ident(p):
    b=(ROOT/p).read_bytes();return {'path':p,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def verify(row):assert ident(row['path'])=={k:row[k] for k in ('path','bytes','sha256')},row['path']
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT)

assert git('rev-parse','HEAD').decode().strip()==PARENT
assert not git('diff','--cached','--name-only')
mutable={'HANDOFF.md','research/implementation-log.md','research/curriculum-multimodal.md',
         'research/reading/multimodal-dit-intake-v1.md',LAB+'README.md',
         'labs/109-latent-image-generation/README.md','THIRD_PARTY_NOTICES.md'}
prior_name='research/dit-b-design-acceptance-v1.json';prior=read(prior_name)
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved']+[ident(prior_name)] if r['path'] not in mutable}
for row in preserved.values():verify(row)
verify(prior['candidate_unchanged'])
for name in ['research/implementation-log.md','THIRD_PARTY_NOTICES.md']:
    assert (ROOT/name).read_bytes().startswith(git('show',PARENT+':'+name))
old=git('show',PARENT+':labs/109-latent-image-generation/README.md')
new=(ROOT/'labs/109-latent-image-generation/README.md').read_bytes()
first,rest=old.split(b'\n',1);assert new.startswith(first+b'\n') and new.endswith(rest)
assert '类别映射补充'.encode('utf-8') in new[:-len(rest)]

for name in ['multimodal-dit-c-sources-v1.json','multimodal-dit-c-assets-v1.json','multimodal-dit-c-labels-v1.json']:
    manifest=read('research/manifests/'+name)
    for row in manifest['files']:verify(row)
acq=read('research/manifests/multimodal-dit-c-sources-v1.json')
assets=read('research/manifests/multimodal-dit-c-assets-v1.json')
assert acq['complete'] and assets['complete'] and not acq['failures']
assert acq['weight_body_bytes_read']==assets['asset_body_bytes_read']==0
assert len(acq['large_asset_heads'])==6 and len(assets['heads'])==3
assert all(r['status']==200 and r['body_bytes_read']==0 for r in acq['large_asset_heads']+assets['heads'])
ledger=read('research/reading/multimodal-dit-c-sources-ledger-v1.json');verify(ledger['note']);verify(ledger['catalog'])
for row in ledger['sources']:verify(row['source'])
assert sum(r.get('unique_lines_read',0) for r in ledger['sources'])==2533
assert len(ledger['sources'])==17 and ledger['linked_VAE_images_viewed']==0
assert ledger['acquisition_session']=={'id':94705,'terminal_tool':'ef18a1','exit_code':0}
assert not ledger['new_full_paper_read_credit'] and not ledger['new_full_datawhale_tutorial_credit']

check=read(LAB+'results/c-design-first-v1/report.json')
for row in check['sources']+check['artifacts']+[check['extracted_source']]:verify(row)
assert check['passed'] and len(check['checks'])==8 and all(c['passed'] for c in check['checks'])
assert check['model_instances']==check['model_weight_loads']==check['training_updates']==check['feature_extractions']==0
assert not check['TensorFlow_imported'] and not check['gpu_used'] and not check['old_A_or_B_checks_rerun']
assert check['real_image_metrics'] is None
plan=read(LAB+'c-plan-v1.json');contract=read(LAB+'c-contract-v1.json')
for row in contract['bindings']+[plan['spec'],plan['sources']]:verify(row)
assert len(plan['jobs'])==54 and all(j['status']=='not_started' and j['actual_results'] is None for j in plan['jobs'])
assert contract['definition_complete_within_C'] and not contract['runtime_satisfied'] and not contract['full_runner_present']
assert all(not g['definition_complete'] and not g['runtime_satisfied'] for g in contract['cross_D_gates'])
catalog=read(LAB+'c-sources-v1.json')
for pair in catalog['software_licenses']:
    verify(pair['source']);verify(pair['copy']);assert (ROOT/pair['source']['path']).read_bytes()==(ROOT/pair['copy']['path']).read_bytes()
labels=read('research/manifests/multimodal-dit-c-labels-v1.json')
assert [r['class_id'] for r in labels['selected'] if not r['synset_matches']]==[360,417]
assert labels['publisher_MD5_verified'] and labels['image_data_downloaded'] is False
label_file=ROOT/'.references/multimodal-dit/c-labels-v1/imagenet_class_index.json'
assert label_file.stat().st_size==35363 and hashlib.md5(label_file.read_bytes()).hexdigest()=='c2c37ea517e94d9795004a39431a14cb'

marker='下方保留历史迁移记录。'.encode('utf-8');suffix=(ROOT/'HANDOFF.md').read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
assert not (ROOT/'docs/zh-cn/course/16-multimodal/diffusion-transformer.md').exists()
assert not (ROOT/LAB/'results/c-runs-v1').exists()
for file in [LAB+'README.md',LAB+'C_SPEC_V1.md',LAB+'C_INPUT_DETAILS_V1.md',LAB+'C_SOURCES_V1.md',
             'labs/109-latent-image-generation/README.md']:
    p=ROOT/file
    for link in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)',p.read_text(encoding='utf-8')):
        if not link.startswith(('http://','https://')):assert (p.parent/link).exists(),(file,link)

new={LAB+x for x in ['C_SPEC_V1.md','C_INPUT_DETAILS_V1.md','C_SOURCES_V1.md',
      'c-sources-v1.json','c-plan-v1.json','c-contract-v1.json','c_design.py','c_verify_design_v1.py']}
new|={p.relative_to(ROOT).as_posix() for d in ['results/c-design-first-v1','licenses'] for p in (ROOT/LAB/d).iterdir() if p.is_file()}
new|={'research/'+x for x in ['acquire-dit-c-sources-v1.py','acquire-dit-c-assets-v1.py','acquire-dit-c-labels-v1.py',
      'record-dit-c-reading-v1.py','accept-dit-c-design-v1.py']}
new|={'research/manifests/'+x for x in ['multimodal-dit-c-sources-v1.json','multimodal-dit-c-assets-v1.json','multimodal-dit-c-labels-v1.json']}
new|={'research/reading/'+x for x in ['multimodal-dit-c-sources-v1.md','multimodal-dit-c-sources-ledger-v1.json',
      'multimodal-imagenet-classmap-errata-v1.md','multimodal-dit-c-design-review-v1.md']}
untracked=set(git('ls-files','--others','--exclude-standard','-z').decode('utf-8').strip('\0').split('\0'))
changed=set(git('diff','--name-only','-z').decode('utf-8').strip('\0').split('\0'))
assert untracked==new,{'unexpected':sorted(untracked-new),'missing':sorted(new-untracked)}
assert changed==mutable,{'unexpected':sorted(changed-mutable),'missing':sorted(mutable-changed)}
files=sorted(new|mutable)
report={'created_at':datetime.now(timezone.utc).isoformat(),'parent':PARENT,'goal_status':'active',
  'previous_goal_turn_classification':'progress','current_goal_turn_classification':'progress',
  'scope':'Lab110 complete C design, bounded primary-source reading, finite ADM helpers and selected label errata',
  'C_design_complete':True,'C_runtime_verified':False,
  'candidate_unchanged':prior['candidate_unchanged'],'B_frozen_design_and_results_preserved':True,
  'reading':{'ledger':ident('research/reading/multimodal-dit-c-sources-ledger-v1.json'),'record_tool':'c9029c',
             'recorded_sources':17,'direct_lines_read':2533,'duplicate_card_text_lines_mapped':83,
             'Keras_source_lines_read':24,'new_full_paper_credit':False,'new_full_Datawhale_credit':False},
  'source_asset_check':{'weight_reference_and_feature_graph_body_bytes_read':0,'HEAD_responses_200':9,
                       'downloaded_weights_or_real_images':False,'VAE_card_images_viewed':0},
  'C':{'spec':ident(LAB+'C_SPEC_V1.md'),'input_details':ident(LAB+'C_INPUT_DETAILS_V1.md'),
       'source_notice':ident(LAB+'C_SOURCES_V1.md'),'plan':ident(LAB+'c-plan-v1.json'),
       'contract':ident(LAB+'c-contract-v1.json'),'input_details_jointly_required':True,
       'jobs':54,'all_not_started':True,'actual_results':None,'runtime_gate_satisfied':False,
       'D_resource_gate_definitions_pending':True,'totals':plan['totals']},
  'finite_checks':{'report':ident(LAB+'results/c-design-first-v1/report.json'),'execution_tool':'f80df7',
                   'results_read_tool':'e76ac0','groups':8,'model_instances':0,'TensorFlow_imported':False,
                   'real_feature_extractions':0,'old_A_B_rerun':False,'new_input_details_not_claimed_previously_tested':True},
  'author_review':{'note':ident('research/reading/multimodal-dit-c-design-review-v1.md'),
                   'full_spec_tools':['2689b5','e7eeb9','e76ac0'],'input_details_and_contract_tool':'ec1056',
                   'independent_review':False},
  'classmap_errata':{'note':ident('research/reading/multimodal-imagenet-classmap-errata-v1.md'),
                     'conflicting_ids':[360,417],'verification_tools':['985e88','060589'],
                     'Lab109_four_selected_ids_rechecked_match':True,'Lab109_reader_notice_only':True,
                     'old_upstream_table_and_frozen_designs_preserved':True},
  'formal_1614':False,'site_content_pages':238,'site_navigation_pages':7,'frontend_changed':False,
  'full_site_build_run':False,'browser_review_run':False,'new_model_training':False,'gpu_used':False,'public_release':False,
  'pending':['D CPU to multi-GPU resource and recovery design','C cross-D resource gate definitions',
             'A reader entry and section8','six full answers and six interactions',
             'full chapter and formal site acceptance','remaining book and public release'],
  'handoff_history':{'bytes':len(suffix),'sha256':hashlib.sha256(suffix).hexdigest()},
  'prior_bound_files_preserved':list(preserved.values()),'files':[ident(p) for p in files],
  'staged_validation':{'expected_files_with_receipt':len(files)+1,'require_index_exact_bytes':True}}
OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
print(json.dumps({'accepted':True,'prior_files_preserved':len(preserved),'files_including_receipt':len(files)+1,
                  'C_design_complete':True,'runtime_gate':False,'all_jobs_not_started':True},ensure_ascii=False))
