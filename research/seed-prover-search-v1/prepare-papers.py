import os as _book_tool_os
from pathlib import Path
import hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references'/D.name
NATIVE=Path((_book_tool_os.environ.get('LLM_BOOK_POPPLER_BIN') or _book_tool_os.path.expanduser('~').replace('\\', '/') + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin'))
TEXT=Path('C:/Program Files/Git/mingw64/bin/pdftotext.exe')
rows=[]
for name in ['bfs-v3','delta-v1','bfs2-v2']:
    pdf=C/'papers'/(name+'.pdf');out=C/'extracted'/name;images=C/'rendered'/name
    out.mkdir(parents=True);images.mkdir(parents=True)
    info=subprocess.run([str(NATIVE/'pdfinfo.exe'),str(pdf)],capture_output=True,check=True).stdout
    (out/'pdfinfo.txt').write_bytes(info);pages=int(re.search(rb'Pages:\s+(\d+)',info).group(1))
    with (D/(name+'-render.log')).open('xb') as f:
        subprocess.run([str(TEXT),'-layout','-enc','UTF-8',str(pdf),str(out/'full.txt')],stdout=f,stderr=subprocess.STDOUT,check=True)
        text=(out/'full.txt').read_text('utf-8').split('\f');assert len(text)==pages+1 and not text[-1].strip()
        for i,body in enumerate(text[:-1],1):(out/f'page-{i:03}.txt').write_text(body,encoding='utf-8',newline='\n')
        subprocess.run([str(NATIVE/'pdftoppm.exe'),'-scale-to','1800','-png',str(pdf),str(images/'page')],stdout=f,stderr=subprocess.STDOUT,check=True)
    assert len(list(images.glob('page-*.png')))==pages
    rows.append({'name':name,'pages':pages,'pdf_bytes':pdf.stat().st_size,
                 'pdf_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),'prepared_not_automatically_read':True})
    print(name,pages,flush=True)
derived=[]
for folder in ['extracted','rendered']:
    for p in sorted((C/folder).rglob('*')):
        if p.is_file():
            b=p.read_bytes();derived.append({'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
with (D/'paper-preparation.json').open('x',encoding='utf-8',newline='\n') as f:
    json.dump({'papers':rows,'derived_files':derived,'reading_credit':0},f,indent=2);f.write('\n')
print(json.dumps(rows))
