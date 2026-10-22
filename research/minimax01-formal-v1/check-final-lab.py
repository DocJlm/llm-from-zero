from pathlib import Path
from urllib.request import urlopen
import hashlib,json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;BASE='http://127.0.0.1:4199/llm-from-zero'
def get(path):
 with urlopen(BASE+path,timeout=30) as r:assert r.status==200;return r.read()
html=get('/zh-cn/labs/lightning-state').decode();assert html.count('class="language-bash')==4 and '<pre><code>python' not in html
assets=[]
for row in json.loads((D/'published-assets.json').read_bytes()):
 p=R/row['path'];body=get('/'+p.relative_to(R/'docs/public').as_posix());assert body==p.read_bytes() and hashlib.sha256(body).hexdigest()==row['sha256'];assets.append(row['path'])
before=(D/'before-code-fix/docs/zh-cn/labs/lightning-state.md').read_text(encoding='utf8');after=(R/'docs/zh-cn/labs/lightning-state.md').read_text(encoding='utf8')
commands=re.findall(r'```bash\n([^\n]+)\n```',after);assert commands==re.findall(r'^    (python .+)$',before,flags=re.M)
report={'passed':True,'final_lab_HTTP':200,'fenced_commands':4,'commands_unchanged':commands,'asset_HTTP_SHA_rechecked':13,'assets':assets,'other_link_checks_inherited':'http-check.json: same links and anchors; only four code fences changed'}
(D/'http-final-v3.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:v for k,v in report.items() if k not in ['commands_unchanged','assets']}))
