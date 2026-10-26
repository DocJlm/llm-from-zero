import os as _book_tool_os
from pathlib import Path
import concurrent.futures,json,subprocess,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/seed-2x-primary-v1'
tool=(_book_tool_os.environ.get('LLM_BOOK_PDFTOPPM') or _book_tool_os.path.expanduser('~').replace('\\', '/') + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdftoppm.exe')
cards=json.loads((D/'card-acquisition.json').read_bytes())['cards']
def render(card):
    start=time.perf_counter();out=C/'rendered'/card['name'];out.mkdir(parents=True,exist_ok=False)
    subprocess.run([tool,'-png','-scale-to','1800',str(R/card['source']['path']),str(out/'page')],check=True)
    files=list(out.glob('page-*.png'));assert len(files)==card['pages']
    return {'name':card['name'],'rendered_pages':len(files),'seconds':time.perf_counter()-start,'actually_viewed_pages_at_render':0}
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as pool:rows=list(pool.map(render,cards))
with(D/'rendered.json').open('x',encoding='utf8',newline='\n')as f:json.dump(rows,f,indent=2);f.write('\n')
print(json.dumps(rows))
