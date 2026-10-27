import os as _book_tool_os
from pathlib import Path
from urllib.request import build_opener,ProxyHandler,Request
import concurrent.futures,datetime,hashlib,json,os,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references'/D.name
P=Path((_book_tool_os.environ.get('LLM_BOOK_POPPLER_BIN') or _book_tool_os.path.expanduser('~').replace('\\', '/') + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin'));T=Path('C:/Program Files/Git/mingw64/bin/pdftotext.exe')
def save(path,b):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(b)
def record(path,**kw):
    b=path.read_bytes();return {'path':path.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),**kw}
def fetch(name,url):
    op=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}))
    with op.open(Request(url,headers={'User-Agent':'llm-from-zero-primary-audit'}),timeout=55) as res:b=res.read();resolved=res.url;status=res.status
    path=C/'official-copies'/(name+'.pdf');assert b.startswith(b'%PDF');save(path,b)
    txt=path.with_suffix('.txt');subprocess.run([str(T),'-layout','-enc','UTF-8',str(path),str(txt)],check=True)
    info=subprocess.check_output([str(P/'pdfinfo.exe'),str(path)]);save(path.with_suffix('.info.txt'),info)
    return [record(path,url=resolved,requested_url=url,http_status=status,kind='PDF',pages=int(re.search(rb'Pages:\s+(\d+)',info).group(1)),reading_credit=0),record(txt,kind='derived_text'),record(path.with_suffix('.info.txt'),kind='derived_pdf_metadata')]
items=[('seed3d1-official','https://lf3-static.bytednsdoc.com/obj/eden-cn/lapzild-tss/ljhwZthlaukjlkulzlp/seed3d.pdf'),('seed3d2-official','https://lf3-static.bytednsdoc.com/obj/eden-cn/lapzild-tss/ljhwZthlaukjlkulzlp/pdf/Seed3D_v2.pdf'),('da3-official-2025','https://depth-anything-3.github.io/assets/da3_tech_report_2025.pdf')]
rows=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    for result in pool.map(lambda item:fetch(*item),items):rows+=result
env=os.environ.copy();env['HTTPS_PROXY']='http://127.0.0.1:7897'
def api(path):return subprocess.check_output(['gh','api',path],env=env,cwd=R)
repo='ByteDance-Seed/Depth-Anything-3';commit_raw=api(f'repos/{repo}/commits/main');commit=json.loads(commit_raw)['sha'];base=C/'da3-repository'
save(base/'commit.json',commit_raw);rows.append(record(base/'commit.json',kind='GitHub_commit',url=f'https://api.github.com/repos/{repo}/commits/main'))
tree=api(f'repos/{repo}/git/trees/{commit}?recursive=1');save(base/'tree.json',tree);rows.append(record(base/'tree.json',kind='GitHub_tree',url=f'https://api.github.com/repos/{repo}/git/trees/{commit}?recursive=1'))
for file in ['README.md','LICENSE']:
    url=f'https://raw.githubusercontent.com/{repo}/{commit}/{file}';op=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}))
    with op.open(url,timeout=45) as response:b=response.read()
    save(base/file,b);rows.append(record(base/file,kind='source_file',url=url,commit=commit,reading_credit=0))
out={'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':rows,'repository':repo,'commit':commit,'connector_failure':'mcp__github__get_file_contents: Authentication Failed: Bad credentials','fallback':'Existing gh CLI for same public repository metadata; ordinary public raw file download.','reading_credit':0,'source_code_executed':False,'weights_downloaded':False}
save(D/'extra-acquisition.json',(json.dumps(out,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'files':len(rows),'commit':commit,'pdf_pages':[r['pages'] for r in rows if r['kind']=='PDF'],'reading_credit':0}))
