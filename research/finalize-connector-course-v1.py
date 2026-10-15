"""Freeze the authored chapter integration evidence; not whole-book completion."""
from pathlib import Path
from datetime import datetime,timezone
import ast,hashlib,json,subprocess

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/connector-course-integration-v1.json'
assert not OUT.exists()
def read(p):return json.loads((ROOT/p).read_text('utf-8'))
def identity(p):
 p=ROOT/p;b=p.read_bytes();return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def verify(record):
 actual=identity(record['path']);assert all(actual[k]==record[k] for k in ['path','bytes','sha256']),record['path']
static=read('research/connector-course-static-v2.json')
assert static['allPassed'] and static['rows'][0]['formulas']==108 and static['rows'][0]['answers']==6
row=static['rows'][0];verify(dict(path=row['file'],bytes=row['bytes'],sha256=row['sha256']))
numeric=read('research/connector-course-numeric-v1.json');assert numeric['count']==15 and all(x['passed'] for x in numeric['checks'])
browser=read('research/connector-browser-evidence-check-v1.json');assert browser['count']==389 and all(x['passed'] for x in browser['checks'])
for record in browser['evidence']:verify(record)
verify(browser['data'])
old=read('labs/100-visual-language-connectors/input-freeze.json')
for record in old['files']:verify(record)
catalog=read('docs/.vitepress/theme/data/catalog.json')
assert sum(x['kind']!='navigation' for x in catalog)==229
assert sum(x['kind']=='navigation' for x in catalog)==7
article=next(x for x in catalog if x['id']=='course-visual-language-connectors')
assert article['order']==1604 and article['code']=='labs/100-visual-language-connectors/README.md'
final=read('research/connector-browser-v1/final-state.json')
assert final['math']==108 and final['mathErrors']==0 and final['client']==final['scroll']
assert final['dark'] is False and final['bookmark']=='false' and not final['console']
previous=read('research/connector-browser-v1/previous-chapter-320.json')
assert '图片和文字' in previous['title'] and previous['client']==previous['scroll']==305 and previous['widgets']==3
build=(ROOT/'research/connector-build-v2.log').read_text('utf-8')
assert 'build complete in 155.74s' in build and 'rendering pages' in build
tests=(ROOT/'research/connector-site-tests-v1.log').read_text('utf-8')
assert '# pass 28' in tests and '# fail 0' in tests
html=ROOT/'docs/.vitepress/dist/zh-cn/course/16-multimodal/visual-language-connectors.html'
assert html.exists() and '视觉特征怎样接到语言模型' in html.read_text('utf-8')
scripts=['research/export-connector-examples-v1.py','research/check-connector-browser-evidence-v1.py','research/finalize-connector-course-v1.py']
for path in scripts:ast.parse((ROOT/path).read_text('utf-8'),filename=path)
paths=['docs/zh-cn/course/16-multimodal/visual-language-connectors.md',
       'docs/zh-cn/course/16-multimodal/image-text-alignment.md',
       'docs/.vitepress/theme/components/VisualLanguageConnectors.vue',
       'docs/.vitepress/theme/data/connector-examples.json','docs/.vitepress/theme/data/catalog.json',
       'docs/.vitepress/theme/index.js','docs/.vitepress/theme/style.css',
       'labs/100-visual-language-connectors/README.md',
       'research/reading/multimodal-connector-course-browser-review-v1.md',
       'research/check-connector-course.mjs','research/connector-course-static-v1.json',
       'research/connector-course-static-v2.json','research/connector-course-numeric-v1.json',
       'research/connector-example-export-v1.json','research/connector-build-v1.log','research/connector-build-v2.log',
       'research/connector-site-tests-v1.log','research/connector-browser-evidence-check-v1.json']+scripts
repo=json.loads(subprocess.check_output(['gh','repo','view','DocJlm/llm-from-zero','--json','nameWithOwner,visibility'],cwd=ROOT,text=True,encoding='utf-8'))
assert repo['visibility']=='PRIVATE'
record=dict(status='formal_chapter_integrated_author_checks_passed_independent_review_pending',
 created_utc=datetime.now(timezone.utc).isoformat(),
 baseline_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
 identities=[identity(p) for p in paths],
 browser_artifacts=[identity(p.relative_to(ROOT)) for p in sorted((ROOT/'research/connector-browser-v1').iterdir()) if p.is_file()],
 built_html=identity(html.relative_to(ROOT)),
 article_count=229,navigation_pages=7,sections=9,formulas=108,display_formulas=12,exercises_with_answers=6,
 ui_modes=6,ui_cases=32,browser_matrix_cells=175,browser_selected_cell_details=12,
 browser_media_positions=31,browser_label_positions=20,browser_evidence_checks=389,
 numerical_checks=15,site_tests_passed=28,builds_completed=2,
 prior_frozen_lab_files_preserved=78,
 fixed_issue='320px body minimum exceeded305px client area when classic scrollbar consumed15px; tiny-screen min-width override permits actual reflow',
 verification_scope='author review, mathematical/static/source-trace checks, production build, real browser interactions, responsive/dark/search/bookmark/progress/font checks',
 independent_review='not performed in this batch; no new16xx agent dispatch authorization inferred',
 research_reading='reused existing exact-source ledgers; no new upstream full reads or new Datawhale full read',
 new_pretrained_or_gpu_experiments=False,cloud_gpu_or_api_used=False,
 repo=repo,publicly_released=False,temporary_preview_stopped=True,whole_goal='active; original full scope unchanged',
 next='1605 resolution/detail-OCR/multi-image primary research and controlled lab design')
with OUT.open('x',encoding='utf-8',newline='\n') as f:f.write(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(acceptance=identity(OUT.relative_to(ROOT)),articles=229,ui_cases=32,browser_checks=389,repo_visibility=repo['visibility']),ensure_ascii=False))
