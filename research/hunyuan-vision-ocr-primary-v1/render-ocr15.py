import os as _book_tool_os
from pathlib import Path
import subprocess,json,hashlib
R=Path(__file__).resolve().parents[2]; D=Path(__file__).resolve().parent
C=R/'.references/hunyuan-vision-ocr-primary-v1'; pdf=C/'papers/ocr15-v3.pdf'
exe=Path((_book_tool_os.environ.get('LLM_BOOK_PDFTOPPM') or _book_tool_os.path.expanduser('~').replace('\\', '/') + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdftoppm.exe'))
dest=C/'papers/ocr15-v3-render'; dest.mkdir(exist_ok=False); rows=[]
for n in [5,6,9,13,14,15,16,17,18,19,29,30,32,34,35,36,38]:
    base=dest/f'page-{n:03d}'
    subprocess.run([str(exe),'-f',str(n),'-l',str(n),'-singlefile','-scale-to','2200','-png',str(pdf),str(base)],check=True,stdout=subprocess.DEVNULL)
    p=base.with_suffix('.png');rows.append({'page':n,'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'reading':'rendered_not_viewed'})
    print(n,flush=True)
with (D/'ocr15-rendered-pages.json').open('x',encoding='utf8') as f:
    json.dump(rows,f,ensure_ascii=False,indent=2);f.write('\n')
