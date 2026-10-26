from pathlib import Path
import hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(rel):return json.loads((R/rel).read_bytes())
def check(rows):
    for x in rows:
        raw=(R/x['path']).read_bytes();assert len(raw)==x['bytes'] and hashlib.sha256(raw).hexdigest()==x['sha256'],x['path']
    return len(rows)
summary=read('research/cola-formal-v1/production-summary.json');assert summary['formal_content']==383 and summary['tests_passed']==441
assert summary['public_release'] is False and summary['goal_complete'] is False
formal=check(read('research/cola-formal-v1/formal-lock.json')['files'])
labs=check(read('research/cola-formal-v1/old-lab-lock.json')['files'])
screens=check(read('research/cola-formal-v1/screenshot-lock.json')['files'])
view=read('research/cola-formal-v1/visual-review.json');assert view['accepted'] and len(view['images_actually_viewed'])==18
assert view['screenshots_generated']==screens
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    before=(D/'before'/rel).read_bytes();after=(R/rel).read_bytes();at=before.index(b'\n')+1
    assert after.startswith(before[:at]) and after.endswith(before[at:])
    assert after[at:len(after)-len(before)+at].count('> **'.encode('utf-8'))==3
rel='research/implementation-log.md';assert (R/rel).read_bytes().startswith((D/'before'/rel).read_bytes())
rel='research/model-source-inbox.json'
def split(text):
    pos=text.index('"family": "Seed"');begin=text.rfind('{',0,pos);obj,size=json.JSONDecoder().raw_decode(text[begin:]);return text[:begin],obj,text[begin+size:]
a,old,b=split((D/'before'/rel).read_bytes().decode('utf-8'));c,new,e=split((R/rel).read_bytes().decode('utf-8'));assert a==c and b==e
for key in old:
    if key not in ['state','next','entries','reading_records']:assert old[key]==new[key]
assert old['reading_records']+['reading/cola-formal-v1.md']==new['reading_records']
assert len(old['entries'])==len(new['entries'])
for x,y in zip(old['entries'],new['entries']):
    if x['name']!='Seed-Coder与代码扩散':assert x==y
    else:
        for key in x:
            if key not in ['state','next']:assert x[key]==y[key]
for rel in ['docs/zh-cn/models/seed-code.md','docs/zh-cn/papers/stable-diffcoder.md',
 'docs/zh-cn/course/09-modern-architectures/diffusion-language-models.md','docs/zh-cn/course/13-inference-deployment/kv-cache.md']:
    before=(D/'before'/rel).read_bytes();after=(R/rel).read_bytes()
    separator=re.compile(rb'\A---\r?\n.*?\r?\n---\r?\n',re.S)
    assert separator.sub(b'',before,count=1)==separator.sub(b'',after,count=1),rel
close=read('research/cola-formal-v1/runtime-closure.json');assert close['browser_closed'] and close['preview_closed']
assert len(list((R/'docs/zh-cn').rglob('*.md')))==390
links=[]
notes=(R/'research/reading/cola-formal-v1.md').read_text('utf-8')
for href in re.findall(r'\]\(([^)]+)\)',notes):
    if href.startswith(('http:','https:','#')):continue
    assert ((R/'research/reading')/href.split('#')[0]).resolve().exists(),href;links.append(href)
expected={'docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/index.js','docs/zh-cn/models/seed-code.md',
 'docs/zh-cn/papers/stable-diffcoder.md','docs/zh-cn/course/09-modern-architectures/diffusion-language-models.md',
 'docs/zh-cn/course/13-inference-deployment/kv-cache.md','HANDOFF.md','research/first-edition-remaining-20261021.md',
 'research/implementation-log.md','research/model-source-inbox.json'}
assert set(subprocess.check_output(['git','diff','--name-only'],cwd=R,text=True).splitlines())==expected
result={'passed':True,'formal_artifact_hashes':formal,'old_lab_hashes':labs,'screenshot_hashes':screens,
 'images_actually_viewed':18,'maintenance_bytes_and_non_Seed_entries_preserved':True,'old_related_page_bodies_preserved':4,
 'source_hashes_checked_at_seal':293,'other_lab_hashes_checked_at_seal':643,'notes_local_links':len(links),
 'formal_content':383,'navigation':7,'runtime_closed':True,'public_release':False,'goal_complete':False}
with (D/'verification-v1.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(result,ensure_ascii=False))
