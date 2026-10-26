from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin,urlparse
import ast,json,hashlib,urllib.request,concurrent.futures
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/seed-modern-primary-v1'
node=next(n for n in ast.parse((D/'acquire.py').read_text(encoding='utf8')).body if isinstance(n,ast.ClassDef) and n.name=='Text');exec(compile(ast.Module(body=[node],type_ignores=[]),'own HTML parser','exec'))
def save(path,raw,url,kind):
 path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('xb') as f:f.write(raw)
 return {'path':path.relative_to(R).as_posix(),'url':url,'kind':kind,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'reading_status_at_acquisition':'not_read'}
def fetch(url):
 opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
 with opener.open(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=55) as r:return r.read()
def page(item):
 name,url=item;raw=fetch(url);p=Text();p.feed(raw.decode('utf8'));text='\n'.join(s.strip() for s in ''.join(p.parts).splitlines() if s.strip())+'\n'
 rows=[save(C/'pages'/(name+'.html'),raw,url,'official_html'),save(C/'pages'/(name+'.txt'),text.encode(),url,'derived_text'),save(C/'pages'/(name+'-images.json'),(json.dumps(p.images,ensure_ascii=False,indent=2)+'\n').encode(),url,'image_inventory')]
 return rows
items=[('seed1.6-blog-zh','https://seed.bytedance.com/zh/blog/seed1-6-%E7%B3%BB%E5%88%97%E6%A8%A1%E5%9E%8B%E6%8A%80%E6%9C%AF%E4%BB%8B%E7%BB%8D'),('livecodebench-pro-v1','https://arxiv.org/html/2506.11928v1')]
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:files=[x for rows in pool.map(page,items) for x in rows]
images=[x['src'] for x in json.loads((C/'pages/seed1.6-blog-zh-images.json').read_bytes()) if '/user-upload/' in x.get('src','')]
def img(pair):
 i,url=pair;return save(C/'images'/('seed1.6-zh-'+str(i).zfill(2)+Path(urlparse(url).path).suffix),fetch(url),url,'official_article_image')
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:files+=list(pool.map(img,enumerate(images,1)))
(D/'extra-acquisition.json').write_text(json.dumps({'files':files,'chinese_article_images':len(images),'full_reading_credit_at_acquisition':0},ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print({'files':len(files),'chinese_images':len(images)})
