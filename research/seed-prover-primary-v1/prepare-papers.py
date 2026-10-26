import os as _book_tool_os
from pathlib import Path
import hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/seed-prover-primary-v1'
NATIVE=Path((_book_tool_os.environ.get('LLM_BOOK_POPPLER_BIN') or _book_tool_os.path.expanduser('~').replace('\\', '/') + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin'))
TEXT=Path('C:/Program Files/Git/mingw64/bin/pdftotext.exe')
rows=[]
for name in ['seed-prover-v2','seed-prover15-v1']:
    pdf=C/'papers'/(name+'.pdf');out=C/'extracted'/name;images=C/'rendered'/name
    out.mkdir(parents=True,exist_ok=False);images.mkdir(parents=True,exist_ok=False)
    info=subprocess.run([str(NATIVE/'pdfinfo.exe'),str(pdf)],capture_output=True,check=True).stdout
    (out/'pdfinfo.txt').write_bytes(info);pages=int(re.search(rb'Pages:\s+(\d+)',info).group(1))
    log=D/(name+'-render.log')
    with log.open('xb') as f:
        subprocess.run([str(TEXT),'-layout','-enc','UTF-8',str(pdf),str(out/'full.txt')],stdout=f,stderr=subprocess.STDOUT,check=True)
        text=(out/'full.txt').read_text('utf-8').split('\f');assert len(text)==pages+1 and not text[-1].strip()
        for i,body in enumerate(text[:-1],1):(out/f'page-{i:03}.txt').write_text(body,encoding='utf-8',newline='\n')
        subprocess.run([str(NATIVE/'pdftoppm.exe'),'-scale-to','1800','-png',str(pdf),str(images/'page')],stdout=f,stderr=subprocess.STDOUT,check=True)
    imagefiles=list(images.glob('page-*.png'));assert len(imagefiles)==pages
    rows.append({'name':name,'pages':pages,'text_pages':pages,'rendered_pages':pages,
     'pdf_bytes':pdf.stat().st_size,'pdf_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),
     'prepared_not_automatically_read':True})
derived=[]
for folder in ['extracted','rendered']:
    for p in sorted((C/folder).rglob('*')):
        if p.is_file():
            b=p.read_bytes();derived.append({'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
with (D/'paper-preparation.json').open('x',encoding='utf-8',newline='\n') as f:json.dump({'papers':rows,'derived_files':derived,'reading_credit':0},f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(rows))
