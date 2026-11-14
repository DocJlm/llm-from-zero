"""Build the reader archive for the two multimodal instruction and evaluation chapters."""
import hashlib
import json
from pathlib import Path
from urllib.parse import unquote,urlsplit
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from markdown_it import MarkdownIt

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NAME="instruction-evidence"
ZIP=ROOT/"docs/public/labs"/NAME/(NAME+".zip")
START="""第十六编 · 从图文监督到证据评分

解压后在含 labs 和 research 的目录运行。基础路线建议 Python 3.13、Pillow 12.3.0：
python -m pip install Pillow==12.3.0
python -X utf8 -B labs/102-multimodal-instruction/run.py --out results/my-audit --cases all
python -X utf8 -B labs/103-visual-evidence/verify_evaluation.py --output labs/103-visual-evidence/results/my-checks
python -X utf8 -B research/first-edition-review/part16-instruction-check.py

第三条用保留的逐项记录复算两种监督、20 个窗口、两个生成上限和同一套评分。输出目录均须使用新名字。两份 EVALUATION.md 解释分母和原始返回，REAL_MODEL_PROTOCOL.md 给出 CPU、单卡和多卡方案。早期失败轮次在项目仓库的历史目录中，本包提供可运行的当前基线。

真实 Qwen 编码与随机小模型路线使用 CPU 版 torch 2.9.1、torchvision 0.24.1、transformers 4.57.3、tokenizers 0.22.1、numpy 2.3.5、pillow 12.3.0 与 jinja2 3.1.6。在与系统相容的 Python 环境中安装对应版本。小文件下载命令按固定版本及哈希核对；去掉 --fetch 可以只验证已有文件。
python research/first-edition-review/part16-connector-assets.py qwen-input --fetch
python -X utf8 -B labs/102-multimodal-instruction/audit_model_inputs.py --out results/my-encoding
python -X utf8 -B labs/102-multimodal-instruction/check_tiny_model.py --out results/my-tiny
python -X utf8 -B research/first-edition-review/part16-instruction-windows.py --out my-windows
python -X utf8 -B labs/103-visual-evidence/verify_processor.py --output labs/103-visual-evidence/results/my-processor

如需重新生成 SmolVLM 回答，可用 huggingface_hub 下载固定仓库的根目录模型和处理器文件，约 513 MB 权重另计小文件。以下命令从包的根目录运行：
python -c "import json; from huggingface_hub import snapshot_download; s=json.load(open('research/manifests/part16-smolvlm-256m-instruct.json')); snapshot_download(s['model'],revision=s['revision'],allow_patterns=[f['name'] for f in s['files']],local_dir='my-smolvlm')"
python -X utf8 -B research/first-edition-review/part16-evidence-generate.py --weights my-smolvlm --out my-smol16 --max-new-tokens 16
python -X utf8 -B research/first-edition-review/part16-evidence-generate.py --weights my-smolvlm --out my-smol64 --max-new-tokens 64
python -X utf8 -B research/first-edition-review/part16-evidence-choices.py --weights my-smolvlm --out my-choices

生成器会在推理前核验每个文件。两次均使用冻结的中文问题与原顺序图像；英文模型、单幅全局缩放、CPU FP32 和贪心生成属于这次特定设置。两份模型预测和两套恢复检查均保存在 research/first-edition-review/part16-instruction-record。
"""


def collect():
    files={}
    pending=[]
    parser=MarkdownIt("commonmark")
    def include(path):
        path=path.resolve()
        key=path.relative_to(ROOT).as_posix()
        if any(part.startswith(".") for part in Path(key).parts):
            raise ValueError(key)
        if key in files:
            return
        files[key]=path.read_bytes()
        if path.suffix.lower()==".md" or path.name.lower() in {"license","copying","license.txt"}:
            pending.append(path)
    for num,baselines in [(102,{"audit-v2","authored-scores-v1","evaluation-v1","model-inputs-v3","tiny-model-v1"}),(103,None)]:
        lab=next((ROOT/"labs").glob(f"{num}-*"))
        for f in lab.rglob("*"):
            if not f.is_file() or "__pycache__" in f.parts:continue
            rel=f.relative_to(lab).parts
            if rel[0]=="results" and (rel[1] not in baselines if baselines is not None else not rel[1].endswith("-v1")):continue
            include(f)
        freeze=json.loads((lab/"inputs-v1/freeze.json").read_bytes())
        for r in freeze["files"]+freeze.get("authoring_files",[])+freeze.get("bindings",[]):
            include(ROOT/r["path"])
        if "author_review" in freeze:include(ROOT/freeze["author_review"]["path"])
    for path in ["LICENSE.md","THIRD_PARTY_NOTICES.md","labs/101-image-resolution/upstream.py",
                 "labs/100-visual-language-connectors/real-model-spec.json",
                 "research/manifests/part16-smolvlm-256m-instruct.json","research/manifests/multimodal-resolution-qwen2-vl-code-v1.json",
                 "research/reading/multimodal-instruction-preference-candidates-v1.json"]:
        include(ROOT/path)
    for name in ["part16-connector-assets.py","part16-instruction-windows.py","part16-evidence-generate.py",
                 "part16-evidence-choices.py","part16-instruction-check.py"]:
        include(HERE/name)
    for f in (HERE/"part16-instruction-record").rglob("*"):
        if f.is_file():include(f)
    while pending:
        doc=pending.pop()
        for block in parser.parse(doc.read_text("utf8")):
            for t in block.children or []:
                if t.type not in ("link_open","image"):continue
                u=urlsplit(t.attrGet("href" if t.type=="link_open" else "src"))
                if u.scheme or u.netloc or not u.path or u.path.startswith("/"):continue
                include(doc.parent/unquote(u.path))
    return files


def main():
    files=collect()
    files["START.txt"]=START.encode()
    ZIP.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(ZIP,"w") as z:
        for name,raw in sorted(files.items()):
            info=ZipInfo(NAME+"/"+name,(2026,11,15,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,raw,compress_type=ZIP_DEFLATED)
    with ZipFile(ZIP) as z:
        assert z.testzip() is None and len(z.namelist())==len(files)
        for name,raw in files.items():assert z.read(NAME+"/"+name)==raw
    report=dict(archive=ZIP.relative_to(ROOT).as_posix(),bytes=ZIP.stat().st_size,sha256=hashlib.sha256(ZIP.read_bytes()).hexdigest(),
                members={k:hashlib.sha256(v).hexdigest() for k,v in sorted(files.items())})
    (HERE/"part16-instruction-bundle.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
    print(len(files),report["bytes"],report["sha256"])


if __name__=="__main__":
    main()
