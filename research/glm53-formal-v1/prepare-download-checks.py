from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
assets=json.loads((D/'public-assets.json').read_bytes());body=(D/'browser-downloads-body.js').read_text(encoding='utf-8')
for lab in ['133','134','135']:
 rows=[r for r in assets if ('/labs/'+lab+'-') in r['url']]
 (D/f'browser-downloads-{lab}.js').write_bytes(body.replace('__ASSETS__',json.dumps(rows,ensure_ascii=False)).encode())
print('26 public assets distributed across three real-download checks')
