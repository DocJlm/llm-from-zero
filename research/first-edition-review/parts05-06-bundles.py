"""Build reader ZIPs with the folder layout used by the two course parts."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LABS = {
    'text-language': ['20-text-tokenization','21-language-objectives','23-language-generation'],
    'transformer-basics': ['25-attention','27-multihead-position','28-transformer-block'],
}
START = {
    'text-language': """第五编实验
在包含 labs 文件夹的目录打开终端。先观察 Lab20 的两条合并，再运行 Lab21 的嵌入、损失与一次参数更新。Lab23 使用另一套七词符编号来演示抽样与计分。
Lab20 和 Lab23 只用 Python 标准库。Lab21 使用第四编的 Python 3.12、PyTorch 2.8.0 CPU 和 NumPy 2.5.3 环境。
python -X utf8 labs/20-text-tokenization/text_tokenization.py
python -X utf8 labs/21-language-objectives/language_objectives.py --output labs/runs/language-objectives-first
python -X utf8 labs/21-language-objectives/verify_step.py labs/runs/language-objectives-first/report.json
python -X utf8 labs/20-text-tokenization/roundtrip.py --case control
python -X utf8 labs/21-language-objectives/shifted_blocks.py --keep-tail --lookback 2
python -X utf8 labs/23-language-generation/language_generation.py --out labs/runs/generation-first
Lab21 和 Lab23 写入新目录。重复运行时换一个新目录名，复算命令中的路径也要跟着改。每个实验目录的 README.md 有输入、输出、重跑和检查方法。保留整个 labs 文件夹，Lab21 需要 Lab20 的代码。
""",
    'transformer-basics': """第六编实验
在包含 labs 文件夹的目录打开终端。Lab25 用三个输入向量检查因果注意力，Lab27 计算多头投影与位置变化。两者均只用 Python 标准库。Lab28 使用第四编的 Python 3.12 和 PyTorch 2.8.0 CPU 环境。
python -X utf8 labs/25-attention/attention.py --out labs/runs/attention-first
python -X utf8 labs/27-multihead-position/multihead_position.py --out labs/runs/positions-first
python -X utf8 labs/28-transformer-block/decoder.py --out labs/runs/decoder-first
每个实验目录内都有 check_examples.py 和 README.md。运行产生的 report.json 放在你指定的输出目录；validation/default 中是作者留存的参考输出。
""",
}


def build(name, labs, destination=None):
    canonical = ROOT/'docs/public/labs'/name/(name+'.zip')
    if destination is None:
        destination = canonical
    destination.parent.mkdir(parents=True,exist_ok=True)
    files = {'START.txt':START[name].encode()}
    for notice in ['LICENSE.md','THIRD_PARTY_NOTICES.md']:
        files[notice] = (ROOT/notice).read_bytes()
    for lab in labs:
        folder = ROOT/'labs'/lab
        sources = [p for p in folder.iterdir() if p.is_file() and p.suffix in {'.json','.md','.py','.txt'}]
        if lab == '20-text-tokenization':
            # These two files have a separate distribution with the Meta implementation probe.
            sources = [p for p in sources if p.name not in {'token_fields.py', 'llama-samples.json'}]
        reference = folder/'validation/default/report.json'
        if reference.is_file():
            sources.append(reference)
        for path in sources:
            files[path.relative_to(ROOT).as_posix()] = path.read_bytes()
    with ZipFile(destination,'w',compression=ZIP_DEFLATED) as bundle:
        for filename, data in sorted(files.items()):
            entry = ZipInfo(f'{name}/{filename}',(2026,11,15,0,0,0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            bundle.writestr(entry,data,compress_type=ZIP_DEFLATED)
    with ZipFile(destination) as bundle:
        assert bundle.testzip() is None
        assert {item.partition('/')[2]:bundle.read(item) for item in bundle.namelist()} == files
    return dict(path=canonical.relative_to(ROOT).as_posix(),bytes=destination.stat().st_size,
                sha256=sha256(destination.read_bytes()).hexdigest(),
                members={key:sha256(value).hexdigest() for key,value in sorted(files.items())})


if __name__ == '__main__':
    result = [build(name,labs) for name,labs in LABS.items()]
    (HERE/'parts05-06-bundles.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print([(r['bytes'],len(r['members'])) for r in result])
