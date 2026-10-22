from pathlib import Path
import json
O=Path(__file__).resolve().parent
r=json.loads((O/'ui-reference-v1.json').read_bytes())
for kind in ['pool','curriculum']:
 s=(O/f'browser-{kind}-body.js').read_text(encoding='utf-8').replace('__STATES__',json.dumps(r[kind],ensure_ascii=False))
 (O/f'browser-{kind}-v1.js').write_bytes(s.encode())
for kind in ['model','paper']:
 s=(O/'browser-article-body.js').read_text(encoding='utf-8').replace('__KIND__',json.dumps(kind))
 (O/f'browser-{kind}-v1.js').write_bytes(s.encode())
s=(O/'browser-downloads-body.js').read_text(encoding='utf-8').replace('__ASSETS__',(O/'downloads-v1.json').read_text(encoding='utf-8').strip())
(O/'browser-downloads-v1.js').write_bytes(s.encode())
print('browser state probes prepared')
