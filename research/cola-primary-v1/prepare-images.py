import os as _book_tool_os
from pathlib import Path
import subprocess,json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/cola-primary-v1/rendered';C.mkdir(parents=True,exist_ok=False)
exe=(_book_tool_os.environ.get('LLM_BOOK_PDFTOPPM') or _book_tool_os.path.expanduser('~').replace('\\', '/') + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdftoppm.exe')
p=subprocess.run([exe,'-scale-to','1800','-png',str(R/'.references/stable-diffcoder-primary-v1/papers/cola-v1.pdf'),str(C/'page')],capture_output=True)
(D/'renderer-raw.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0
files=[]
for path in sorted(C.glob('*.png')):
    b=path.read_bytes();files.append({'path':path.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'reading_status_at_creation':'not_viewed'})
assert len(files)==99
(D/'image-preparation.json').write_text(json.dumps({'files':files,'images_rendered':99,'images_automatically_read':0},ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
print('Rendered99 pages; no automatic reading credit.')
