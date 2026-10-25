from pathlib import Path
import datetime,hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
C=R/'.references/hunyuan-world-revisions-v1';C.mkdir(exist_ok=False)
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert parent=='9db347d67aa80f82f072c624685a66f5d1190508'
save(D/'start.json',{'parent_commit':parent,'previous_goal_turn':'progress','date':datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   'scope':'Adopt relevant later revisions and distinct World1.5 report without retroactive attribution'})
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    dest=D/'before'/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,dest)
shutil.copyfile(R/'research/hunyuan-world-history-v1/run-command.py',D/'run-command.py')
manifest=json.loads((R/'research/manifests/hunyuan-world-history-v1.json').read_text('utf8'))
names=['mirror-v2.pdf','play-v2.pdf','world15-tech.pdf']
sources=[x for x in manifest['files'] if Path(x['path']).name in names]
assert len(sources)==3
for row in sources:assert lock(R/row['path'])=={k:row[k] for k in ['path','bytes','sha256']}
save(D/'reused-source-locks.json',[{k:x[k] for k in ['path','url','bytes','sha256']} for x in sources])
pdf=R/next(x['path'] for x in sources if Path(x['path']).name=='world15-tech.pdf')
out=C/'world15-tech.layout.txt'
subprocess.run([shutil.which('pdftotext'),'-enc','UTF-8','-layout',str(pdf),str(out)],check=True)
text=out.read_bytes().decode('utf8',errors='surrogatepass');assert '\ufffd' not in text
assert not any(0xd800<=ord(c)<=0xdfff for c in text)
pages=text.split('\f');pages=pages[:-1] if not pages[-1].strip() else pages
folder=C/'world15-tech-pages';folder.mkdir();rows=[]
for i,s in enumerate(pages,1):
    p=folder/f'{i:03d}.txt';p.write_text(s,encoding='utf8',newline='\n');rows.append({'page':i,**lock(p)})
save(D/'technical-report-extraction.json',{'paper':'world15-tech','pdf':lock(pdf),'text':lock(out),'pages':len(pages),
                                        'page_texts':rows,'status':'extracted_not_read'})
print(json.dumps({'parent':parent,'reused_PDFs':len(sources),'technical_report_pages':len(pages),'downloaded':0,'reading_credit':0}))
