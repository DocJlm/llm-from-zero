from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin,unquote
import concurrent.futures,datetime,hashlib,json,re,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/seed-2x-primary-v1'
class Page(HTMLParser):
    def __init__(self):super().__init__();self.skip=0;self.text=[];self.links=[];self.images=[];self.media=[]
    def handle_starttag(self,tag,attrs):
        if tag in ['script','style','head']:self.skip+=1
        a=dict(attrs)
        if self.skip:return
        if tag in ['h1','h2','h3','h4','p','li','div','section','br','tr','td','th']:self.text.append('\n')
        if tag=='a'and a.get('href'):self.links.append(a['href'])
        if tag=='img':self.images.append(a)
        if tag in ['video','audio','source']:self.media.append({'tag':tag,**a})
    def handle_endtag(self,tag):
        if tag in ['script','style','head']:self.skip=max(0,self.skip-1)
        if not self.skip and tag in ['h1','h2','h3','p','li','div','section','tr','td','th']:self.text.append('\n')
    def handle_data(self,data):
        if not self.skip:self.text.append(data)
def fetch(url):
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
    with opener.open(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=55)as r:return r.read(),r.url
def save(rel,raw,url,kind):
    p=C/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb')as f:f.write(raw)
    return {'path':p.relative_to(R).as_posix(),'url':url,'kind':kind,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'reading_status_at_acquisition':'not_read'}
def page(item):
    name,url=item;raw,final=fetch(url);parser=Page();parser.feed(raw.decode('utf8'))
    text='\n'.join(x.strip()for x in ''.join(parser.text).splitlines()if x.strip())+'\n'
    links=sorted({urljoin(final,x)for x in parser.links})
    inventory={'links':links,'images':parser.images,'media':parser.media,'redirected_url':final}
    records=[save('pages/'+name+'.html',raw,final,'official_HTML'),save('pages/'+name+'.txt',text.encode(),final,'derived_text'),save('pages/'+name+'-inventory.json',(json.dumps(inventory,ensure_ascii=False,indent=2)+'\n').encode(),final,'page_inventory')]
    return records,{'name':name,'text_lines':len(text.splitlines()),'pdf_links':[x for x in links if '.pdf'in unquote(x).lower()],'media_count':len(parser.media)}
items=[('seed2.0-launch-en','https://seed.bytedance.com/en/blog/seed-2-0-official-launch'),('seed2.0-landing-en','https://seed.bytedance.com/en/seed2'),
       ('seed2.1-landing-en','https://seed.bytedance.com/en/seed2_1'),('seed2.1-launch-en','https://seed.bytedance.com/en/blog/seed2-1-officially-released-advancing-ai-productivity')]
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as pool:results=list(pool.map(page,items))
data={'checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':[x for rows,_ in results for x in rows],'pages':[row for _,row in results],
      'full_reading_credit_at_acquisition':0,'media_played':False}
with(D/'page-acquisition.json').open('x',encoding='utf8',newline='\n')as f:json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(data['pages'],ensure_ascii=False))
