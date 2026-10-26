"""Acquire the two official data summaries separately from architecture reports."""
import os as _book_tool_os
from pathlib import Path
from urllib.request import build_opener,ProxyHandler,Request
from html.parser import HTMLParser
import concurrent.futures,datetime,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references'/D.name
P=Path((_book_tool_os.environ.get('LLM_BOOK_POPPLER_BIN') or _book_tool_os.path.expanduser('~').replace('\\', '/') + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin'))
T='C:/Program Files/Git/mingw64/bin/pdftotext.exe'
def record(p,kind):
    b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'kind':kind,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def fetch(url,path,kind):
    with build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'})).open(Request(url,headers={'User-Agent':'llm-from-zero-primary-audit'}),timeout=55) as r:
        b=r.read();resolved=r.url;status=r.status
    if kind=='PDF':assert b.startswith(b'%PDF')
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(b)
    return {**record(path,kind),'url':resolved,'requested_url':url,'http_status':status,'reading_state_at_acquisition':'unread'}
class Page(HTMLParser):
    def __init__(self):super().__init__();self.skip=0;self.text=[]
    def handle_starttag(self,t,a):
        if t in ['head','script','style']:self.skip+=1
        if not self.skip and t in ['div','p','h1','h2','li','br']:self.text.append('\n')
    def handle_endtag(self,t):
        if t in ['head','script','style']:self.skip=max(0,self.skip-1)
        if not self.skip and t in ['div','p','h1','h2','li']:self.text.append('\n')
    def handle_data(self,s):
        if not self.skip:self.text.append(s)
index=fetch('https://seed.bytedance.com/transparency',C/'pages/transparency.html','HTML')
parser=Page();parser.feed((R/index['path']).read_text('utf8'));txt='\n'.join(s.strip() for s in ''.join(parser.text).splitlines() if s.strip())+'\n'
idxtext=C/'pages/transparency.txt';idxtext.write_text(txt,encoding='utf8',newline='\n')
def prepare(version):
    name='seedance'+version.replace('.','')+'-data-v1'
    url='https://lf3-static.bytednsdoc.com/obj/eden-cn/lapzild-tss/ljhwZthlaukjlkulzlp/transparency/20260803/Public%20Summary%20of%20Training%20Data%20Content%20for%20Seedance%20'+version+'.pdf'
    pdf=C/'papers'/(name+'.pdf');primary=fetch(url,pdf,'PDF');dest=C/'text'/name;dest.mkdir()
    info=subprocess.check_output([str(P/'pdfinfo.exe'),str(pdf)]);(dest/'pdfinfo.txt').write_bytes(info)
    pages=int(re.search(rb'Pages:\s+(\d+)',info).group(1));assert pages==6
    subprocess.run([T,'-layout','-enc','UTF-8',str(pdf),str(dest/'all.txt')],check=True)
    raw=(dest/'all.txt').read_text('utf8');parts=raw.split('\f')
    if not parts[-1].strip():parts.pop()
    assert len(parts)==pages
    images=C/'rendered'/name;images.mkdir(parents=True)
    subprocess.run([str(P/'pdftoppm.exe'),'-scale-to','1800','-png',str(pdf),str(images/'page')],capture_output=True,check=True)
    pngs=sorted(images.glob('page-*.png'));assert len(pngs)==pages;rows=[]
    for i,(text,png) in enumerate(zip(parts,pngs),1):
        target=dest/f'page-{i:03d}.txt';target.write_text(text,encoding='utf8',newline='\n')
        rows.append({'page':i,'text':record(target,'derived_page_text'),'image':record(png,'derived_page_image')})
    return {'name':name,'pages':pages,'kind':'training_data_disclosure_not_architecture_report','primary_sources':[primary],
      'page_records':rows,'extra_derived':[record(dest/'all.txt','derived_full_text'),record(dest/'pdfinfo.txt','derived_pdf_metadata')],'reading_credit':0}
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:docs=list(pool.map(prepare,['2.0','2.5']))
result={'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'documents':docs,'index':[index,record(idxtext,'derived_text')],'reading_credit':0}
with (D/'disclosure-index.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'data_disclosures':2,'pages':12,'index_lines':len(txt.splitlines()),'technical_report_credit':0}))
