from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
meta=R/'docs/zh-cn'
for index,slug in enumerate(['models/glm53','papers/sao','papers/mhc','labs/index-pool','labs/sao-credit','labs/mhc-mixing']):
 p=meta/(slug+'.md');s=p.read_text(encoding='utf-8');_,front,body=s.split('---',2);j=json.loads(front)
 j['sources']=[j['sources'][i] for i in [[0,1,2,3,4],[3],[4,2,1],[1,2],[3],[4,2]][index]]
 p.write_bytes(('---\n'+json.dumps(j,ensure_ascii=False,indent=2)+'\n---'+body).encode())
old=D/'prior-packages';old.mkdir()
for lab,stem in [('134-sao-credit','sao-credit'),('135-mhc-mixing','mhc-mixing')]:
 directory=R/'docs/public/labs'/lab;p=directory/(stem+'-v1.zip');(old/p.name).write_bytes(p.read_bytes())
 with zipfile.ZipFile(p) as z:entries=[(x,z.read(x)) for x in z.infolist()]
 content=dict((info.filename,b) for info,b in entries);readme='lab'+lab[:3]+'/README.md'
 t=content[readme].decode()
 if lab.startswith('134'):
  t=t.replace('[Lab131](https://arxiv.org/abs/2607.07508v1)','[Lab131](https://github.com/DocJlm/llm-from-zero/blob/955e3567ea1852577f60bdb5862dd483672d32c3/labs/131-glm5-async-credit/README.md)')
 else:
  t=t[:t.index('维护资料另有')]+'相关[固定Flash混合层源码](https://github.com/huggingface/transformers/blob/360d22e2d1183af882ad437bfc74ce3337065f5d/src/transformers/models/glm5_next/modeling_glm5_next.py#L218)供进一步对照；本包只执行原创矩阵脚本。\n'
 content[readme]=t.encode();man='lab'+lab[:3]+'/MANIFEST.json';j=json.loads(content[man])
 next(r for r in j['files'] if r['member']==readme)['member_sha256']=hashlib.sha256(content[readme]).hexdigest()
 content[man]=(json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode()
 with zipfile.ZipFile(p,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for info,_ in entries:z.writestr(info,content[info.filename])
 sums=''.join(hashlib.sha256(x.read_bytes()).hexdigest()+'  '+x.name+'\n' for x in sorted(directory.iterdir()) if x.name!='SHA256SUMS.txt')
 (directory/'SHA256SUMS.txt').write_bytes(sums.encode())
assets=json.loads((D/'public-assets.json').read_bytes())
for row in assets:
 p=R/row['path'];row['sha256']=hashlib.sha256(p.read_bytes()).hexdigest();row['bytes']=p.stat().st_size
(D/'public-assets.json').write_bytes((json.dumps(assets,ensure_ascii=False,indent=2)+'\n').encode())
print('Book sources narrowed to actual topic; two standalone links corrected; prior drafts retained outside public assets')
