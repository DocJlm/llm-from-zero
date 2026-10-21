"""Restore original LF in existing non-package files; text and rendered behavior stay identical."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[1];O=R/'research/tinystories-formal-v1'
names=['README.md','docs/.vitepress/theme/index.js','docs/zh-cn/models/index.md','docs/zh-cn/papers/index.md','docs/zh-cn/labs/index.md',
       'docs/zh-cn/models/pythia.md','docs/zh-cn/course/17-independent-research/small-language-model-project.md',
       'docs/zh-cn/labs/small-lm-project.md','research/first-edition-remaining-20261021.md']
rows=[]
sha=lambda b:hashlib.sha256(b).hexdigest()
for name in names:
    before=(O/'before'/name).read_bytes();p=R/name;current=p.read_bytes()
    if b'\r\n' not in before and b'\r\n' in current:
        normalized=current.replace(b'\r\n',b'\n')
        assert normalized.decode('utf-8').splitlines()==current.decode('utf-8').splitlines()
        p.write_bytes(normalized)
        rows.append({'path':name,'before_format_sha256':sha(current),'after_format_sha256':sha(normalized),'text_lines_identical':True,'restored_style':'LF'})
(O/'line-ending-preservation.json').write_text(json.dumps({'scope':'existing non-package files only; package member bytes and new page source hashes unchanged','files':rows},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'restored_files':len(rows),'text_changed':False}))
