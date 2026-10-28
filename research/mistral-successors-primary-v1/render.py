import os as _book_tool_os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references'/D.name
exe=(_book_tool_os.environ.get('LLM_BOOK_PDFTOPPM') or _book_tool_os.path.expanduser('~').replace('\\', '/') + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdftoppm.exe')
out=S/'ministral3-original-pages';out.mkdir()
def render(page):
 path=out/f'p{page:02d}'
 command=[exe,'-f',str(page),'-l',str(page),'-singlefile','-r','150','-png',str(S/'ministral3-v1.pdf'),str(path)]
 p=subprocess.run(command,capture_output=True,check=True)
 file=path.with_suffix('.png');b=file.read_bytes()
 return {'page':page,'path':file.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'command':command,'stderr':p.stderr.decode('utf8',errors='replace'),'viewed_by_rendering':False}
with ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(render,[2,3,4,7,8,9,10]))
with (D/'rendered.json').open('x',encoding='utf8') as f:json.dump(rows,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'rendered_pages':len(rows),'view_credit':0}))
