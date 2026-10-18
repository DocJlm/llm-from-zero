"""Audit delivered experiment designs and bounded evidence, not full model results."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote
from collections import Counter
import ast
import hashlib
import json
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
PARENT='1dad1e3e341915e27a64cbc29812f723ee5aa419'
MUTABLE=['HANDOFF.md','labs/112-video-generation/README.md','labs/112-video-generation/UPSTREAM_NOTICE.md',
         'research/curriculum-multimodal.md','research/implementation-log.md',
         'research/reading/multimodal-video-generation-course-candidate.md',
         'research/reading/multimodal-video-generation-intake-v1.md']


def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT)


def identity(path):
    p=ROOT/path;data=p.read_bytes()
    return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(data),sha256=hashlib.sha256(data).hexdigest())


def verify(row):
    actual=identity(row['path'])
    assert all(actual[k]==row[k] for k in ['bytes','sha256']),row['path']
    return actual


def read(path):return json.loads((ROOT/path).read_bytes())


def main():
    destination=ROOT/'research/video-experiment-design-acceptance-v1.json';assert not destination.exists()
    assert git('rev-parse','HEAD').decode().strip()==PARENT
    changed=git('diff','--name-only','-z',PARENT).decode('utf8').rstrip('\0').split('\0')
    assert set(changed)==set(MUTABLE)
    previous=read('research/video-evaluation-acceptance-v1.json')
    immutable=[verify(row) for row in previous['files'] if row['path'] not in MUTABLE]
    assert (ROOT/'research/implementation-log.md').read_bytes().startswith(git('show',PARENT+':research/implementation-log.md'))
    marker='下方保留历史迁移记录。'.encode('utf8')
    history=(ROOT/'HANDOFF.md').read_bytes().split(marker,1)[1]
    assert history==git('show',PARENT+':HANDOFF.md').split(marker,1)[1]
    history_info=dict(bytes=len(history),sha256=hashlib.sha256(history).hexdigest())
    assert history_info==previous['handoff_history']
    static=read('research/video-experiment-design-draft-static-v2.json')
    assert static['passed'] and static['complete_sections']==list(range(1,9))
    verify(static['candidate'])
    author=read('research/reading/multimodal-video-experiment-design-author-review-v1.json');verify(author['candidate'])
    assert author['section8_subsections']==14 and not author['full_chapter_review']
    lab='labs/112-video-generation/'
    probe=read(lab+'results/b-design-first-v1/report.json')
    assert probe['passed'] and probe['failure'] is None and probe['optimizer_calls']==3
    assert [r['id'] for r in probe['checks']]==[f'B{i:02}' for i in range(1,7)] and all(r['passed'] for r in probe['checks'])
    for row in probe['inputs']+probe['outputs']+[probe['dataset']]:verify(row)
    assert probe['checks'][0]['result']['parameters']==dict(independent=45488,coupled=45872)
    assert probe['checks'][2]['result']['model_optimizer_generator_bitwise_equal']
    assert not probe['pretrained_weights'] and not probe['GPU_used'] and not probe['full_training_run']
    controls=read(lab+'results/b-controls-validation-v1/controls.json');run=read(lab+'results/b-controls-validation-v1/run.json')
    assert run['status']=='complete' and run['optimizer_updates_this_run']==0 and len(controls['records'])==120
    assert all(v['requested']==40 and v['evaluated']==40 and v['failed']==0 for v in controls['summaries'].values())
    assert {k:v['conditional_horizontal_mae'] for k,v in controls['summaries'].items()}=={'oracle-target':0,'copy-first':6.75,'reverse-oracle':13.5}
    assert run['protocol']['source_sha256']==identity(lab+'b_flow_experiment_v1.py')['sha256']
    plan=read(lab+'results/c-plan-v1/report.json')
    for row in plan['source_inputs']+plan['outputs']:verify(row)
    requests=[json.loads(line) for line in (ROOT/lab/'results/c-plan-v1/requests.jsonl').read_text(encoding='utf8').splitlines()]
    assert len(requests)==len({r['job_id'] for r in requests})==96
    assert Counter(r['route'] for r in requests)=={'svd14':32,'cog5b-t2v':32,'cog5b-i2v':32}
    for r in requests:
        assert r['status']=='not_started' and r['attempts']==[]
        assert all(r[k] is None for k in ['weights_manifest','output','elapsed_seconds','peak_memory_bytes','metrics'])
        if r['route']=='svd14':assert r['prompt'] is None and r['evaluate_text_constraints'] is False and r['explicit_output_adapter_required']
    assert plan['model_runs']==0 and not plan['GPU_used'] and not plan['media_encoded']
    image_rows=read(lab+'results/c-plan-v1/inputs.json');assert len(image_rows)==4
    for r in image_rows:
        verify(r['original'])
        for item in r['prepared'].values():verify(item['file'])
    cfg=read(lab+'b-experiment-v1.json')
    assert 160//cfg['global_batch']==20 and cfg['updates']//20==100
    resources=dict(B_independent_16P_bytes=45488*16,B_coupled_16P_bytes=45872*16,
                   B_future_tensor_fp32_bytes=8*8*3*64*64*4,Cog_latent_bf16_bytes=1*13*16*60*90*2,
                   Cog_joint_tokens=13*30*45+226,theoretical_only=True,peak_memory_measured=False)
    assert resources['B_coupled_16P_bytes']==733952 and resources['B_future_tensor_fp32_bytes']==3145728
    assert resources['Cog_latent_bf16_bytes']==2246400
    catalog=read('docs/.vitepress/theme/data/catalog.json')
    assert len(catalog)==247 and sum(r.get('kind')=='navigation' for r in catalog)==7
    assert all(r['id']!='course-video-generation' for r in catalog)
    assert not (ROOT/'docs/zh-cn/course/16-multimodal/video-generation.md').exists()
    untracked=git('ls-files','--others','--exclude-standard','-z').decode('utf8').rstrip('\0').split('\0')
    paths=sorted(set(changed+untracked))
    assert all(p and not p.startswith('.references/') for p in paths)
    assert all(p in MUTABLE or p.startswith(lab) or 'video-experiment-design' in p for p in paths),paths
    links=0;python_files=0
    for name in paths:
        p=ROOT/name
        if p.suffix=='.py':ast.parse(p.read_text(encoding='utf8'));python_files+=1
        if p.suffix!='.md' or name in ['HANDOFF.md','research/implementation-log.md','research/curriculum-multimodal.md','research/reading/multimodal-video-generation-intake-v1.md']:continue
        for target in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf8')):
            if target.startswith(('http:','https:','#','mailto:')):continue
            target=unquote(target.split('#',1)[0]);resolved=ROOT/('docs'+target+'.md') if target.startswith('/zh-cn/') else p.parent/target
            assert resolved.exists(),(name,target);links+=1
    files=[identity(p) for p in paths]
    receipt=dict(created_at=datetime.now(timezone.utc).isoformat(),parent=PARENT,goal_status='active',
        previous_goal_turn_classification='progress',current_goal_turn_classification='progress',
        previous_receipt=identity('research/video-evaluation-acceptance-v1.json'),scope='section8 and complete B/C/D experiment designs; bounded original model/checkpoint checks and C request plan',
        declared_mutable_paths=MUTABLE,tracked_other_files_unchanged_against_parent=True,
        previous_batch_immutable_files_verified=len(immutable),handoff_history=history_info,log_append_only=True,
        candidate=static['candidate'],static=identity('research/video-experiment-design-draft-static-v2.json'),
        first_static_preserved=identity('research/video-experiment-design-draft-static-v1.json'),
        author_review=identity('research/reading/multimodal-video-experiment-design-author-review-v1.json'),
        full_B_C_D_designs_complete=True,B_design=identity(lab+'B_EXPERIMENT_DESIGN_V1.md'),
        C_design=identity(lab+'C_EXPERIMENT_DESIGN_V1.md'),D_design=identity(lab+'D_RESOURCE_AND_RECOVERY_V1.md'),
        B_first=identity(lab+'results/b-design-first-v1/report.json'),B_checks_passed=6,
        optimizer_calls=3,full_training_run=False,train_sample_evaluate_full_CLI_run=False,
        resume_evidence_scope='same CPU runtime and microbatch2; model/optimizer/Generator bitwise equality after disk restore',
        resume_microbatch_auto_identity_enforced=False,
        B_controls=identity(lab+'results/b-controls-validation-v1/controls.json'),B_control_records=120,B_control_optimizer_updates=0,
        C_plan=identity(lab+'results/c-plan-v1/report.json'),C_requests=96,C_original_inputs=4,C_prepared_inputs=8,
        C_all_not_started=True,C_model_runtime_adapters_implemented=False,C_media_encoding_run=False,
        resource_formulas=resources,pretrained_weights_loaded=False,GPU_used=False,distributed_backend_run=False,
        new_paper_credit=0,new_Datawhale_credit=0,new_third_party_full_source_credit=0,new_independent_agent_review=False,
        complete_candidate_sections=list(range(1,9)),full1616_complete=False,formal1616=False,
        site_content_pages=240,site_navigation_pages=7,build_run=False,browser_run=False,
        whole_book_complete=False,public_release=False,private_repo_check_tool='e40fdc',
        local_links_verified=links,new_python_sources_parsed=python_files,
        pending=['six worked answers and mechanism interactions; whole-chapter review then formal1616 integration',
                 'unified understanding-generation, capstone, direction17, families/primary/Datawhale and final whole-book/public acceptance'],
        files=files,expected_files_with_receipt=len(files)+1)
    with destination.open('x',encoding='utf8',newline='\n') as f:f.write(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(passed=True,files=len(files)+1,immutable=len(immutable),history=history_info,
        candidate=static['candidate'],B_checks=6,optimizer_calls=3,controls=120,C_requests=96,
        full_B_C_D_designs_complete=True,full_model_execution=False,links=links),ensure_ascii=False))


if __name__=='__main__':main()
