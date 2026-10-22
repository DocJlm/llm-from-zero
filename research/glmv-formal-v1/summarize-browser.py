"""Aggregate completed checks while retaining failed/transient stages separately."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent
def result(label):
 s=(O/(label+'.log')).read_text(encoding='utf-8');assert '### Error' not in s,label
 return json.JSONDecoder().raw_decode(s.split('### Result',1)[1].lstrip())[0]
reports={k:result(k) for k in ['article-model','article-paper','interaction-pool','interaction-curriculum','downloads','visual-fix-v2',
 'assets-v2','reading','search','search-v2','model-table-v3','curriculum-visual-v3']}
assert all(v['passed'] for v in reports.values())
assert reports['interaction-pool']['states']==80 and reports['interaction-curriculum']['states']==24
assert reports['interaction-pool']['numeric_checks']+reports['interaction-curriculum']['numeric_checks']==648
assert len(reports['article-model']['answers'])+len(reports['article-paper']['answers'])==12
assert reports['article-paper']['formulas']==4
assert reports['reading']['restored_scroll_y']==5000 and reports['reading']['paragraph_font']=='22px'
assert 0<=reports['search']['landed']['top']<400
assert reports['search-v2']['queries'][0]['links'][0]['href'].startswith('/llm-from-zero/zh-cn/labs/glmv-curriculum-sampling#')
assert reports['search-v2']['queries'][1]['links'][0]['href'].startswith('/llm-from-zero/zh-cn/models/glmv#')
fonts={name:result('font-final-'+name) for name in ['model','paper','lab','library','home','previous']}
assert all(v['passed'] and not v['fontPreloads'] for v in fonts.values())
final=result('final-audit-v3');audit=final['audit']
assert not audit['errors'] and not audit['console'] and not audit['failedRequests']
assert all(r['status'] in [200,304] for r in audit['responses'])
prior=result('finish');initial=result('audit-before-rebuild-complete')
assert len(prior['audit']['console'])==5 and all(v['type']=='warning' and 'preloaded' in v['text'] for v in prior['audit']['console'])
assert sum(v['status']==404 for v in initial['audit']['responses'])==1
assert len(initial['audit']['failedRequests'])==1
package=json.loads((O/'package-v1.json').read_bytes());download=R/reports['downloads']['downloaded']
assert hashlib.sha256(download.read_bytes()).hexdigest()==package['sha256'] and download.stat().st_size==package['bytes']
visual=json.loads((O/'visual-review.json').read_bytes())
assert len(visual)==len(list((R/'output/playwright/glmv-formal').glob('*.png')))
for v in visual:assert v['actually_viewed'] and hashlib.sha256((R/v['path']).read_bytes()).hexdigest()==v['sha256']
for v in json.loads((O/'final-ui-source-lock.json').read_bytes()):assert hashlib.sha256((R/v['path']).read_bytes()).hexdigest()==v['sha256']
summary={'passed':True,'scope':'bounded GLM-V three-page and shared-font delivery checks, not complete first-edition acceptance',
 'reports':reports,'font_reports':fonts,'final_audit':audit,'final_response_count':len(audit['responses']),
 'final_status_counts':{str(s):sum(v['status']==s for v in audit['responses']) for s in sorted({v['status'] for v in audit['responses']})},
 'states':104,'numeric_checks':648,'condition_checks':128,'viewed_pngs':len(visual),'archive_sha256':package['sha256'],
 'initial_request_gate':{'temporary_rebuild_404':1,'download_abort':initial['audit']['failedRequests'][0],'actual_download_hash_verified':True},
 'before_font_fix_raw_gate_passed':prior['raw_gate_passed'],'before_font_fix_warnings':5,
 'final_page_errors':0,'final_console_errors_or_warnings':0,'final_failed_requests':0,
 'retained_harness_issues':['First mobile histogram labels wrapped and displaced baselines; fixed in component, old PNG/source retained.',
  'model-320-table-right.png captured an unfinished sidebar transition; stable v3 replacement inspected.',
  'Rebuild overlapped first preview; 404 and ENOENT dist/404.html retained; later rebuild preview stopped until completion.',
  'search.log first two query checks could accept stale results; search-v2.log requires first result for the current query.',
  'model-table-v2 and curriculum-visual-v2 timed out: infinite progress-arrow hover animation and overlapping navigation; v3 uses finite transitions and completed serial operations.']}
(O/'browser-summary.json').write_bytes((json.dumps(summary,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({k:v for k,v in summary.items() if k not in ['reports','font_reports','final_audit','initial_request_gate']},ensure_ascii=False))
