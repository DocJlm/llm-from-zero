"""Index the exact intended files before private synchronization."""
import hashlib,json,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[1];out=R/'research/tinystories-formal-index-v1.json';assert not out.exists()
allowed={
 'HANDOFF.md','README.md','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/index.js',
 'docs/.vitepress/theme/components/TinyStoriesLab.vue','docs/.vitepress/theme/data/tinystories-facts.json','docs/.vitepress/theme/utils/tinystories-math.mjs',
 'docs/zh-cn/course/17-independent-research/small-language-model-project.md','docs/zh-cn/labs/index.md','docs/zh-cn/labs/small-lm-project.md',
 'docs/zh-cn/models/index.md','docs/zh-cn/models/pythia.md','docs/zh-cn/papers/index.md',
 'docs/zh-cn/models/tinystories.md','docs/zh-cn/papers/tinystories.md','docs/zh-cn/labs/tinystories-audit.md',
 'labs/125-tinystories-audit/README.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
 'research/check-tinystories-formal-v1.mjs','research/check-tinystories-package-v2.py','research/finalize-tinystories-formal-v1.py',
 'research/package-tinystories-v1.py','research/package-tinystories-v2.py','research/prepare-tinystories-formal-v1.py',
 'research/preserve-tinystories-line-endings-v1.py','research/index-tinystories-formal-v1.py','research/reading/tinystories-formal-v1.md',
 'research/tinystories-formal-acceptance-v1.json','tests/tinystories-math.test.mjs'}
prefixes=('docs/public/labs/125-tinystories-audit/','output/playwright/tinystories-formal/','research/tinystories-formal-v1/')
files=[]
for entry in subprocess.check_output(['git','status','--porcelain=v1','-z','-uall'],cwd=R).split(b'\0'):
    if not entry:continue
    state=entry[:2].decode();name=entry[3:].decode('utf-8')
    assert state in [' M','??'],(state,name)
    assert name in allowed or name.startswith(prefixes),name
    data=(R/name).read_bytes()
    files.append({'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'git_blob_sha1':hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()})
report={'parent_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),
 'scope':'all intended modified/new files except this index; screenshots include one preserved rejected transition frame; upstream snapshots excluded',
 'files':files,'indexed_files':len(files),'bytes':sum(f['bytes'] for f in files)}
out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='files'}))
