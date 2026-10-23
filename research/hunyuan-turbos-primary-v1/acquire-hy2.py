from acquire import *
import gzip,re
rows=batch([('discovery/hy2-reprint.html','https://developer.cloud.tencent.com/article/2598835'),('official/adp-model-introduction.html','https://cloud.tencent.com/document/product/1759/112876'),('official/hunyuan-home.html','https://hunyuan.tencent.com/')]);save('acquisition-hy2-discovery.json',rows)
for row in rows:
 if row.get('status')!=200:continue
 p=R/row['path'];b=p.read_bytes();b=gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b;q=p.with_name(p.stem+'.decoded.html');assert not q.exists();q.write_bytes(b);s=b.decode('utf8')
 if 'reprint' in p.name:
  for pattern in ['sourceUrl','originalUrl','original_url','source_url','mp.weixin','本文系转载']:
   for m in list(re.finditer(re.escape(pattern),s))[:3]:print(pattern,s[max(0,m.start()-90):m.start()+330])
