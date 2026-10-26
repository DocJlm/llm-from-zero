import os as _book_tool_os
from pathlib import Path
import concurrent.futures,datetime,hashlib,json,re,subprocess,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/seed-2x-primary-v1'
old=json.loads((D/'start.json').read_bytes())['prior_cached_cards'];files=[];cards=[]
def info(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def download(row):
    name=Path(row['path']).name.split('-')[0]
    inventory=json.loads((C/'pages'/(name+'-landing-en-inventory.json')).read_bytes());assert row['url']in inventory['links']
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
    with opener.open(urllib.request.Request(row['url'],headers={'User-Agent':'Mozilla/5.0'}),timeout=55)as r:raw=r.read()
    p=C/'papers'/(name+'-fresh.pdf');p.parent.mkdir(exist_ok=True)
    with p.open('xb')as f:f.write(raw)
    current=info(p);return row,name,{**current,'url':row['url'],'kind':'fresh_official_PDF','same_bytes_as_cached':raw==(R/row['path']).read_bytes(),'cached_path':row['path']}
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as pool:downloads=list(pool.map(download,old))
for row,name,current in downloads:
    files.append(current);p=R/current['path'];out=C/'extracted'/name;out.mkdir(parents=True,exist_ok=False)
    tool=Path('C:/Program Files/Git/mingw64/bin/pdftotext.exe')
    subprocess.run([str(tool),'-layout','-enc','UTF-8',str(p),str(out/'raw.txt')],check=True)
    raw=(out/'raw.txt').read_bytes();decoded=raw.decode('utf8','surrogatepass')
    matches=list(re.finditer('[\ud800-\udbff][\udc00-\udfff]',decoded));surrogates=sum(0xD800<=ord(x)<=0xDFFF for x in decoded);assert len(matches)*2==surrogates
    normalized=decoded.encode('utf-16','surrogatepass').decode('utf-16')if matches else decoded
    pages=normalized.replace('\r\n','\n').split('\f')
    if not pages[-1].strip():pages.pop()
    for i,text in enumerate(pages,1):
        with(out/f'page-{i:03d}.txt').open('x',encoding='utf8',newline='\n')as f:f.write(text)
    pdfinfo=(_book_tool_os.environ.get('LLM_BOOK_PDFINFO') or _book_tool_os.path.expanduser('~').replace('\\', '/') + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdfinfo.exe')
    metadata=subprocess.check_output([pdfinfo,str(p)]).decode('utf8','replace')
    with(out/'pdfinfo.txt').open('x',encoding='utf8',newline='\n')as f:f.write(metadata)
    cards.append({'name':name,'source':current,'pages':len(pages),'text_characters':sum(map(len,pages)),
                  'normalization':{'valid_surrogate_pairs':len(matches),'affected_pages':sorted({decoded[:m.start()].count('\f')+1 for m in matches}),'replacement_characters_inserted':0},
                  'files':[info(f)for f in sorted(out.iterdir())],'reading_status':'extracted_not_read'})
data={'checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'PDFs':files,'cards':cards,'full_reading_credit_at_extraction':0}
with(D/'card-acquisition.json').open('x',encoding='utf8',newline='\n')as f:json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps([{k:x[k]for k in ['name','pages','text_characters','normalization','reading_status']}for x in cards],ensure_ascii=False))
print(json.dumps(files,ensure_ascii=False))
