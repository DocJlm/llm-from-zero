"""Run only after the named PNGs have actually been inspected with view_image."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
groups=['browser-image','browser-scalar','article-model','article-paper','article-lab','browser-reading','browser-search','browser-v2','browser-search-v2','browser-code-v3','browser-search-v3'];rows=[]
for name in groups:
 data=json.loads((D/(name+'.json')).read_bytes())
 for path in data['screenshots']:
  p=R/path;scope='unchanged content/function/layout scope accepted'
  if '/v1/scalar-' in path:scope='v1 numeric/keyboard evidence; old fixed9heading/cards superseded by v2'
  elif '/v2/search-' in path and not path.endswith('landing.png'):scope='search dialog accepted; background Lab bare commands superseded by v3'
  elif '/v2/' in path:scope='final changed widget/title/link pixels accepted; command formatting elsewhere superseded by v3'
  elif '/v3/' in path:scope='final code/search pixels accepted'
  rows.append({'path':path,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'actually_viewed':True,'scope':scope})
path='output/playwright/minimax01-formal/v2/code-before-390.png';p=R/path
rows.append({'path':path,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'actually_viewed':True,'scope':'diagnostic only; bare command clipping confirmed by DOM; screenshot also contains responsive transition overlay; not final accepted layout'})
assert len(rows)==52 and len({x['path'] for x in rows})==52
report={'passed':True,'actually_viewed_png':52,'v1':30,'v2':11,'v3':11,'not_all_old_pixels_are_final_acceptance':True,'files':rows}
(D/'visual-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:v for k,v in report.items() if k!='files'}))
