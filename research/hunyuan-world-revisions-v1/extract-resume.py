"""Resume extraction after Poppler emitted UTF-8 encoded surrogate pairs."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/hunyuan-world-revisions-v1'
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
rawpath=C/'world15-tech.layout.txt';raw=rawpath.read_bytes().decode('utf8',errors='surrogatepass')
count=sum(0xd800<=ord(c)<=0xdfff for c in raw);assert count>0
# Strict UTF-16 roundtrip combines only valid pairs; unpaired units remain errors.
text=raw.encode('utf-16-le',errors='surrogatepass').decode('utf-16-le')
assert '\ufffd' not in text and not any(0xd800<=ord(c)<=0xdfff for c in text)
normalized=C/'world15-tech.layout-unicode.txt';assert not normalized.exists()
normalized.write_text(text,encoding='utf8',newline='\n')
pages=text.split('\f');pages=pages[:-1] if not pages[-1].strip() else pages
folder=C/'world15-tech-pages';folder.mkdir(exist_ok=False);rows=[]
for i,s in enumerate(pages,1):
    p=folder/f'{i:03d}.txt';p.write_text(s,encoding='utf8',newline='\n');rows.append({'page':i,**lock(p)})
sources=json.loads((D/'reused-source-locks.json').read_text('utf8'))
pdf=R/next(x['path'] for x in sources if Path(x['path']).name=='world15-tech.pdf')
save(D/'extraction-first-failure.json',{'command':'prepare.py','failed_check':'surrogate unit assertion','failure_observed':True,
     'shell_last_command_was_rg':'shell exit0 did not indicate prepare.py success','original_raw_text':lock(rawpath),
     'original_script':lock(D/'prepare.py'),'restarted_download_or_initializer':False})
save(D/'technical-report-extraction.json',{'paper':'world15-tech','pdf':lock(pdf),'raw_text':lock(rawpath),
     'normalized_text':lock(normalized),'valid_surrogate_units_combined':count,'pages':len(pages),'page_texts':rows,'status':'extracted_not_read'})
print(json.dumps({'passed':True,'technical_report_pages':len(pages),'surrogate_units_combined':count,'reading_credit':0}))
