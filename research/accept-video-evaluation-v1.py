"""Verify this writing/research batch without rerunning accepted mechanism checks."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import subprocess

ROOT=Path(__file__).resolve().parents[1]
PARENT='a006b46be5f2dab498630896a60d1d5ebc99bb3a'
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


def main():
    output=ROOT/'research/video-evaluation-acceptance-v1.json';assert not output.exists()
    assert git('rev-parse','HEAD').decode().strip()==PARENT
    changed=git('diff','--name-only','-z',PARENT).decode('utf8').rstrip('\0').split('\0')
    assert set(changed)==set(MUTABLE),(changed,MUTABLE)
    previous=json.loads((ROOT/'research/video-generation-release-acceptance-v1.json').read_bytes())
    immutable=[verify(row) for row in previous['files'] if row['path'] not in MUTABLE]
    old_log=git('show',PARENT+':research/implementation-log.md')
    assert (ROOT/'research/implementation-log.md').read_bytes().startswith(old_log)
    marker='下方保留历史迁移记录。'.encode('utf8')
    history=(ROOT/'HANDOFF.md').read_bytes().split(marker,1)[1]
    assert history==git('show',PARENT+':HANDOFF.md').split(marker,1)[1]
    # The historical receipt measures the suffix including its marker.
    full_history=marker+history
    history_identity=dict(bytes=len(full_history),sha256=hashlib.sha256(full_history).hexdigest())
    if history_identity!=previous['handoff_history']:
        history_identity=dict(bytes=len(history),sha256=hashlib.sha256(history).hexdigest())
    assert history_identity==previous['handoff_history'],history_identity
    static=json.loads((ROOT/'research/video-evaluation-draft-static-v1.json').read_bytes())
    assert static['passed'] and static['complete_sections']==list(range(1,8))
    verify(static['candidate'])
    review=json.loads((ROOT/'research/reading/multimodal-video-evaluation-author-review-v1.json').read_bytes())
    verify(review['candidate']);assert review['section7_subsections']==16
    primary=json.loads((ROOT/'research/manifests/multimodal-video-evaluation-primary-v1.json').read_bytes())
    ledger_files=['multimodal-video-evaluation-fvd-v2.jsonl','multimodal-video-evaluation-vbench-cvpr2024.jsonl',
                  'multimodal-video-evaluation-vbench-cvpr2024-supp.jsonl']
    counts=[]
    for paper,ledger_name in zip(primary['papers'],ledger_files):
        verify(paper['pdf']);verify(paper['text'])
        rows=[json.loads(line) for line in (ROOT/'research/reading'/ledger_name).read_text(encoding='utf8').splitlines()]
        assert [r['page'] for r in rows]==list(range(1,len(paper['pages'])+1))
        for row,source in zip(rows,paper['pages']):
            assert row['text']==source['text'] and row['image']==source['image']
            assert row['state']=='text_and_rendered_page_read' and len(row['observation'])>20 and row['tool']
            verify(row['text']);verify(row['image'])
        counts.append(len(rows))
    assert counts==[17,12,18]
    code=json.loads((ROOT/'research/reading/multimodal-video-evaluation-code-v1.json').read_bytes())
    for row in code['files']:verify(row)
    assert (code['source_files'],code['full_text_files'],code['independently_read_lines'])==(21,19,2736)
    failure=json.loads((ROOT/'labs/112-video-generation/results/e-evaluation-first-v1/failure.json').read_bytes())
    for row in failure['inputs']:verify(row)
    assert not failure['report_created'] and not (ROOT/'labs/112-video-generation/results/e-evaluation-first-v1/report.json').exists()
    result=json.loads((ROOT/'labs/112-video-generation/results/e-evaluation-report-recheck-v1/report.json').read_bytes())
    for row in result['inputs']+result['source_files']:verify(row)
    assert result['passed'] and [r['id'] for r in result['checks']]==[f'E{i:02d}' for i in range(1,10)]
    assert all(r['passed'] for r in result['checks']) and len(result['nodes'])==22
    assert not any(result[k] for k in ['weights_loaded','full_metric_pipeline_run','GPU_used','distributed_backend_initialized'])
    for key,target in [('fvd-code','LICENSE-FVD-APACHE-2.0.txt'),('vbench-code','LICENSE-VBENCH-APACHE-2.0.txt')]:
        source=ROOT/f'.references/multimodal-video-generation/evaluation-v1/{key}/source/LICENSE'
        assert source.read_bytes()==(ROOT/'labs/112-video-generation'/target).read_bytes()
    catalog=json.loads((ROOT/'docs/.vitepress/theme/data/catalog.json').read_bytes())
    assert len(catalog)==247 and sum(row.get('kind')=='navigation' for row in catalog)==7
    assert sum(row.get('kind')!='navigation' for row in catalog)==240
    assert all(row['id']!='course-video-generation' for row in catalog)
    assert not (ROOT/'docs/zh-cn/course/16-multimodal/video-generation.md').exists()
    untracked=git('ls-files','--others','--exclude-standard','-z').decode('utf8').rstrip('\0').split('\0')
    paths=sorted(set(changed+untracked))
    assert all(p and not p.startswith('.references/') for p in paths)
    assert all(p in MUTABLE or p.startswith('labs/112-video-generation/') or 'video-evaluation' in p for p in paths),paths
    receipt=dict(created_at=datetime.now(timezone.utc).isoformat(),parent=PARENT,goal_status='active',
        previous_goal_turn_classification='progress',current_goal_turn_classification='progress',
        previous_receipt=identity('research/video-generation-release-acceptance-v1.json'),
        scope='section7 candidate; two primary papers with supplement; actual selected source reading; E bounded CPU checks',
        declared_mutable_paths=MUTABLE,tracked_other_files_unchanged_against_parent=True,
        previous_batch_immutable_files_verified=len(immutable),handoff_history=history_identity,log_append_only=True,
        candidate=static['candidate'],static=identity('research/video-evaluation-draft-static-v1.json'),
        author_review=identity('research/reading/multimodal-video-evaluation-author-review-v1.json'),
        paper_pages_read=counts,full_primary_papers_read=2,supplements_read=1,
        code_ledger=identity('research/reading/multimodal-video-evaluation-code-v1.json'),
        code_files=21,code_whole_files=19,code_partial_files=1,code_license_deduplications=1,code_independent_lines=2736,
        new_Datawhale_credit=0,full_repository_read=False,new_independent_agent_review=False,
        first_failure=identity('labs/112-video-generation/results/e-evaluation-first-v1/failure.json'),
        first_per_case_results_available=False,first_failure_kind='author report JSON NumPy int32 serialization',
        E_report_recheck=identity('labs/112-video-generation/results/e-evaluation-report-recheck-v1/report.json'),
        E_passed=9,E_source_files=7,E_AST_nodes=22,E_scope='controlled values and selected original definitions, no trained metrics or decoded videos',
        pretrained_models_loaded=False,optimizer_updates=0,GPU_used=False,full_metric_pipeline_run=False,
        complete_candidate_sections=list(range(1,8)),full1616_complete=False,formal1616=False,
        site_content_pages=240,site_navigation_pages=7,build_run=False,browser_run=False,
        validation_harness_repair=dict(first_tool='4054bb',diagnosis_tool='9c7211',
            issue='catalog includes 7 navigation entries: total247, content240; fixed the new receipt assertion, no source/catalog or E changes'),
        full_B_C_D_designs_complete=False,whole_book_complete=False,public_release=False,private_repo_check_tool='3ab7fc',
        pending=['section8 plus complete B/C/D model, training, sampling, recovery, media, evaluation and resource designs',
                 'six worked answers, interactions, whole-chapter review and formal1616',
                 'unified understanding-generation, capstone, direction17, family/primary/Datawhale requirements and final publication'],
        files=[identity(p) for p in paths],expected_files_with_receipt=len(paths)+1)
    with output.open('x',encoding='utf8',newline='\n') as f:f.write(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(passed=True,files=receipt['expected_files_with_receipt'],immutable=len(immutable),history=history_identity,
                         pages=counts,code_lines=2736,E_passed=9,candidate=static['candidate']),ensure_ascii=False))


if __name__=='__main__':main()
