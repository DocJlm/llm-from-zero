import os as _book_tool_os
from pathlib import Path
import hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/seed-code-primary-v1'
POP=Path((_book_tool_os.environ.get('LLM_BOOK_POPPLER_BIN') or _book_tool_os.path.expanduser('~') + '\\.cache\\codex-runtimes\\codex-primary-runtime\\dependencies\\native\\poppler\\Library\\bin'))
TXT=r'C:\Program Files\Git\mingw64\bin\pdftotext.exe'
records=[];papers=[]
def register(p,kind):records.append({'path':p.relative_to(R).as_posix(),'kind':kind,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'reading_status_at_creation':'unread'})
for name,rel,render in [('seed-coder-v2','papers/seed-coder-v2.pdf',True),('seed-coder-repo','repo/Seed-Coder.pdf',False),('seed-diffusion-v1','papers/seed-diffusion-v1.pdf',True)]:
    source=C/rel;out=C/'extracted'/name;out.mkdir(parents=True,exist_ok=True)
    info=subprocess.check_output([str(POP/'pdfinfo.exe'),str(source)])
    if (out/'pdfinfo.txt').exists():assert (out/'pdfinfo.txt').read_bytes()==info
    else:(out/'pdfinfo.txt').write_bytes(info)
    register(out/'pdfinfo.txt','PDF_metadata')
    n=int(re.search(rb'Pages:\s*(\d+)',info).group(1))
    raw=out/'raw.txt'
    if not raw.exists():subprocess.run([TXT,'-layout','-enc','UTF-8',str(source),str(raw)],check=True)
    register(raw,'PDF_text_raw')
    decoded=raw.read_bytes().decode('utf8','surrogatepass')
    pairs=list(re.finditer('[\ud800-\udbff][\udc00-\udfff]',decoded))
    text=re.sub('[\ud800-\udbff][\udc00-\udfff]',lambda m:chr(0x10000+((ord(m.group()[0])-0xd800)<<10)+(ord(m.group()[1])-0xdc00)),decoded)
    unresolved=[{'page':text[:m.start()].count('\f')+1,'codepoint':hex(ord(m.group())),
                 'context_ascii':text[max(0,m.start()-30):m.end()+30].encode('unicode_escape').decode('ascii')}
                for m in re.finditer('[\ud800-\udfff]',text)]
    text=re.sub('[\ud800-\udfff]',lambda m:'[UNMAPPED-SURROGATE:'+hex(ord(m.group()))+']',text)
    pages=text.replace('\r\n','\n').split('\f');assert len(pages)==n+1 and not pages[-1].strip()
    for i,page in enumerate(pages[:-1],1):
        p=out/f'page-{i:03d}.txt'
        with p.open('x',encoding='utf8',newline='\n') as f:f.write(page)
        register(p,'PDF_page_text')
    if render:
        dst=C/'rendered'/name;dst.mkdir(parents=True,exist_ok=True)
        subprocess.run([str(POP/'pdftoppm.exe'),'-scale-to','1800','-png',str(source),str(dst/'page')],check=True)
        images=sorted(dst.glob('page-*.png'));assert len(images)==n
        for p in images:register(p,'PDF_page_render')
    papers.append({'name':name,'source':source.relative_to(R).as_posix(),'pages':n,'rendered':n if render else 0,'text_characters':len(text),'replacement_characters':text.count('\ufffd'),'normalized_valid_surrogate_pairs':len(pairs),'affected_pages':sorted({decoded[:m.start()].count('\f')+1 for m in pairs}),'unresolved_markers':unresolved})
    print(papers[-1],flush=True)
with (D/'paper-preparation.json').open('x',encoding='utf8',newline='\n') as f:json.dump({'papers':papers,'files':records,'reading_credit':0},f,ensure_ascii=False,indent=2);f.write('\n')
