from acquire import *
import urllib.parse
targets=[]
for name,ids in [('hy3-preview',[12,13,14,15,16,17,18,19,20,38]),('hy3',[8,10])]:
 urls=json.loads((C/'official'/(name+'-content.links.json')).read_bytes())
 for i in ids:
  u=urls[i-1];suffix=Path(urllib.parse.urlsplit(u).path).suffix;targets.append(('official/images/'+name+'-'+str(i)+suffix,u))
rows=batch(targets)
for row in rows:
 for k in ['url','final_url']:
  if k in row:
   parts=urllib.parse.urlsplit(row[k]);row.setdefault(k+'_query_sha256',hashlib.sha256(parts.query.encode()).hexdigest());row[k]=urllib.parse.urlunsplit((parts.scheme,parts.netloc,parts.path,'',''))
save('acquisition-images-v1.json',{'scope':'Only adopted benchmark figures, no demonstration videos or linked personal documents','signed_public_URL_queries_retained_only_in_ignored_upstream_source':True,'sources':rows})
