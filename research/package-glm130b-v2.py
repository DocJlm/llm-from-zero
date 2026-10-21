"""Keep v1 and add the two authored prerequisite companions it omitted."""
from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[1];O=R/'research/glm130b-formal-v1';P=R/'docs/public/labs/127-glm130b-gradient-shrink'
sha=lambda b:hashlib.sha256(b).hexdigest();old=P/'glm130b-gradient-shrink-v1.zip';old_sha=sha(old.read_bytes())
with zipfile.ZipFile(old) as z:payload={name:z.read(name) for name in z.namelist()}
before=dict(payload)
for name in ['docs/zh-cn/labs/glm130b-gradient-shrink.md','docs/zh-cn/course/03-math-ml/chain-rule-computation-graphs.md','docs/zh-cn/course/03-math-ml/linear-regression-gradient-descent.md']:payload[name]=(R/name).read_bytes()
companion='docs/zh-cn/course/04-neural-networks/autograd.md'
for stem in ['chain-rule-computation-graphs','linear-regression-gradient-descent']:
    source=f'](../03-math-ml/{stem})'.encode();assert payload[companion].count(source)==1
    payload[companion]=payload[companion].replace(source,f'](../03-math-ml/{stem}.md)'.encode(),1)
payload['START.txt']+='\n本v2补齐自动求导页引用的两篇基础课程，并仅在包内为两处相对链接补.md扩展名。页面交互仍需完整网站。v1包缺少这两篇伴随页，原历史包保留。\n'.encode('utf-8')
payload['SOURCE-NOTES.md']+='\n本v2增加本书已有的链式法则与线性回归课程，未新增上游阅读信用。包内自动求导页两处相对链接补.md扩展名，正文与源码站点保持各自身份；其余课程正文未修改。\n'.encode('utf-8')
payload['MANIFEST.json']=(json.dumps({'scope':'all members except this manifest','files':[{'path':n,'bytes':len(b),'sha256':sha(b)} for n,b in sorted(payload.items()) if n!='MANIFEST.json']},ensure_ascii=False,indent=2)+'\n').encode('utf-8')
archive=P/'glm130b-gradient-shrink-v2.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for n,b in sorted(payload.items()):
        item=zipfile.ZipInfo(n,(2026,10,21,0,0,0));item.compress_type=zipfile.ZIP_DEFLATED;item.external_attr=0o644<<16;z.writestr(item,b)
with zipfile.ZipFile(archive) as z:
    for n,b in payload.items():assert z.read(n)==b
assert sha(old.read_bytes())==old_sha
(O/'sha256sums-before-v2.txt').write_bytes((P/'SHA256SUMS.txt').read_bytes())
assets=[{'site':'/labs/127-glm130b-gradient-shrink/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in sorted(P.iterdir()) if p.name!='SHA256SUMS.txt']
(P/'SHA256SUMS.txt').write_bytes(''.join(f"{a['sha256']}  {Path(a['site']).name}\n" for a in assets).encode())
p=P/'SHA256SUMS.txt';assets.append({'site':'/labs/127-glm130b-gradient-shrink/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())})
report={'archive':archive.relative_to(R).as_posix(),'members':len(payload),'bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes()),'old_archive_unchanged':old_sha,'added_members':sorted(set(payload)-set(before)),'changed_members':[n for n in before if before[n]!=payload[n]]}
for name,v in [('downloads-v2.json',assets),('package-v2.json',report)]: (O/name).write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(report))
