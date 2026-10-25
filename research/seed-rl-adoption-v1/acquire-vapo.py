from pathlib import Path
import hashlib,json,subprocess,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/seed-rl-adoption-v1';version='2504.05118v3'
opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}));rows=[]
for prefix,suffix in [('abs','html'),('pdf','pdf')]:
 url='https://arxiv.org/'+prefix+'/'+version
 with opener.open(url,timeout=45) as response:raw=response.read()
 if suffix=='pdf':assert raw.startswith(b'%PDF-')
 p=C/(version+'.'+suffix)
 with p.open('xb') as f:f.write(raw)
 rows.append({'path':p.relative_to(R).as_posix(),'url':url,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'reading_status_at_acquisition':'not_read'})
out=C/'text';out.mkdir();subprocess.run(['pdftotext','-layout','-enc','UTF-8',str(C/(version+'.pdf')),str(out/'all.txt')],check=True)
pages=(out/'all.txt').read_text('utf8').split('\f')
if not pages[-1].strip():pages.pop()
for i,text in enumerate(pages,1):(out/f'page-{i:03d}.txt').write_text(text,encoding='utf8',newline='\n')
images=C/'images';images.mkdir();subprocess.run(['pdftoppm','-scale-to','1800','-png',str(C/(version+'.pdf')),str(images/'page')],check=True,capture_output=True)
result={'sources':rows,'text_pages':len(pages),'characters':sum(map(len,pages)),'rendered_pages':len(list(images.glob('*.png'))),'reading_credit_from_acquisition':0}
(D/'vapo-acquisition.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps(result))
