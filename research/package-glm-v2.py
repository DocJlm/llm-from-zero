"""Keep v1; update companion download URLs and clarify the reader's case path."""
from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[1];O=R/'research/glm-formal-v1';P=R/'docs/public/labs/126-glm-blank-infilling'
sha=lambda b:hashlib.sha256(b).hexdigest();old=P/'glm-blank-infilling-v1.zip';old_sha=sha(old.read_bytes())
with zipfile.ZipFile(old) as z:payload={name:z.read(name) for name in z.namelist()}
before=dict(payload);page='docs/zh-cn/labs/glm-blank-infilling.md';payload[page]=(R/page).read_bytes()
payload['MANIFEST.json']=(json.dumps({'scope':'all members except this manifest','files':[{'path':n,'bytes':len(b),'sha256':sha(b)} for n,b in sorted(payload.items()) if n!='MANIFEST.json']},ensure_ascii=False,indent=2)+'\n').encode('utf-8')
new=P/'glm-blank-infilling-v2.zip';assert not new.exists()
with zipfile.ZipFile(new,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for name,data in sorted(payload.items()):
        item=zipfile.ZipInfo(name,date_time=(2026,10,21,0,0,0));item.compress_type=zipfile.ZIP_DEFLATED;item.external_attr=0o644<<16;z.writestr(item,data)
with zipfile.ZipFile(new) as z:
    for name,data in payload.items():assert z.read(name)==data
assert sha(old.read_bytes())==old_sha
(P/'inspect_layout.py.txt').write_bytes((P/'inspect_layout.py').read_bytes())
(O/'sha256sums-before-v2.txt').write_bytes((P/'SHA256SUMS.txt').read_bytes())
assets=[{'site':'/labs/126-glm-blank-infilling/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in sorted(P.iterdir()) if p.name!='SHA256SUMS.txt']
(P/'SHA256SUMS.txt').write_bytes(''.join(f"{a['sha256']}  {Path(a['site']).name}\n" for a in assets).encode('utf-8'))
p=P/'SHA256SUMS.txt';assets.append({'site':'/labs/126-glm-blank-infilling/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())})
report={'archive':new.relative_to(R).as_posix(),'members':len(payload),'bytes':new.stat().st_size,'sha256':sha(new.read_bytes()),'old_archive_unchanged':old_sha,'changed_members':[n for n in before if before[n]!=payload[n]]}
for name,data in [('downloads-v2.json',assets),('package-v2.json',report)]: (O/name).write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps(report))
