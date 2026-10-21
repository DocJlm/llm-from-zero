"""Normalize extensionless companion Markdown links throughout the existing reader bundle."""
from pathlib import Path
import hashlib,json,posixpath,re,zipfile
R=Path(__file__).resolve().parents[1];O=R/'research/glm130b-formal-v1';P=R/'docs/public/labs/127-glm130b-gradient-shrink'
sha=lambda b:hashlib.sha256(b).hexdigest();old=P/'glm130b-gradient-shrink-v2.zip';old_sha=sha(old.read_bytes())
with zipfile.ZipFile(old) as z:payload={n:z.read(n) for n in z.namelist()}
before=dict(payload);page='docs/zh-cn/labs/glm130b-gradient-shrink.md';payload[page]=(R/page).read_bytes();changes=[]
for name,data in list(payload.items()):
    if not name.endswith('.md'):continue
    def change(match):
        link=match[1]
        if link.startswith(('http:','https:','/','#')):return match[0]
        part,sep,anchor=link.partition('#');dest=posixpath.normpath(posixpath.join(posixpath.dirname(name),part))
        if dest in payload:return match[0]
        assert dest+'.md' in payload,(name,link)
        new=part+'.md'+(sep+anchor if sep else '')
        changes.append({'file':name,'before':link,'after':new});return ']('+new+')'
    payload[name]=re.sub(r'\]\(([^)]+)\)',change,data.decode('utf-8')).encode('utf-8')
assert changes
payload['SOURCE-NOTES.md']+='\n本v3继续为伴随课程间省略扩展名的相对链接补.md，使包内链接可直接打开；未改课程讲解或实验结果。v2目标文件已齐，但其中课程间链接仍采用网站路由写法，原包及检查失败记录保留。\n'.encode('utf-8')
payload['START.txt']+='\n当前v3进一步修复伴随课程之间的省略扩展名链接；运行命令、程序和保存结果均不变。\n'.encode('utf-8')
payload['MANIFEST.json']=(json.dumps({'scope':'all members except this manifest','files':[{'path':n,'bytes':len(b),'sha256':sha(b)} for n,b in sorted(payload.items()) if n!='MANIFEST.json']},ensure_ascii=False,indent=2)+'\n').encode('utf-8')
archive=P/'glm130b-gradient-shrink-v3.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for n,b in sorted(payload.items()):
        item=zipfile.ZipInfo(n,(2026,10,21,0,0,0));item.compress_type=zipfile.ZIP_DEFLATED;item.external_attr=0o644<<16;z.writestr(item,b)
with zipfile.ZipFile(archive) as z:
    for n,b in payload.items():assert z.read(n)==b
assert sha(old.read_bytes())==old_sha
(O/'sha256sums-before-v3.txt').write_bytes((P/'SHA256SUMS.txt').read_bytes())
assets=[{'site':'/labs/127-glm130b-gradient-shrink/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in sorted(P.iterdir()) if p.name!='SHA256SUMS.txt']
(P/'SHA256SUMS.txt').write_bytes(''.join(f"{a['sha256']}  {Path(a['site']).name}\n" for a in assets).encode())
p=P/'SHA256SUMS.txt';assets.append({'site':'/labs/127-glm130b-gradient-shrink/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())})
report={'archive':archive.relative_to(R).as_posix(),'members':len(payload),'bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes()),'old_archive_unchanged':old_sha,'changed_members':[n for n in before if before[n]!=payload[n]],'normalized_relative_links':changes}
for name,v in [('downloads-v3.json',assets),('package-v3.json',report)]: (O/name).write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(report))
