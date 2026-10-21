"""Preserve v1; fix the companion page identity and include its cited reading note."""
import hashlib,json,zipfile
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'research/tinystories-formal-v1';P=R/'docs/public/labs/125-tinystories-audit'
sha=lambda b:hashlib.sha256(b).hexdigest()
old=P/'tinystories-audit-v1.zip';old_sha=sha(old.read_bytes())
with zipfile.ZipFile(old) as z:payload={name:z.read(name) for name in z.namelist()}
before=dict(payload)
payload['docs/zh-cn/labs/tinystories-audit.md']=(R/'docs/zh-cn/labs/tinystories-audit.md').read_bytes()
note='research/reading/tinystories-primary-v1.md';payload[note]=(R/note).read_bytes()
payload['SOURCES.txt']+='\n附入tinystories-primary-v1.md历史阅读记录；其中“制作稿”是接站前状态，原文保留。完整研究制作过程的其他文件仍在项目仓库。\n'.encode('utf-8')
payload['MANIFEST.json']=(json.dumps({'scope':'all archive members except this manifest itself','files':[{'path':n,'bytes':len(b),'sha256':sha(b)} for n,b in sorted(payload.items()) if n!='MANIFEST.json']},ensure_ascii=False,indent=2)+'\n').encode('utf-8')
new=P/'tinystories-audit-v2.zip';assert not new.exists()
with zipfile.ZipFile(new,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for name,data in sorted(payload.items()):
        item=zipfile.ZipInfo(name,date_time=(2026,10,21,0,0,0));item.compress_type=zipfile.ZIP_DEFLATED;item.external_attr=0o644<<16;z.writestr(item,data)
with zipfile.ZipFile(new) as z:
    for name,data in payload.items():assert z.read(name)==data
assert sha(old.read_bytes())==old_sha
(O/'sha256sums-before-v2.txt').write_bytes((P/'SHA256SUMS.txt').read_bytes())
assets=[{'site':'/labs/125-tinystories-audit/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in sorted(P.iterdir()) if p.name!='SHA256SUMS.txt']
(P/'SHA256SUMS.txt').write_text(''.join(f"{a['sha256']}  {Path(a['site']).name}\n" for a in assets),encoding='utf-8')
p=P/'SHA256SUMS.txt';assets.append({'site':'/labs/125-tinystories-audit/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())})
(O/'downloads-v2.json').write_text(json.dumps(assets,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
report={'archive':new.relative_to(R).as_posix(),'members':len(payload),'bytes':new.stat().st_size,'sha256':sha(new.read_bytes()),
        'old_archive_unchanged':old_sha,'changed_members':[n for n in before if before[n]!=payload[n]],'added_members':sorted(set(payload)-set(before))}
(O/'package-v2.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(report,ensure_ascii=False))
