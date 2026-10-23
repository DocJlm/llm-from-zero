from acquire import *
import re,gzip
s=(C/'official/hunyuan-home.decoded.html').read_text(encoding='utf8');url=next(x for x in re.findall(r'src="([^"]+)"',s) if '/assets/js/index-' in x)
rows=batch([('discovery/home-index.js',url),('discovery/hy2-wechat-original.html','https://mp.weixin.qq.com/s/bIZq1KOEVUJIrBRgHiyZkA')]);save('acquisition-blog-discovery.json',rows)
for row in rows:
 if row.get('status')!=200:continue
 p=R/row['path'];b=p.read_bytes();b=gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b;q=p.with_name(p.stem+'.decoded'+p.suffix);assert not q.exists();q.write_bytes(b)
 if p.suffix=='.js':
  s=b.decode('utf8')
  for pattern in ['hy2','406','/api/','blogList','articles','config.json']:
   for m in list(re.finditer(re.escape(pattern),s,re.I))[:5]:print(pattern,s[max(0,m.start()-90):m.start()+160])
 else:print('wechat_title',re.findall(r'<title[^>]*>(.*?)</title>',b.decode('utf8'),re.S)[:1])
