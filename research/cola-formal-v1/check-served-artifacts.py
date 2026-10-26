from pathlib import Path
import hashlib,json,urllib.request,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
paths=['research/cola-companion-v1/package-v2/cola-companion-v1.zip',
 'docs/public/labs/cola/cola-companion-v1.zip','docs/.vitepress/dist/labs/cola/cola-companion-v1.zip',
 'output/playwright/cola-formal-v1/downloaded-source.zip']
sha='51451bf2e46d1fdf74983ac202ace509dbc771382abbf7f11395761d5d734474'
for rel in paths:
    raw=(R/rel).read_bytes();assert len(raw)==27454 and hashlib.sha256(raw).hexdigest()==sha
url='http://127.0.0.1:4223/llm-from-zero/labs/cola/cola-companion-v1.zip'
with urllib.request.urlopen(url,timeout=30) as response:
    body=response.read();assert response.status==200 and hashlib.sha256(body).hexdigest()==sha
with zipfile.ZipFile(R/paths[-1]) as z:assert len(z.namelist())==12
pages=[]
for slug in ['models/seed-continuous','papers/cola']:
    with urllib.request.urlopen('http://127.0.0.1:4223/llm-from-zero/zh-cn/'+slug,timeout=30) as response:
        html=response.read().decode('utf-8');assert response.status==200
        assert 'Cola' in html and 'cola-companion-v1.zip' in html if slug.startswith('papers') else 'Seed连续latent路线' in html
        pages.append({'slug':slug,'status':response.status,'bytes':len(html.encode('utf-8'))})
with (D/'served-artifacts.json').open('x',encoding='utf-8',newline='\n') as f:json.dump({
 'passed':True,'local_zip_copies_checked':paths,'HTTP_zip_bytes':len(body),'SHA256':sha,'zip_members':12,'pages':pages,
 'public_deployment':False},f,ensure_ascii=False,indent=2);f.write('\n')
print('Four local archive copies and HTTP bytes match; twelve members; both pages HTTP200.')
