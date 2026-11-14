"""Verify the Pixtral pages, their interactive states and the downloaded CPU package."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import build_opener, ProxyHandler

from package import PUBLIC, verify

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCRATCH = ROOT/'.references/pixtral-pages-v1'
DIST = ROOT/'docs/.vitepress/dist'
CLI = sys.argv[1]
code = (HERE/'browser.js').read_text('utf8')
run = subprocess.run(['node',CLI,'-s=pixtralpages','run-code',code],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
log = run.stdout.decode('utf8',errors='replace')
(SCRATCH/'browser-cli.log').write_bytes(log.encode())
if run.returncode or '### Result\n' not in log or '### Error' in log:
    raise SystemExit(log[:2400])
web,_ = json.JSONDecoder().raw_decode(log.split('### Result\n',1)[1].lstrip())
assert not web['errors'] and len(web['layouts'])==24 and len(web['links'])==6
assert len(web['bookmarks'])==len(web['searches'])==3 and web['download']==PUBLIC.name
(HERE/'browser.json').write_bytes((json.dumps(web,ensure_ascii=False,indent=2)+'\n').encode())
subprocess.run([sys.executable,'-B','-X','utf8',str(HERE/'check-controls.py'),CLI],check=True,cwd=ROOT)
artifact=SCRATCH/'browser.zip'
rel=PUBLIC.relative_to(ROOT/'docs/public')
client=build_opener(ProxyHandler({}))
with client.open('http://127.0.0.1:4267/llm-from-zero/'+rel.as_posix(),timeout=20) as response:
    assert response.status==200 and response.read()==artifact.read_bytes()==PUBLIC.read_bytes()==(DIST/rel).read_bytes()
evidence=verify(artifact)
assert evidence==json.loads((HERE/'reader.json').read_bytes())
visual=HERE/'visual'
visual.mkdir(exist_ok=True)
shots={}
for location in web['screenshots']:
    source=ROOT/location
    dest=visual/source.name
    shutil.copyfile(source,dest)
    shots[dest.name]=sha256(dest.read_bytes()).hexdigest()
assert len(shots)==6
summary=dict(scenarios=24,layouts=24,links=6,bookmarks=3,searches=3,exercises=9,download=evidence,screenshots=shots)
(HERE/'acceptance.json').write_bytes((json.dumps(summary,ensure_ascii=False,indent=2)+'\n').encode())
print(summary)
