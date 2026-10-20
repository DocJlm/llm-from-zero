"""Preserve the first archive, then include the two documents linked by its README."""
from pathlib import Path
import json,sys,zipfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'labs/123-assistant-research'))
from common_v1 import read,require,sha,write
OUT=ROOT/'research/assistant-research-formal-v1';PUBLIC=ROOT/'docs/public/labs/123-assistant-research'
archive=PUBLIC/'assistant-research-v1.zip';old=OUT/'reader-package-before-docs.zip'
require(not old.exists() and archive.is_file(),'archive versions')
before=archive.read_bytes();old.write_bytes(before)
with zipfile.ZipFile(old) as z:payload={name:z.read(name) for name in z.namelist()}
manifest=json.loads(payload.pop('MANIFEST.json'))
added=['docs/zh-cn/course/17-independent-research/assistant-research-project.md','docs/zh-cn/labs/assistant-research.md']
for path in added:
    body=(ROOT/path).read_bytes();require(path not in payload,'duplicate new document');payload[path]=body
    manifest['files'].append(dict(path=path,bytes=len(body),sha256=sha(body),source=path))
manifest['files'].sort(key=lambda e:e['path'])
manifest['scope']+='; includes course/lab Markdown linked by README, interactive website remains separate'
payload['MANIFEST.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
replacement=PUBLIC/'assistant-research-documents.tmp'
with zipfile.ZipFile(replacement,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for path,body in sorted(payload.items()):z.writestr(path,body)
require(sha(old.read_bytes())==sha(before),'first archive changed')
replacement.replace(archive)
assets=read(OUT/'downloads.json')
assets[0].update(bytes=archive.stat().st_size,sha256=sha(archive.read_bytes()))
checksum=''.join(a['sha256']+'  '+a['site'].split('/')[-1]+'\n' for a in assets[:-1])
(PUBLIC/'SHA256SUMS.txt').write_bytes(checksum.encode())
assets[-1].update(bytes=len(checksum.encode()),sha256=sha(checksum.encode()))
write(OUT/'downloads-v2.json',assets);write(OUT/'package-manifest-v2.json',manifest)
write(OUT/'package-document-fix.json',dict(first_archive_sha256=sha(before),first_archive=str(old.relative_to(ROOT)),
      final_archive_sha256=sha(archive.read_bytes()),added_documents=added,old_payload_bytes_unchanged=True,
      final_members=len(payload),website_source_changed=False,reason='README relative document links must resolve outside repository'))
print(json.dumps(dict(members=len(payload),bytes=archive.stat().st_size,added=added)))
