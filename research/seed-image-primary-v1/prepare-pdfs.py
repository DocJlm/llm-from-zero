import os as _book_tool_os
from pathlib import Path
from urllib.request import build_opener,ProxyHandler,Request
import concurrent.futures,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references'/D.name
P=Path((_book_tool_os.environ.get('LLM_BOOK_POPPLER_BIN') or _book_tool_os.path.expanduser('~').replace('\\', '/') + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin'))
T=Path('C:/Program Files/Git/mingw64/bin/pdftotext.exe')
for tool in [P/'pdfinfo.exe',P/'pdftoppm.exe',T]:assert tool.is_file(),str(tool)
links=json.loads((C/'pages/transparency-links.json').read_bytes())
url=next(u for u in links if 'Seedream%205.0' in u and u.endswith('.pdf'))
opener=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}))
with opener.open(Request(url,headers={'User-Agent':'llm-from-zero-primary-audit'}),timeout=55) as response:raw=response.read();resolved=response.url
assert raw.startswith(b'%PDF');pdf=C/'papers/seedream5pro-data-summary-v1.pdf'
with pdf.open('xb') as f:f.write(raw)
extra={'path':pdf.relative_to(R).as_posix(),'requested_url':url,'url':resolved,'kind':'PDF','bytes':len(raw),
       'sha256':hashlib.sha256(raw).hexdigest(),'reading_state_at_acquisition':'unread'}
(D/'acquisition-support.json').write_text(json.dumps({'files':[extra],'reading_credit':0},indent=2)+'\n',encoding='utf-8')
def record(p,kind):
    b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'kind':kind,'reading_state_at_creation':'unread'}
def prepare(pdf):
    name=pdf.stem;dest=C/'text'/name;dest.mkdir(parents=True)
    info=subprocess.check_output([str(P/'pdfinfo.exe'),str(pdf)]);(dest/'pdfinfo.txt').write_bytes(info)
    pages=int(re.search(rb'Pages:\s+(\d+)',info).group(1));full=dest/'all.txt'
    subprocess.run([str(T),'-layout','-enc','UTF-8',str(pdf),str(full)],check=True)
    parts=full.read_text('utf-8').split('\f')
    if not parts[-1].strip():parts.pop()
    assert len(parts)==pages,(name,len(parts),pages)
    rows=[]
    for i,text in enumerate(parts,1):
        target=dest/f'page-{i:03d}.txt';target.write_text(text,encoding='utf-8',newline='\n')
        rows.append({'page':i,'lines':len(text.splitlines()),'characters':len(text),'text':record(target,'derived_page_text')})
    images=C/'rendered'/name;images.mkdir(parents=True)
    subprocess.run([str(P/'pdftoppm.exe'),'-scale-to','1800','-png',str(pdf),str(images/'page')],check=True,capture_output=True)
    pngs=sorted(images.glob('page-*.png'));assert len(pngs)==pages
    for row,png in zip(rows,pngs):row['image']=record(png,'derived_page_image')
    print(name,pages,flush=True)
    return {'name':name,'pdf':record(pdf,'PDF'),'pages':pages,'page_records':rows,
            'extra_derived':[record(dest/'pdfinfo.txt','derived_pdf_metadata'),record(full,'derived_full_text')],
            'preparation_only':True,'reading_credit':0}
rows=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
    for future in concurrent.futures.as_completed([pool.submit(prepare,p) for p in sorted((C/'papers').glob('*.pdf'))]):rows.append(future.result())
with (D/'pdf-index.json').open('x',encoding='utf-8',newline='\n') as f:json.dump({'documents':sorted(rows,key=lambda x:x['name']),'reading_credit':0},f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'documents':len(rows),'pages':sum(r['pages'] for r in rows),'reading_credit':0}))
