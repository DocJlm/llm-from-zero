from pathlib import Path
import subprocess,shutil,json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-3d-primary-v1';rows=[]
assert json.loads((D/'acquisition-v1.status.json').read_bytes())['exit_code']==0
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
for name in ['3d1-v5','3d2-v5','3d21-v1','3d25-v1']:
    pdf=C/'papers'/(name+'.pdf');out=C/'papers'/(name+'.layout.txt');assert not out.exists()
    subprocess.run([shutil.which('pdftotext'),'-enc','UTF-8','-layout',str(pdf),str(out)],check=True)
    raw=out.read_bytes().decode('utf8',errors='surrogatepass');surrogates=sum(0xd800<=ord(c)<=0xdfff for c in raw)
    if surrogates:
        fixed=raw.encode('utf-16-le',errors='surrogatepass').decode('utf-16-le')
        normalized=C/'papers'/(name+'.layout-unicode.txt');normalized.write_text(fixed,encoding='utf8',newline='\n')
    else:fixed=raw;normalized=out
    assert '\ufffd' not in fixed and not any(0xd800<=ord(c)<=0xdfff for c in fixed)
    pages=fixed.split('\f');pages=pages[:-1] if not pages[-1].strip() else pages
    folder=C/'papers'/(name+'-pages');folder.mkdir(exist_ok=False);texts=[]
    for i,s in enumerate(pages,1):
        p=folder/f'{i:03d}.txt';p.write_text(s,encoding='utf8',newline='\n');texts.append({'page':i,**rec(p)})
    rows.append({'paper':name,'pdf':rec(pdf),'raw_text':rec(out),'normalized_text':rec(normalized),'valid_surrogate_code_units_combined':surrogates,'pages':len(pages),'page_texts':texts,'reading':'extracted_not_read'})
with (D/'paper-extraction.json').open('x',encoding='utf8') as f:json.dump({'passed':True,'extractor':shutil.which('pdftotext'),'papers':rows},f,ensure_ascii=False,indent=2);f.write('\n')
print([{'paper':r['paper'],'pages':r['pages'],'surrogate_units':r['valid_surrogate_code_units_combined']} for r in rows])
