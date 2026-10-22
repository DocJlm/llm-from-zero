from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def load_log(name):
 log_name='final-'+name+('-v2' if name in ('search','finish') else '')+'.log'
 text=(D/log_name).read_text(encoding='utf-8');assert '### Error' not in text,name
 return json.JSONDecoder().raw_decode(text.split('### Result',1)[1].lstrip())[0]
labels=['article-model','article-paper','interaction-gradient','interaction-trace','reading','downloads','search','finish']
reports={name:load_log(name) for name in labels}
for name,value in reports.items():
 if name!='finish':assert value['passed'],name
package=json.loads((D/'package-v1.json').read_bytes());download=R/reports['downloads']['downloaded'];assert hashlib.sha256(download.read_bytes()).hexdigest()==package['sha256']
audit=reports['finish']['audit'];assert not audit['errors'] and not audit['console']
assert all(x['status']<400 for x in audit['responses'])
for x in audit['failedRequests']:
 assert x['url'].endswith('/glm5-async-credit-v1.zip') and x['failure']['errorText']=='net::ERR_ABORTED',x
shots=sorted({p for value in reports.values() for p in value.get('screenshots',[])})
for s in shots:assert (R/s).is_file(),s
result={'passed':True,'reports':reports,'screenshots':shots,'download_sha256':package['sha256'],
 'zip_navigation_abort_classified_by_successful_download':len(audit['failedRequests']),
 'numeric_checks':sum(reports[x]['numeric_checks'] for x in ['interaction-gradient','interaction-trace']),
 'condition_checks':sum(reports[x]['condition_checks'] for x in ['interaction-gradient','interaction-trace']),
 'interaction_states':sum(reports[x]['states'] for x in ['interaction-gradient','interaction-trace'])}
(D/'browser-summary.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({k:v for k,v in result.items() if k not in ('reports','screenshots')}));print('screenshots',len(shots))
