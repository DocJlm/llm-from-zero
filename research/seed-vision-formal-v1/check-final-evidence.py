"""Aggregate finite and functional evidence, retaining the unresolved runtime warning."""
from pathlib import Path
import hashlib,json,socket
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(name):return json.loads((D/name).read_bytes())
def record(p):
    b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def save(name,obj):
    with (D/name).open('x',encoding='utf-8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def check(row):
    assert record(R/row['path'])==row,row['path']
for label in ['unit-v1','tests-v1','catalog-v1','content-v1','companion-run-v1','companion-verify-v1',
              'controls-v2','package-v1','build-v1','build-v2','build-v3','preservation-v1']:
    assert read(label+'.status.json')['exit_code']==0,label
assert read('controls-v1.status.json')['exit_code']==1
assert '# tests 453' in (D/'tests-v1.log').read_text('utf-8') and '# fail 0' in (D/'tests-v1.log').read_text('utf-8')
content=read('content-check-v1.json');assert content['passed'] and content['markdown_files']==396
assert content['strict_formulas']==5 and content['local_links']==10 and content['answers']==18
for row in content['pages']:check({'path':row['file'],'bytes':row['bytes'],'sha256':row['sha256']})
assert sum(row['sections'] for row in content['pages'])==32
ref=json.loads((R/'labs/113-unified-multimodal/seed-vision-v1/reference-run/results.json').read_bytes())
assert len(ref['budgets'])==648 and len(ref['masks'])==4 and len(ref['schedules'])==48
assert read('companion-controls.json')['passed']
budget=flow=points=0
for part in [0,1]:
    b=read(f'browser-budget-{part}-v2.json');assert b['passed'] and b['reset'] and b['range_keyboard_and_align_button'];budget+=b['cases']
    f=read(f'browser-flow-{part}-v2.json');assert f['passed'] and f['reset'];flow+=f['cases'];points+=sum(r['points'] for r in f['rows'])
assert budget==flow==48 and points==1908
mask=read('browser-mask-v2.json');assert mask['passed'] and mask['matrices']==4 and mask['cells']==784 and mask['selected_edges']==24
layout=read('browser-layout-v2.json');assert layout['passed'] and layout['layout_combinations']==24 and layout['large_font']==22
assert layout['answers_opened']==18 and layout['bookmarks_restored']==3
visual=read('browser-visual-final-v2.json');assert visual['passed'] and visual['visual_states']==18 and visual['contrast_cases']==16
for row in visual['rows']:
    for key in ['header','miss','hit','allowed']:
        if key in row:assert row[key]['ratio']>=4.5
reader=read('browser-reader-v3.json');assert reader['passed'] and reader['code_copies']==reader['downloads']==1
assert len(reader['search_queries'])==len(reader['crosslinks'])==reader['favorites']==3
assert len(reader['anchors'])==4 and all(0<=x['top']<260 for x in reader['anchors'])
runtime=read('browser-runtime-followup-v1.json');assert runtime['followup_passed'] and len(runtime['rows'])==9
assert not runtime['detailed']['events'] and not runtime['unexpected_failed_requests'] and not runtime['historical']['errors']
assert runtime['historical']['consoleErrors']==['Hydration completed but contains mismatches.']
assert not runtime['historical_warning_resolved'] and not runtime['whole_book_runtime_gate_complete']
diag=read('browser-hydration-diagnostic-v1.json');assert len(diag['rows'])==7 and not diag['events']
assert 'Hydration completed but contains mismatches.' in (D/'browser-runtime-final-v2.log').read_text('utf-8')
download=read('download-check.json');assert download['passed'] and download['zip_members']==12 and download['manifest_members_checked']==11
for row in download['files']:check(row)
assert read('package-check.json')['isolated_restore_and_fresh_run_passed']
preserved=read('preservation-check.json');assert preserved['passed'] and preserved['source_records_total']==636
assert "Browser 'seedvision' closed" in (D/'browser-close-v1.log').read_text('utf-8')
assert read('preview-stop.json')['preview_stopped'] and read('preview-stop.json')['identity_verified']
with socket.socket() as s:s.settimeout(2);closed=s.connect_ex(('127.0.0.1',4225))
assert closed!=0
save('runtime-closure.json',{'browser_session':'seedvision','browser_closed':True,'preview_pid':4592,'preview_port':4225,
 'preview_closed':True,'port_connection_after_stop':closed,'active_build_or_browser_work':False})
root=R/'output/playwright/seed-vision-formal-v1'
viewed=[
 ('layout/models-seed-vision-390-light.png','Initial mobile family text and heading wrap inspected.'),
 ('layout/papers-seed-vl-1365-light.png','Initial desktop article and widget layout inspected.'),
 ('layout/papers-bagel-1365-dark.png','Initial dark verdict color problem observed; not final acceptance.'),
 ('layout/papers-bagel-320-light.png','Initial narrow layout inspected.'),
 ('visual-final/budget-miss-390-dark.png','Post-color-fix dark warning inspected before narrow scroll hints.'),
 ('visual-final/budget-hit-1365-dark.png','Post-color-fix dark success state inspected.'),
 ('visual-final/matrix-1365-dark.png','Capture showed flow instead of requested matrix; retained as harness failure.'),
 ('visual-final/flow-390-dark.png','Narrow flow clipping motivated visible scroll hint.'),
 ('visual-final-v2/matrix-1365-dark.png','Final complete14x14 matrix visible; query12 and key4 highlighted with matching permitted verdict.'),
 ('visual-final-v2/matrix-right-390-dark.png','Final focused horizontal region and scroll hint visible; text remains within viewport.'),
 ('visual-final-v2/budget-miss-390-dark.png','Final dark warning readable;80ms event, sliders and horizontal hint visible.'),
 ('visual-final-v2/budget-hit-1365-dark.png','Final success verdict readable; hit320ms and model-correctness boundary visible.'),
 ('visual-final-v2/flow-390-dark.png','Final49 updates,41 guided updates and131 derived calls; visible horizontal hint.'),
 ('visual-final-v2/flow-1365-light.png','Full curve, threshold0.4, endpoint marker and49+2x41 arithmetic visible.'),
 ('layout-final/models-seed-vision-390-light.png','Final title,22px paragraphs, reading toolbar and prerequisite fit narrow page.'),
 ('layout-final/models-seed-vision-1365-dark.png','Final dark family page has readable paragraphs, navigation and outline.'),
 ('sidebar-390.png','Actual mobile sidebar overlay inspected; long course names wrap without page overflow.')]
images=sorted(root.rglob('*.png'));assert len(images)==85 and len(viewed)==17
save('screenshot-lock.json',{'files':[record(p) for p in images]})
save('visual-review.json',{'functional_visual_review_passed':True,'generated_images':len(images),'unique_images_actually_viewed':len(viewed),
 'all_generated_images_claimed_viewed':False,'images':[{'file':record(root/p),'observation':note} for p,note in viewed],
 'final_production_images_actually_viewed':9,'historical_issue_images_not_final_acceptance':True,
 'source_page_repeat_view':'.references/seed-vision-primary-v1/rendered/seedvl-v1/page-56.png',
 'source_repeat_observation':'Existing geometry note reconfirmed: displayed model text calls triangles similar; base/height3/8 and3/6 disagree, while orange area6 follows independent area arithmetic.',
 'new_source_reading_credit':0})
formal=[
 'docs/.vitepress/theme/components/VisionBudgetLab.vue','docs/.vitepress/theme/components/BagelMechanismLab.vue',
 'docs/.vitepress/theme/components/seed-vision-lab.css','docs/.vitepress/theme/utils/seed-vision.mjs','tests/seed-vision.test.mjs',
 'docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json',
 'docs/zh-cn/models/seed-vision.md','docs/zh-cn/papers/seed-vl.md','docs/zh-cn/papers/bagel.md',
 'docs/zh-cn/course/16-multimodal/unified-multimodal.md','docs/zh-cn/course/16-multimodal/video-time-evidence.md',
 'docs/zh-cn/labs/unified-multimodal.md','labs/113-unified-multimodal/README.md',
 'docs/public/labs/seed-vision/seed-vision-v1.zip']
formal += [p.relative_to(R).as_posix() for p in sorted((R/'labs/113-unified-multimodal/seed-vision-v1').rglob('*')) if p.is_file()]
assert len(formal)==26
files=[record(R/p) for p in formal];save('formal-lock.json',{'files':files})
out={'functional_checks_passed':True,'runtime_gate_closed':False,'final_source_files':files,
 'formal_content':389,'navigation':7,'kinds':content['kinds'],'new_pages':3,'sections':32,'answers':18,'interactive_components':2,
 'tests':453,'strict_formulas':5,'local_links':10,'Python_budget_cases':648,'browser_budget_cases':48,
 'mask_grids':4,'mask_cells':784,'selected_browser_edges':24,'schedule_cases':48,'schedule_points':1908,
 'layout_combinations':24,'font_pixels':22,'reading_positions':3,'favorites':3,'search_queries':3,'crosslinks':3,
 'actual_anchor_navigations':4,'code_copies':1,'browser_downloads_per_reader_run':1,
 'canonical_package_bytes':42782,'canonical_package_sha256':download['http']['sha256'],'package_members':12,
 'screenshots_generated':85,'screenshots_actually_viewed':17,'final_images_actually_viewed':9,
 'source_records_rehashed':636,'old_Lab63_64_exact_files':105,'old_Lab113_exact_files':252,'old_Lab113_README_append_only':True,
 'old_formal_exact_files':12,'old_catalog_entries_preserved':393,
 'final_build':'build-v3','final_browser_reader':'browser-reader-v3.json',
 'open_runtime_issue':{'message':'Hydration completed but contains mismatches.','occurrences':1,'root_cause':'unknown',
   'direct_seven_route_recheck_clean':True,'complete_reader_repeat_clean':True,'nine_further_page_loads_clean':True,
   'resolved':False,'release_gate':'reproduce with detailed Vue hydration diagnostics before whole-book public acceptance'},
 'large_chunk_warning':True,'whole_book_performance_gate_complete':False,'new_paper_credit':0,'new_Datawhale_credit':0,
 'new_upstream_code_execution':0,'model_calls':0,'training_runs':0,'GPU_runs':0,'weight_downloads':0,'dependency_installs':0,
 'paid_cloud_usage':0,'new_agents':0,'new_audio_listening':0,'preview_and_browser_closed':True,
 'public_release':False,'whole_goal_complete':False}
save('final-evidence.json',out)
print(json.dumps({k:v for k,v in out.items() if k!='final_source_files'},ensure_ascii=False,indent=2))
