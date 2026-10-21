"""Summarize final browser evidence without hiding the retained preflight anchor failure."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[1];O=R/'research/chatglm-formal-v1'
read=lambda p:json.loads(p.read_bytes());sha=lambda b:hashlib.sha256(b).hexdigest()
def parsed(name):
    raw=(O/name).read_text(encoding='utf-8-sig');assert '### Error' not in raw,name
    obj=json.JSONDecoder().raw_decode(raw.split('### Result',1)[1].lstrip())[0];return obj
results={key:parsed(f'browser-{key}-v2.log') for key in ['groups','budget','budget-wide','downloads','reading','model','search','finish']}
for key,v in results.items():
    if key!='finish':assert v['passed'],key
assert results['groups']['group_states']==42 and results['groups']['mapping_cells']==1344 and results['groups']['numeric_fields']==294
assert len(results['budget']['preset_states'])==4 and len(results['budget']['invalid_inputs'])==4
assert len(results['groups']['answers'])==len(results['model']['answers'])==6 and results['groups']['formulas']==4
assert results['reading']['paragraph_font']=='22px' and abs(results['reading']['restored_scroll_y']-5000)<100
assert '#_4-' in results['search']['landed']['url'] and 0<=results['search']['landed']['top']<400
package=read(O/'package-v1.json');downloaded=R/results['downloads']['downloaded']
assert sha(downloaded.read_bytes())==package['sha256'] and downloaded.stat().st_size==package['bytes']
audit=results['finish']['audit'];assert not audit['errors'] and not audit['console'] and audit['responses']
assert all(r['status'] in [200,304] for r in audit['responses'])
for failure in audit['failedRequests']:
    assert failure['url'].endswith('/chatglm-context-budget-v1.zip') and failure['failure']['errorText']=='net::ERR_ABORTED',failure
screenshots=[s for v in results.values() for s in v.get('screenshots',[])];assert len(screenshots)==len(set(screenshots))==32
for n in screenshots:assert (R/n).is_file()
for row in read(O/'final-ui-source-lock.json'):
    b=(R/row['path']).read_bytes();assert len(b)==row['bytes'] and sha(b)==row['sha256']
summary={'passed':True,'scope':'final build-v2, fresh browser session; exact UI values, reader features and download identity, not all-site/device acceptance',
 'browser_results':results,'screenshots':screenshots,'response_count':len(audit['responses']),'console_errors_warnings':len(audit['console']),'page_errors':len(audit['errors']),
 'raw_request_gate_passed':results['finish']['raw_gate_passed'],'download_navigation_aborts':len(audit['failedRequests']),
 'download_classification':'Only actual ZIP navigation net::ERR_ABORTED may be exempted, with completed saved download matching exact archive SHA; raw audit remains unchanged.',
 'retained_preflight_failure':'browser-search-v1.log timed out: asynchronous component expanded above the anchor; observed target top 1205.71875px despite correct hash. Eager component registration repaired the final tested route.',
 'archive_sha256':package['sha256']}
(O/'browser-summary.json').write_bytes((json.dumps(summary,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps({k:v for k,v in summary.items() if k not in ['browser_results','screenshots']},ensure_ascii=False))
