from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;B=D/'before-build-v2';B.mkdir()
files=['docs/zh-cn/labs/prefix-requests.md','docs/.vitepress/theme/components/WindowFifoLab.vue','research/minimax-m2-formal-v1/published-assets.json','research/minimax-m2-formal-v1/asset-mapping.json','docs/public/labs/138-prefix-requests/SHA256SUMS.txt']
for name in files:
 p=B/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
A=R/'docs/public/labs/138-prefix-requests';mapping=json.loads((D/'asset-mapping.json').read_bytes());assets=json.loads((D/'published-assets.json').read_bytes())
for rel in ['data-v1/worlds.jsonl','data-v1/requests.jsonl']:
 old=mapping[rel];new=old+'.txt';source=A/old;dest=A/new
 assert source.resolve().parent==A.resolve() and dest.resolve().parent==A.resolve() and not dest.exists()
 source.rename(dest);mapping[rel]=new
 for item in assets:
  if item['path']==source.relative_to(R).as_posix():item['path']=dest.relative_to(R).as_posix()
p=R/'docs/zh-cn/labs/prefix-requests.md';s=p.read_text(encoding='utf8');old='/labs/138-prefix-requests/data-v1-requests.jsonl';assert s.count(old)==1;p.write_text(s.replace(old,old+'.txt'),encoding='utf8',newline='\n')
p=R/'docs/.vitepress/theme/components/WindowFifoLab.vue';s=p.read_text(encoding='utf8');old='<strong><span data-value="short">{{result.firstFourShort*100}}</span>%</strong>';assert s.count(old)==1;p.write_text(s.replace(old,'<strong data-value="short">{{result.firstFourShort*100}}%</strong>'),encoding='utf8',newline='\n')
checksum=A/'SHA256SUMS.txt';checksum.write_text(''.join(x['sha256']+'  '+Path(x['path']).name+'\n' for x in assets if x['path']!=checksum.relative_to(R).as_posix()),encoding='utf8',newline='\n')
for item in assets:
 p=R/item['path'];item['bytes']=p.stat().st_size;item['sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
(D/'published-assets.json').write_text(json.dumps(assets,ensure_ascii=False,indent=2)+'\n',encoding='utf8');(D/'asset-mapping.json').write_text(json.dumps(mapping,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(D/'build-v2-change.json').write_text(json.dumps({'reason':'VitePress treated .jsonl link as page;content files existed. Use .jsonl.txt web download names,byte-identical tooriginal;ZIP unchanged.','also':'Avoid generic branch-metrics span rule splitting percentage byusing plain strong text;no numerical JSchange.','tests':'304existing/newtests passed before these link/CSS-only corrections;no algorithm change.'},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('fixed two web JSONL names and percentage display;Lab138ZIP/source unchanged')
