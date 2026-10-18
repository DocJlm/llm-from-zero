"""Accept six worked answers and local widgets, retaining failed/limited checks."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote
import hashlib
import json
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
PARENT='4970763538973de3ae9c05cbec13b70872233055'
MUTABLE=['HANDOFF.md','labs/112-video-generation/README.md','research/curriculum-multimodal.md',
         'research/implementation-log.md','research/reading/multimodal-video-generation-course-candidate.md',
         'research/reading/multimodal-video-generation-intake-v1.md']
WEB='output/playwright/video-generation1616/'


def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT)


def read(path):return json.loads((ROOT/path).read_bytes())


def identity(path):
    data=(ROOT/path).read_bytes();return dict(path=path,bytes=len(data),sha256=hashlib.sha256(data).hexdigest())


def verify(row):
    actual=identity(row['path']);assert all(actual[k]==row[k] for k in ['bytes','sha256']),row['path'];return actual


def main():
    output=ROOT/'research/video-generation-interactions-acceptance-v1.json';assert not output.exists()
    assert git('rev-parse','HEAD').decode().strip()==PARENT
    changed=git('diff','--name-only','-z',PARENT).decode('utf8').rstrip('\0').split('\0')
    assert set(changed)==set(MUTABLE),(changed,MUTABLE)
    previous=read('research/video-experiment-design-acceptance-v1.json')
    immutable=[verify(row) for row in previous['files'] if row['path'] not in MUTABLE]
    assert (ROOT/'research/implementation-log.md').read_bytes().startswith(git('show',PARENT+':research/implementation-log.md'))
    marker='下方保留历史迁移记录。'.encode('utf8');history=(ROOT/'HANDOFF.md').read_bytes().split(marker,1)[1]
    assert history==git('show',PARENT+':HANDOFF.md').split(marker,1)[1]
    history_id=dict(bytes=len(history),sha256=hashlib.sha256(history).hexdigest());assert history_id==previous['handoff_history']
    static=read('research/video-generation-interaction-draft-static-v2.json');assert static['passed']
    verify(static['candidate']);assert (static['worked_answers'],static['widgets'],static['subsections'],static['math'])==(6,6,114,534)
    author=read('research/reading/multimodal-video-interactions-author-review-v1.json');verify(author['candidate'])
    assert author['worked_answers']==6 and not author['full_chapter_review']
    calculation=read('research/video-generation-interaction-calculations-v1.json');assert calculation['passed'] and len(calculation['checks'])==7
    ui=read('research/video-generation-ui-fix-v1.json');assert ui['passed'] and ui['exact_previous_source_reconstruction']
    verify(ui['current_component'])
    for row in calculation['files']:
        if row['path']==ui['current_component']['path']:assert row==ui['previous_component']
        else:verify(row)
    component=(ROOT/ui['current_component']['path']).read_text(encoding='utf8')
    # Recover the exact original line-ending representation, not a normalized hash.
    raw=(ROOT/ui['current_component']['path']).read_bytes();nl=b'\r\n' if b'\r\n' in raw else b'\n'
    recovered=raw.replace(b"function reset() {"+nl+b"  copied.value=''"+nl,b'function reset() {'+nl)
    recovered=recovered.replace('显示值经过舍入；宽表可横向滚动，完整精度和来源见记录'.encode(), '显示数值经过舍入，完整精度和来源见记录'.encode())
    assert hashlib.sha256(recovered).hexdigest()==ui['previous_component']['sha256']
    fixture=read('research/video-generation-local-preview-v1.json')
    for row in fixture['files']:verify(row)
    fixtures=read('docs/.vitepress/theme/data/video-generation-examples.json')
    for row in fixtures['sources']:verify(row)
    functional=read(WEB+'functional-v1.json');assert functional['passed'] and functional['cli_exit_code']==0
    assert functional['identifiers']==dict(ids=45,unique=45,unlabelled=0)
    assert functional['answers']==dict(expanded=6,math=98,mathErrors=0) and functional['errors']==[]
    first_visual=read(WEB+'visual-v1.json');assert first_visual['passed'] is False and 'visible keyboard focus' in first_visual['error']
    assert len(first_visual['views'])==5
    for view in first_visual['views']:
        assert view['pageWidth']<=view['viewport']+1
        assert all(c['scroll']<=c['client']+1 for c in view['cards'])
    focus=read(WEB+'keyboard-focus-recheck-v1.json');assert focus['passed']
    assert not focus['before']['focusVisible'] and focus['after']['focusVisible'] and focus['after']['outlineStyle']=='solid'
    assert focus['tab']['active'] and focus['tab']['focusVisible']
    capture=read(WEB+'content-capture-v1.json');assert capture['passed'] and len(capture['screenshots'])==15
    repair=read(WEB+'ui-fix-recheck-v1.json');assert repair['passed'] and repair['reset_feedback_cleared'] and repair['table_scroll']['left']>0
    assert len(repair['views'])==3 and len(repair['screenshots'])==2
    visual_review=read('research/reading/multimodal-video-interactions-visual-review-v1.json')
    assert visual_review['viewed_count']==len(visual_review['images'])==17
    for row in visual_review['images']:verify(row);assert row['viewed']
    assert 'Errors: 0, Warnings: 0' in (ROOT/WEB/'final-console-cli.txt').read_text(encoding='utf8')
    health=read(WEB+'final-health-v1.json');assert health['commands'][1]['command']=='network' and health['commands'][1]['exit_code']==1
    command_fix=read(WEB+'requests-command-recheck-v1.json');assert command_fix['exit_code']==0 and command_fix['command']=='requests'
    assert 'static requests not shown' in (ROOT/WEB/'final-requests-cli.txt').read_text(encoding='utf8')
    cleanup=read(WEB+'cleanup-v1.json');assert not cleanup['listening_on_5184'] and not cleanup['browser_alive'] and cleanup['intentional_interrupt']
    catalog=read('docs/.vitepress/theme/data/catalog.json');assert len(catalog)==247 and sum(r.get('kind')=='navigation' for r in catalog)==7
    assert all(r['id']!='course-video-generation' for r in catalog)
    assert not (ROOT/'docs/zh-cn/course/16-multimodal/video-generation.md').exists()
    assert 'VideoGenerationLab' not in (ROOT/'docs/.vitepress/theme/index.js').read_text(encoding='utf8')
    untracked=git('ls-files','--others','--exclude-standard','-z').decode('utf8').rstrip('\0').split('\0')
    paths=sorted(set(changed+untracked))
    allowed_new=['docs/.vitepress/theme/components/VideoGenerationLab.vue','docs/.vitepress/theme/data/video-generation-examples.json','docs/.vitepress/theme/utils/video-generation.mjs']
    assert all(p in MUTABLE or p in allowed_new or p.startswith(WEB) or p.startswith('research/') and ('video-generation' in p or 'video-interactions' in p) for p in paths),paths
    links=0
    for name in paths:
        if not name.endswith('.md') or name in ['HANDOFF.md','research/implementation-log.md','research/curriculum-multimodal.md','research/reading/multimodal-video-generation-intake-v1.md']:continue
        p=ROOT/name
        for target in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf8')):
            if target.startswith(('http:','https:','#','mailto:')):continue
            target=unquote(target.split('#',1)[0]);resolved=ROOT/('docs'+target+'.md') if target.startswith('/zh-cn/') else p.parent/target
            assert resolved.exists(),(name,target);links+=1
    receipt=dict(created_at=datetime.now(timezone.utc).isoformat(),parent=PARENT,goal_status='active',
      previous_goal_turn_classification='progress',current_goal_turn_classification='progress',
      previous_receipt=identity('research/video-experiment-design-acceptance-v1.json'),
      scope='six complete worked answers and six local interactive mechanisms, not formal chapter acceptance',
      declared_mutable_paths=MUTABLE,tracked_other_files_unchanged_against_parent=True,
      previous_batch_immutable_files_verified=len(immutable),handoff_history=history_id,log_append_only=True,
      candidate=static['candidate'],static=identity('research/video-generation-interaction-draft-static-v2.json'),
      answers_author_review=identity('research/reading/multimodal-video-interactions-author-review-v1.json'),
      worked_answers=6,widgets=6,calculation_checks=7,calculation_report=identity('research/video-generation-interaction-calculations-v1.json'),
      ui_two_line_repair=identity('research/video-generation-ui-fix-v1.json'),
      browser_functional=identity(WEB+'functional-v1.json'),browser_visual_first=identity(WEB+'visual-v1.json'),
      first_visual_passed=False,first_visual_failure='programmatic focus was not keyboard modality',
      keyboard_recheck=identity(WEB+'keyboard-focus-recheck-v1.json'),ui_repair_recheck=identity(WEB+'ui-fix-recheck-v1.json'),
      visual_review=identity('research/reading/multimodal-video-interactions-visual-review-v1.json'),reviewed_content_screenshots=17,
      browser_local_fixture_run=True,browser_formal_site_run=False,full_site_build_run=False,
      final_console_errors=0,final_console_warnings=0,all_static_network_requests_audited=False,
      old_network_command_failure_preserved=True,correct_requests_command_succeeded=True,
      cleanup=identity(WEB+'cleanup-v1.json'),live_owned_sessions=False,
      frontend_registered_in_main_theme=False,full_chapter_author_review=False,formal1616=False,
      site_content_pages=240,site_navigation_pages=7,full_B_C_D_designs_complete=True,
      old_experiments_rerun=False,new_optimizer_updates=0,GPU_used=False,pretrained_weights_loaded=False,
      new_paper_credit=0,new_Datawhale_credit=0,new_independent_agent_review=False,
      whole_book_complete=False,public_release=False,private_repo_check_tool='b8569a',local_links_verified=links,
      pending=['whole-chapter integration review; register widget and create formal1616/Lab112 reading page/navigation/catalog',
               'formal build and reader-function/browser checks',
               'unified understanding-generation, capstone, direction17, family/primary/Datawhale and final whole-book/public acceptance'],
      files=[identity(p) for p in paths],expected_files_with_receipt=len(paths)+1)
    with output.open('x',encoding='utf8',newline='\n') as f:f.write(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(passed=True,files=len(paths)+1,immutable=len(immutable),history=history_id,candidate=static['candidate'],
      worked_answers=6,widgets=6,reviewed_content_screenshots=17,first_visual_failure_preserved=True,formal1616=False,links=links),ensure_ascii=False))


if __name__=='__main__':main()
