"""Build the two reader labs, preserving the source files and their frozen data."""
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import posixpath
from urllib.parse import unquote, urlsplit
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from markdown_it import MarkdownIt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = "vision-language"
ZIP = ROOT/"docs/public/labs"/NAME/(NAME+".zip")
START = """第十六编 · 视觉连接器与图片分辨率

解压后在含 labs 与 research 的目录打开终端，建议使用 Python 3.13。先安装基础实验所需软件包：
python -m pip install -r labs/101-image-resolution/requirements.txt
python -B -X utf8 labs/100-visual-language-connectors/run.py --output results/my-connectors
python -B -X utf8 labs/101-image-resolution/run.py --suite geometry --output results/my-geometry
python -B -X utf8 labs/101-image-resolution/check_document_mapping.py --output results/my-document
python -B -X utf8 research/first-edition-review/part16-budget-previews.py
python -B -X utf8 research/first-edition-review/part16-budget-score.py --partial
python -B -X utf8 research/first-edition-review/part16-projector-check.py

前三个实验的输出须使用新目录。后三条使用包内数据，可以重建 15 张预览、复核 48 份输入和已有回答、用采样向量核对连接器的输出范数与双图顺序。planned 是计划数，eos 和 length 是两种已观测的终止数。每个 Lab 的 results 保存预定条件、已运行的基线和逐项结果。文档框坐标来自原创标注。

完整处理器路线另需 CPU 版 torch==2.9.1、torchvision==0.24.1、transformers==4.57.3、tokenizers==0.22.1、jinja2==3.1.6。使用与自己系统匹配的 PyTorch 安装包。以下命令按固定清单下载模型配置或上游代码并核 SHA-256，去掉 --fetch 可单独验证。
python research/first-edition-review/part16-connector-assets.py qwen-input --fetch
python research/first-edition-review/part16-connector-assets.py internvl-geometry --fetch
python research/first-edition-review/part16-connector-assets.py llava-input --fetch
python -B -X utf8 labs/101-image-resolution/run.py --verify-upstream --output results/my-verified
python -B -X utf8 labs/100-visual-language-connectors/prepare_real_inputs.py --model-dir .references/part16-connectors/llava --output labs/100-visual-language-connectors/results/my-inputs

如需重新执行预训练组件，llava-projector --fetch 额外下载约 4.99 GB 的一个分片；qwen-generate --fetch 额外下载约 4.42 GB 的两个分片。下载后可断网，分别运行：
python -B -X utf8 research/first-edition-review/part16-llava-projector.py --weights .references/part16-connectors/llava --out my-llava
python -B -X utf8 research/first-edition-review/part16-qwen-budget-run.py --weights .references/multimodal-resolution/qwen2-vl-code-v1/model --prompts labs/101-image-resolution/results/model-inputs-v1 --out my-qwen
python -B -X utf8 research/first-edition-review/part16-budget-score.py --records my-qwen --write

先试一道题时，在生成命令末尾加 --id T01 --budget 50176，给输出选择一个新目录；相应评分命令加 --partial。正式三档比较需跑全 48 份，避免只选读对的回答。

research/first-edition-review/part16-connector-record/qwen/plan.json 给出 48 份输入哈希和生成配置。有原始输出的条件另存为“题号-预算.json”，其中可查生成 token 和终止原因。两组固定权重另取。两份 REAL_MODEL_PROTOCOL.md 还提供训练与多卡扩展设计。
"""


def files():
    # The Markdown paths inside historical input-copy directories use the same
    # relative tree as their frozen originals. Map their references under that tree.
    table = {}
    documents = []
    parser = MarkdownIt("commonmark")
    def include(path, key=None):
        key = key or path.relative_to(ROOT).as_posix()
        if key not in table:
            table[key] = path
            if path.suffix.lower() == ".md" or path.name.lower() in {"license","copying","license.txt"}:
                documents.append(key)
    for i in (100,101):
        lab = next((ROOT/"labs").glob(f"{i}-*"))
        for p in lab.rglob("*"):
            if p.is_file() and "__pycache__" not in p.parts:
                rel = p.relative_to(lab).parts
                if rel[0] != "results" or rel[1].endswith("-v1"):
                    include(p)
        for r in json.loads((lab/"input-freeze.json").read_bytes())["files"]:
            include(ROOT/r["path"])
    for p in [ROOT/"LICENSE.md", ROOT/"THIRD_PARTY_NOTICES.md",
              ROOT/"research/manifests/multimodal-resolution-internvl15-code-v1.json",
              ROOT/"research/manifests/multimodal-resolution-qwen2-vl-code-v1.json"]:
        include(p)
    for name in ["part16-llava-projector.py","part16-qwen-budget-run.py","part16-connector-assets.py",
                 "part16-budget-score.py","part16-budget-previews.py","part16-projector-check.py"]:
        include(HERE/name)
    for folder in [HERE/"part16-connector-record", ROOT/"docs/public/labs/vision-budget-previews"]:
        for p in folder.rglob("*"):
            if p.is_file():
                include(p)
    while documents:
        key = documents.pop()
        for block in parser.parse(table[key].read_text("utf8")):
            for t in block.children or []:
                if t.type not in ("link_open","image"):
                    continue
                u = urlsplit(t.attrGet("href" if t.type == "link_open" else "src"))
                if not u.path or u.scheme or u.netloc or u.path.startswith("/"):
                    continue
                rel = posixpath.normpath(posixpath.join(posixpath.dirname(key),unquote(u.path)))
                if rel in table:
                    continue
                real = ROOT/rel.split("/input-copy/")[-1]
                if not real.resolve().is_relative_to(ROOT) or any(s.startswith(".") for s in PurePosixPath(rel).parts):
                    raise ValueError(rel)
                if not real.is_file():
                    raise FileNotFoundError((key,rel))
                include(real,rel)
    return {k:p.read_bytes() for k,p in table.items()}


def main():
    members = files()
    members["START.txt"] = START.encode()
    ZIP.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(ZIP,"w") as z:
        for name, data in sorted(members.items()):
            info=ZipInfo(NAME+"/"+name,(2026,11,15,0,0,0))
            info.create_system=3
            info.external_attr=0o100644 << 16
            z.writestr(info,data,compress_type=ZIP_DEFLATED)
    with ZipFile(ZIP) as z:
        assert z.testzip() is None and len(z.namelist()) == len(members)
        for name,data in members.items():
            assert z.read(NAME+"/"+name) == data
    report=dict(archive=ZIP.relative_to(ROOT).as_posix(),bytes=ZIP.stat().st_size,
                sha256=sha256(ZIP.read_bytes()).hexdigest(),
                members={k:sha256(v).hexdigest() for k,v in sorted(members.items())})
    (HERE/"part16-connector-bundle.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
    print(len(members),report["bytes"],report["sha256"])


if __name__=="__main__":
    main()
