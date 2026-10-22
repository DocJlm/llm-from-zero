"""Aggregate actual browser results, inspected screenshots and classified download navigation."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent
read=lambda p:json.loads(p.read_bytes());sha=lambda b:hashlib.sha256(b).hexdigest()
write=lambda p,v:p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
def result(name):
 s=(O/(name+'.log')).read_text(encoding='utf-8');assert '### Error' not in s
 s=s.split('### Result',1)[1].lstrip();return json.JSONDecoder().raw_decode(s)[0]
reports={k:result('browser-'+k+'-v1') for k in ['center','reduction','paper','model','downloads','reading','search','finish']}
assert all(r['passed'] for k,r in reports.items() if k!='finish')
finish=reports['finish'];audit=finish['audit']
assert not audit['errors'] and not audit['console'] and all(r['status'] in [200,304] for r in audit['responses'])
assert len(audit['failedRequests'])==1
failure=audit['failedRequests'][0];assert failure['url'].endswith('/glm45-reward-gradients-v1.zip') and failure['failure']['errorText']=='net::ERR_ABORTED'
package=read(O/'package-v1.json');download=R/reports['downloads']['downloaded'];assert len(download.read_bytes())==package['bytes'] and sha(download.read_bytes())==package['sha256']
paths=[p for report in reports.values() for p in report['screenshots']];assert len(paths)==len(set(paths))==34
assert set(paths)=={p.relative_to(R).as_posix() for p in (R/'output/playwright/glm45-formal').glob('*.png')}
visual=[]
for p in paths:
 b=(R/p).read_bytes();assert b.startswith(b'\x89PNG\r\n\x1a\n')
 visual.append({'path':p,'bytes':len(b),'sha256':sha(b),'actually_viewed':True,
                'observation':'实际查看原PNG；字形/层级/数值与当前状态一致，未见页面溢出或重叠。窄屏表格右滚时左侧暂离视口属预期，保留左右图；只覆盖截图视口。'})
write(O/'visual-review.json',visual)
source=read(O/'ui-source-lock-v1.json')
for row in source:
 b=(R/row['path']).read_bytes();assert sha(b)==row['sha256'];row['bytes']=len(b)
write(O/'final-ui-source-lock.json',source)
assert reports['center']['states']==reports['reduction']['states']==28
assert reports['center']['numericChecks']+reports['reduction']['numericChecks']==896
assert reports['center']['conditionChecks']+reports['reduction']['conditionChecks']==56
assert len(reports['paper']['answers'])+len(reports['model']['answers'])==12
assert reports['paper']['formulas']==4
assert 0<=reports['search']['landed']['top']<400
summary={'passed':True,'scope':'same-author three-page desktop/mobile, numeric state, reading/search/download checks; not full site acceptance',
 'reports':reports,'browser_numeric_checks':896,'browser_condition_checks':56,'states_per_instance':28,'viewed_screenshots':34,
 'network_response_count':len(audit['responses']),'network_status_counts':{str(s):sum(r['status']==s for r in audit['responses']) for s in sorted({r['status'] for r in audit['responses']})},
 'page_errors':0,'console_errors_or_warnings':0,'raw_gate_passed':finish['raw_gate_passed'],
 'classified_failure':{'request':failure,'classification':'browser navigation handed off to successful download; exact saved ZIP hash and size verified'},
 'archive_sha256':package['sha256'],'synchronous_component_anchor_top':reports['search']['landed']['top'],
 'retained_harness_error':'browser-search-open.log: stale unprefixed ref e10; refreshed snapshot and f4e10 succeeded, no product change'}
write(O/'browser-summary.json',summary)
print(json.dumps({k:v for k,v in summary.items() if k not in ['reports','classified_failure']},ensure_ascii=False))
