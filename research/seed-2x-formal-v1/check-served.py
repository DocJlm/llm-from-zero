from pathlib import Path
from urllib.request import build_opener,ProxyHandler
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
opener=build_opener(ProxyHandler({}));base='http://127.0.0.1:4220/llm-from-zero'
pages=[]
for slug,marker in [('models/seed-2x-agents','data-delivery-repeat'),('papers/seed-2x-evidence','data-delivery-rubric')]:
    with opener.open(base+'/zh-cn/'+slug,timeout=30) as response:
        assert response.status==200;raw=response.read()
    s=raw.decode('utf8');assert marker in s and '<h1' in s
    assert s.count('class="check-question"')==6
    assert 'katex-error' not in s
    if 'models/' in slug:assert '6 / 9' in s and '2 / 3' in s
    else:assert '26 / 40' in s and '61.25%' in s and '2 / 4' in s
    pages.append({'slug':slug,'bytes':len(raw),'SSR_widget_and_formula_present':True})
package=json.loads((D/'package.json').read_bytes())
with opener.open(base+'/labs/seed-delivery/seed-delivery-companion-v1.zip',timeout=30) as response:raw=response.read()
assert len(raw)==package['bytes'] and hashlib.sha256(raw).hexdigest()==package['sha256']
download=R/'output/playwright/seed-2x-formal-v1/downloaded-source.zip'
assert download.read_bytes()==raw
out={'passed':True,'pages':pages,'served_package_hash':package['sha256'],'browser_download_equal':True}
(D/'served-check.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps(out,ensure_ascii=False))
