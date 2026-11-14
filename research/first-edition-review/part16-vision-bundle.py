"""Create the reader archive for the image, visual sequence and alignment chapters."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NAME='vision-alignment'
ZIP=ROOT/'docs/public/labs'/NAME/(NAME+'.zip')
START="""第十六编 · 图像输入、视觉序列和图文对齐
在解压后能看到 labs 和 research 的目录打开终端。建议新建 Python 3.13 环境并激活。
python -m pip install -r labs/97-image-inputs/requirements.txt

1601 图像预处理：python -X utf8 -B labs/97-image-inputs/run.py --output labs/97-image-inputs/results/my-run --expectation-revision v2
1602 数值块与视觉编码器：python -X utf8 -B labs/98-visual-sequence/run.py --output labs/98-visual-sequence/results/my-run
1603 图文损失与分块参考：python -X utf8 -B labs/99-image-text-alignment/run.py --output results/my-run
1603 复算真实模型的两向检索：python -X utf8 -B research/first-edition-review/part16-score-check.py

最后一条只使用 NumPy 和保存的向量，能从原图向量和句子向量重新算出分数、检索命中与正对覆盖。三组基础实验使用原创材料及预定输入，运行目录须是新目录。
预训练模型记录位于 research/first-edition-review/part16-vision-record。vit 子目录保存各条件的观察、两份首头矩阵；clip/siglip 各有完整像素与两塔向量、72 个原始分数、分词结果、18 句模板及汇总出口诊断。docs/public/labs/vision-input-previews 保存原图与按模型反归一化的像素预览。
独立生成这些模型结果需要另外取得权重。Lab98 与 Lab99 的 REAL_MODEL_PROTOCOL.md 给出固定模型版本、环境和基线代码。对照脚本 part16-vit-probe.py 与 part16-alignment-controls.py 使用 --help 查看参数。权重不在包内。所有图片均为本书原创，没有为 ViT 的合成输入指定物体类别。
"""


def collect():
    paths=[ROOT/'LICENSE.md',ROOT/'THIRD_PARTY_NOTICES.md',ROOT/'research/image-input-boundary-v1/arithmetic-probe.json']
    for i,baseline in [(97,'reference-v1'),(98,'reference-v1'),(99,'development-v1')]:
        lab=next((ROOT/'labs').glob(f'{i}-*'))
        paths.extend(p for p in lab.rglob('*') if p.is_file() and '__pycache__' not in p.parts
                     and ('results' not in p.parts or baseline in p.relative_to(lab).parts))
        if i==99:
            paths.extend(ROOT/r['path'] for r in json.loads((lab/'input-freeze.json').read_bytes())['files'])
    paths.extend(HERE/n for n in ['part16-score-check.py','part16-vit-probe.py','part16-alignment-controls.py'])
    paths.extend(p for p in (HERE/'part16-vision-record').rglob('*') if p.is_file())
    paths.extend((ROOT/'docs/public/labs/vision-input-previews').rglob('*.png'))
    return {p.relative_to(ROOT).as_posix():p.read_bytes() for p in paths}


def build():
    files=collect()
    files['START.txt']=START.encode()
    ZIP.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(ZIP,'w') as z:
        for name,raw in sorted(files.items()):
            item=ZipInfo(NAME+'/'+name,(2026,11,15,0,0,0))
            item.create_system=3
            item.external_attr=0o100644 << 16
            z.writestr(item,raw,compress_type=ZIP_DEFLATED)
    with ZipFile(ZIP) as z:
        assert z.testzip() is None and len(z.namelist())==len(files)
        for name,raw in files.items():
            assert z.read(NAME+'/'+name)==raw
    report=dict(archive=ZIP.relative_to(ROOT).as_posix(),bytes=ZIP.stat().st_size,sha256=sha256(ZIP.read_bytes()).hexdigest(),
                members={k:sha256(v).hexdigest() for k,v in sorted(files.items())})
    (HERE/'part16-vision-bundle.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print(len(files),report['bytes'],report['sha256'])


if __name__=='__main__':
    build()
