import os as _book_tool_os
from pathlib import Path
from urllib.parse import urlparse
import concurrent.futures,hashlib,json,subprocess,urllib.request,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/seed-modern-primary-v1';out=C/'extracted/seed1.8'
urls={'seed1.6-tech-en':'https://seed.bytedance.com/en/blog/introduction-to-techniques-used-in-seed1-6','seed1.6-tech-zh':'https://seed.bytedance.com/zh/seed1_6','seed1.6-landing-en':'https://seed.bytedance.com/en/seed1_6/','seed1.8-launch-en':'https://seed.bytedance.com/en/blog/official-release-of-seed1-8-a-generalized-agentic-model','seed1.8-landing-zh':'https://seed.bytedance.com/zh/seed1_8/'}
def info(p,url,kind):return {'path':p.relative_to(R).as_posix(),'url':url,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'kind':kind,'reading_status_at_acquisition':'not_read'}
files=[]
for name,url in urls.items():
 for ext,kind in [('.html','official_page'),('.txt','derived_text'),('-links.json','link_inventory'),('-images.json','image_inventory')]:files.append(info(C/'pages'/(name+ext),url,kind))
tool=Path((_book_tool_os.environ.get('LLM_BOOK_PDFTOTEXT') or _book_tool_os.path.expanduser('~').replace('\\', '/') + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdftotext.exe'))
pdf=R/'.references/seed-intake-v1/papers/seed1.8-card.pdf';rawpath=out/'all-poppler-v2.txt';assert not rawpath.exists()
if tool.exists():subprocess.run([str(tool),'-layout','-enc','UTF-8',str(pdf),str(rawpath)],check=True)
else:
 tool=Path('C:/Program Files/Git/mingw64/bin/pdftotext.exe');assert tool.exists();rawpath=out/'all.txt'
raw=rawpath.read_bytes();fix=None
try:text=raw.decode('utf8')
except UnicodeDecodeError:
 # PDF font mapping may emit UTF-16 surrogate pairs encoded separately. Merge only valid pairs, no replacement characters.
 decoded=raw.decode('utf8','surrogatepass');pairs=list(re.finditer('[\ud800-\udbff][\udc00-\udfff]',decoded));surrogates=sum(0xD800<=ord(ch)<=0xDFFF for ch in decoded);assert len(pairs)*2==surrogates
 text=decoded.encode('utf-16','surrogatepass').decode('utf-16');fix={'valid_surrogate_pairs_normalized':len(pairs),'affected_pages':sorted({decoded[:m.start()].count('\f')+1 for m in pairs}),'replacement_characters_inserted':0}
pages=text.replace('\r\n','\n').split('\f')
if not pages[-1].strip():pages.pop()
assert len(pages)==48
for i,t in enumerate(pages,1):
 with (out/f'page-{i:03d}.txt').open('x',encoding='utf8',newline='\n') as f:f.write(t)
images=[x['src'] for x in json.loads((C/'pages/seed1.6-tech-en-images.json').read_bytes()) if '/user-upload/' in x.get('src','')]
assert len(images)==8
def get(pair):
 i,url=pair;p=C/'images'/('seed1.6-'+str(i).zfill(2)+Path(urlparse(url).path).suffix);p.parent.mkdir(exist_ok=True)
 opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
 with opener.open(url,timeout=55) as response:raw=response.read()
 with p.open('xb') as f:f.write(raw)
 return info(p,url,'official_article_image')
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:files+=list(pool.map(get,enumerate(images,1)))
result={'files':files,'extracted_pages':48,'extraction_engine':str(tool),'normalization':fix,'text_characters':sum(map(len,pages)),'extracted_files':[info(p,pdf.relative_to(R).as_posix(),'derived_page_text') for p in sorted(out.glob('page-*.txt'))],'original_invalid_extraction_preserved':'extracted/seed1.8/all.txt','full_reading_credit_at_extraction':0}
(D/'acquisition.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print({k:v for k,v in result.items() if k not in ['files','extracted_files']})
