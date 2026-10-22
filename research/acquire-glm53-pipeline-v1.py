"""Acquire a fixed Transformers source archive for an isolated CPU pipeline check."""
from pathlib import Path,PurePosixPath
import hashlib,json,subprocess,urllib.request,zipfile
R=Path(__file__).resolve().parents[1];C=R/'.references/glm53-pipeline-v1';D=R/'research/glm53-pipeline-v1'
C.mkdir(exist_ok=False);D.mkdir(exist_ok=False)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/glm53-primary-v1/model-candidate.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
rev='360d22e2d1183af882ad437bfc74ce3337065f5d'
url=f'https://codeload.github.com/huggingface/transformers/zip/{rev}'
archive=C/'transformers.zip';size=0
with urllib.request.urlopen(url,timeout=60) as resp,archive.open('xb') as out:
 status=resp.status;final=resp.url
 while chunk:=resp.read(1024*1024):
  size+=len(chunk)
  if size>350_000_000:raise ValueError('source archive unexpectedly large')
  out.write(chunk)
rows=[]
with zipfile.ZipFile(archive) as z:
 for item in z.infolist():
  parts=PurePosixPath(item.filename).parts
  if item.is_dir() or len(parts)<2:continue
  rel=PurePosixPath(*parts[1:])
  if '..' in rel.parts or rel.is_absolute():raise ValueError('unsafe path')
  if not (str(rel).startswith('src/transformers/') or str(rel) in ['LICENSE','setup.py','pyproject.toml']):continue
  if item.file_size>20_000_000:raise ValueError('unexpectedly large member')
  p=C/'source'/Path(*rel.parts);p.parent.mkdir(parents=True,exist_ok=True);b=z.read(item);p.write_bytes(b)
  rows.append({'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'read_state':'not_read'})
fixed=C/'source/src/transformers/models/glm5_next/modeling_glm5_next.py'
assert fixed.read_bytes()==(R/'.references/glm53-primary-v1/transformers/modeling_glm5_next.py').read_bytes()
manifest={'parent_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),
 'source_commit':rev,'url':url,'final_url':final,'status':status,'archive_bytes':size,
 'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'selected_extracted_files':len(rows),
 'model_source_identical_to_previous_snapshot':True,'read_status':'not_read','weights_downloaded':False}
(R/'research/manifests/glm53-pipeline-v1.json').write_bytes((json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode())
(D/'source-inventory.json').write_bytes((json.dumps(rows,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(manifest))
