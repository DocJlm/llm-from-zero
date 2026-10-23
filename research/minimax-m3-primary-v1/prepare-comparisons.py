from pathlib import Path
import difflib,json,re
from PIL import Image

R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m3-primary-v1'
base=(C/'m3/hf/README.md').read_text(encoding='utf8').splitlines(True)
for name,src in [('github','m3/github/README.md'),('mxfp8','m3-mxfp8/hf/README.md')]:
    out=''.join(difflib.unified_diff(base,(C/src).read_text(encoding='utf8').splitlines(True),fromfile='M3 BF16 README',tofile=src))
    (C/f'{name}-readme.diff').write_text(out,encoding='utf8');print(out)
# Preserve all prose/code, replace the repeated HTML comparison table only.
p=C/'m31/hf/README_zh.md';s=p.read_text(encoding='utf8')
s=re.sub(r'<table\b.*?</table>','[同一模型对照HTML表：另见英文完整表及m31-readme-table.json，中文表单元格未独立通读]',s,flags=re.S)
(C/'m31/readme-zh-prose.md').write_text(s,encoding='utf8')
rows=[]
for name,src in [('m3-hf','m3/hf/figures/benchmark.jpeg'),('m3-release','m3/release-image-08.jpg'),('m31-release','m31/release-image-01.webp')]:
    with Image.open(C/src) as im:
        for i,y in enumerate(range(0,im.height,1100)):
            box=(0,max(0,y-50),im.width,min(im.height,y+1150))
            p=C/'media-crops'/f'{name}-{i+1}.png';p.parent.mkdir(exist_ok=True)
            im.crop(box).save(p)
            rows.append({'source':src,'box':box,'path':p.relative_to(R).as_posix(),'state':'prepared_not_viewed'})
(D/'media-crops.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
print(json.dumps(rows))
