from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
m=json.loads((R/'research/manifests/stable-diffcoder-primary-v1.json').read_bytes())
paths={'.references/stable-diffcoder-primary-v1/papers/cola-v1.pdf'}|{f'.references/stable-diffcoder-primary-v1/extracted/cola-v1/page-{n:03}.txt' for n in range(1,5)}
rows=[x for x in m['primary_sources']+m['derived_files'] if x['path'] in paths];assert len(rows)==5
for x in rows:assert hashlib.sha256((R/x['path']).read_bytes()).hexdigest()==x['sha256']
out={'date':'2026-10-26','scope':'extracted text pages1-4 only; originals and full formulas pending','records_reused':rows,'journal':'research/reading/cola-initial-v1.jsonl','text_pages':[1,2,3,4],'original_pages':[],'new_full_paper_credit':0,'next':'view original page4 then continue text page5; other original-page review remains pending'}
(R/'research/manifests/cola-initial-v1.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
print('Recorded partial text reading only, five existing source identities reused.')
