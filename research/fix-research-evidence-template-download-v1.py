from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research/research-evidence-formal-v1/download-fix-v1';OUT.mkdir(exist_ok=False)
lab=ROOT/'docs/zh-cn/labs/evidence-reading.md'
manifest=ROOT/'research/research-evidence-formal-v1/downloads.json'
public=ROOT/'docs/public/labs/116-evidence-reading'
for path in [lab,manifest,public/'SHA256SUMS.txt',public/'my-reading-template.md']:
    (OUT/path.name).write_bytes(path.read_bytes())
text=lab.read_bytes().decode('utf-8')
old='[空白记录模板](/labs/116-evidence-reading/my-reading-template.md)'
new='[空白记录模板（文本版）](/labs/116-evidence-reading/my-reading-template.txt)'
assert text.count(old)==1
text=text.replace(old,new)
lab.write_bytes(text.encode('utf-8'))
data=(public/'my-reading-template.md').read_bytes()
assert data==(ROOT/'labs/116-evidence-reading/my-reading-template.md').read_bytes()
with (public/'my-reading-template.txt').open('xb') as f:f.write(data)
(public/'my-reading-template.md').unlink()
assets=json.loads(manifest.read_text(encoding='utf-8'))
item=next(a for a in assets if a['site'].endswith('/my-reading-template.md'))
item['site']=item['site'].replace('/my-reading-template.md','/my-reading-template.txt')
manifest.write_text(json.dumps(assets,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(public/'SHA256SUMS.txt').write_text(''.join(a['sha256']+'  '+a['site'].split('/')[-1]+'\n' for a in assets),encoding='utf-8')
print(json.dumps({'public_text_bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'zip_unchanged':True,'first_build_failure_retained':True}))
