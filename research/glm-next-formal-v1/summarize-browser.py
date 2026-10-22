from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,v):(D/name).write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def report(name):
 t=(D/(name+'.log')).read_text(encoding='utf-8');assert '### Error' not in t,name
 return json.JSONDecoder().raw_decode(t.split('### Result',1)[1].lstrip())[0]
names=['interactions-final','model-article-final','paper-article-final','reading-final','downloads-final','search-final-v2','finish-final','heading-final-v2']
reports={n:report(n) for n in names}
for n,v in reports.items():
 if n!='finish-final':assert v['passed'],n
package=json.loads((D/'package-v1.json').read_bytes());download=R/reports['downloads-final']['downloaded']
assert sha(download)==package['sha256']==sha(R/package['archive'])
audit=reports['heading-final-v2']['audit'];assert not audit['errors'] and not audit['console']
assert all(r['status'] in (200,304) for r in audit['responses'])
assert len(audit['failedRequests'])==1
for f in audit['failedRequests']:
 assert f['url'].endswith('/bebop-rejection-v1.zip') and f['failure']['errorText']=='net::ERR_ABORTED'
allshots=set()
for n,v in reports.items():
 allshots.update(v.get('screenshots',[]))
 if 'screenshot' in v:allshots.add(v['screenshot'])
excluded='output/playwright/glm-next-formal/final-v2/model-heading.png'
assert excluded in allshots
accepted=sorted(allshots-{excluded});assert len(accepted)==39
viewed_names="""index-desktop-paired index-390-quarter index-390-table-right index-320-dark
paper-distribution-invalid paper-distribution-desktop paper-distribution-390 paper-distribution-390-right paper-distribution-320-dark
paper-chain-wrong-desktop paper-chain-390 paper-chain-320-dark
lab-distribution-invalid lab-distribution-desktop lab-distribution-390 lab-distribution-390-right lab-distribution-320-dark
lab-chain-wrong-desktop lab-chain-390 lab-chain-320-dark
model-heading model-evidence model-answers model-390-evidence model-320-dark
paper-heading paper-evidence paper-answers paper-formula paper-390-evidence paper-320-dark paper-font-large-390
lab-download-desktop lab-download-390 search-lab search-model search-section search-landing reading-library model-heading-v2""".split()
viewed=sorted('output/playwright/glm-next-formal/final-v2/'+n+'.png' for n in viewed_names)
assert len(viewed)==40 and set(viewed)==allshots
assert set(p.relative_to(R).as_posix() for p in (R/'output/playwright/glm-next-formal/final-v2').glob('*.png'))==allshots
rows=[{'path':p,'sha256':sha(R/p),'status':'excluded_wrong_reading_position' if p==excluded else 'viewed_accepted'} for p in viewed]
visual={'actually_viewed_final_v2_images':rows,'accepted_final_images':accepted,'viewed_count':40,'accepted_count':39,
 'historical_initial_images_viewed':12,'historical_initial_images_not_viewed':8,
 'observations':['Desktop tables show every column; mobile tables have their own keyboard-scroll region.',
 '320px dark and 390px light text wrap; code/formulas use internal horizontal scrolling.',
 'Only the invalid probability field is marked invalid; valid paired input remains normal.',
 'All twelve expanded answers read via DOM; four formulas rendered.',
 'The old model-heading image shows restored section eight, so it is excluded; model-heading-v2 verifies h1 at y218.',
 'Search model target ranks second; exact heading matching is not a ranking guarantee.',
 'Existing floating progress badge can cover a small part of the bottom mobile line; this batch does not claim global UI perfection.']}
save('visual-review.json',visual)
search=reports['search-final-v2'];suffixes=['/labs/bebop-rejection#','/models/glm51-glm52#','/papers/bebop#_6-']
ranks=[next(i+1 for i,x in enumerate(q['links']) if suf in x['href']) for q,suf in zip(search['queries'],suffixes)]
summary={'passed':True,'reports':reports,'screenshots':accepted,'excluded_image':excluded,'download_sha256':package['sha256'],
 'zip_navigation_abort_classified_by_successful_download':1,'response_count':len(audit['responses']),'console_error_or_warning_count':0,'page_error_count':0,
 'interaction_states':len(reports['interactions-final']['states']),'numeric_checks':reports['interactions-final']['numeric_checks'],'condition_checks':reports['interactions-final']['condition_checks'],
 'search_first_target_ranks':ranks,'raw_failed_request_count':1,'unexplained_failed_request_count':0}
save('browser-summary.json',summary)
print(json.dumps({k:v for k,v in summary.items() if k not in ('reports','screenshots')}))
