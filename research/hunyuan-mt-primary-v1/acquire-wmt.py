from pathlib import Path
import hashlib,json,subprocess,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/hunyuan-mt-primary-v1'
opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}));files=[];papers=[]
for key in ['2025.wmt-1.22','2025.wmt-1.36']:
    for ext,address in [('pdf','https://aclanthology.org/'+key+'.pdf'),('html','https://aclanthology.org/'+key+'/')]:
        with opener.open(address,timeout=45) as response:raw=response.read()
        if ext=='pdf':assert raw.startswith(b'%PDF-')
        p=C/'papers'/(key+'.'+ext)
        with p.open('xb') as f:f.write(raw)
        files.append({'path':p.relative_to(R).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'url':address,'kind':'paper_pdf' if ext=='pdf' else 'paper_metadata','reading_status':'not_read_at_acquisition'})
    out=C/'extracted'/key;out.mkdir(parents=True,exist_ok=False)
    subprocess.run(['pdftotext','-layout','-enc','UTF-8',str(C/'papers'/(key+'.pdf')),str(out/'all.txt')],check=True)
    pages=(out/'all.txt').read_text('utf8').split('\f')
    if not pages[-1].strip():pages.pop()
    for i,text in enumerate(pages,1):(out/f'page-{i:03d}.txt').write_text(text,'utf8')
    papers.append({'version':key,'pages':len(pages),'read_credit':0})
    print(json.dumps(papers[-1]),flush=True)
(D/'wmt-acquisition.json').write_text(json.dumps({'files':files,'papers':papers,'scope':'Resolve competition-system and metric scope; acquisition itself grants no reading credit'},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
