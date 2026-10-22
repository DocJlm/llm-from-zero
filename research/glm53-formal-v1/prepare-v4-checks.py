from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
raw=(D/'finish-v2-reviewed.log').read_text(encoding='utf-8')
v2=json.JSONDecoder().raw_decode(raw.split('### Result\n',1)[1].lstrip())[0]
(D/'browser-full-v2.json').write_text(json.dumps(v2,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assets=json.loads((D/'public-assets.json').read_bytes())
body=(D/'browser-downloads-body.js').read_text(encoding='utf-8')
rows=[x for x in assets if '/labs/134-' in x['url']]
(D/'browser-downloads-134-v4.js').write_text(body.replace('__ASSETS__',json.dumps(rows,ensure_ascii=False)).replace('final-v2/','final-v4/'),encoding='utf-8')
reset=(D/'browser-audit-reset.js').read_text(encoding='utf-8')
(D/'browser-audit-reset-v4.js').write_text(reset.replace('final build-v2','final build-v4 targeted corrections'),encoding='utf-8')
(D/'browser-search-v4.js').write_text((D/'browser-search.js').read_text(encoding='utf-8').replace('final-v2/','final-v4/'),encoding='utf-8')
(R/'output/playwright/glm53-formal/final-v4').mkdir(exist_ok=True)
out={'v2_saved':True,'interactions':[{'keys':list(x),'name':x.get('lab'),'states':x.get('states')} for x in v2['interactions']], 'v2_article_count':len(v2['articles']),'v2_download_assets':sum(len(x['assets']) for x in v2['downloads']),'v4_assets':len(rows)}
print(json.dumps(out,ensure_ascii=False))
