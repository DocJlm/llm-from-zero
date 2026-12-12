"""Package the five fourth-part labs and verify members against their project sources."""
import argparse
from hashlib import sha256
from io import BytesIO
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from part17_reader_zip import ROOT, digest

NAMES = {
    "12-torch-basics": ["torch_basics.py"],
    "13-modules-and-training": ["modules_training.py"],
    "15-batches-loss-optimization": ["batches_loss_optimization.py"],
    "16-validation-checkpoints": ["validation_checkpoints.py","padding_check.py"],
    "17-training-diagnostics": ["training_diagnostics.py","precision_bill.py","precision_bill.md","norm_groups.py",
                                "train_topics.py","evaluate_topics.py","check_selection.py","topic_project.py","topic-project.md",
                                "topic-validation.json","topic-test.json"],
}
ZIP = ROOT / "docs/public/labs/neural-networks/neural-networks-v1.zip"
START = """# 第四编的五个 CPU 实验

解压后打开本目录，可见 labs、LICENSE.md 与 THIRD_PARTY_NOTICES.md。先按第 402 节准备 Python 3.12 和本编 CPU 环境。各实验的 requirements.txt、源码、说明和检查均已附上；Python 与依赖需另行安装。读者可在同一个环境内运行五个实验。

| 课文 | 从哪里开始 |
| --- | --- |
| 401–403 张量与梯度 | [Lab12](labs/12-torch-basics/README.md) |
| 404–406 网络和训练步 | [Lab13](labs/13-modules-and-training/README.md) |
| 407–409 批次与优化器 | [Lab15](labs/15-batches-loss-optimization/README.md) |
| 410–411 验证与恢复 | [Lab16](labs/16-validation-checkpoints/README.md) |
| 412–413 排错和设备 | [Lab17](labs/17-training-diagnostics/README.md) |

要做结业项目，进入 labs/17-training-diagnostics，跟着[训练与独立评测](labs/17-training-diagnostics/topic-project.md)依次运行训练、恢复、权重复核和评测命令。Lab16 另有 [同一段输入换一位同伴](labs/16-validation-checkpoints/README.md#two-frames) 的补齐实验。在同一目录运行 python precision_bill.py 与 python precision_bill.py --bf16，对比 59 个参数的分类器；python norm_groups.py 会输出调换同批请求后的两组数值。先查看脚本旁边的说明与数据，再打开自己生成的运行目录。
"""
NOTICE = """# 来源与修改

五个实验与请求样例为《零基础入门大模型》原创教学材料，适用随附的 LICENSE.md。Lab17 沿用本书 Lab09 的划分与特征。各 README 保留相应 PyTorch 文档来源，包内从 Lab12、13 返回网站课文的链接改为站点地址。包内未附 PyTorch、NumPy 或第三方模型。依赖的许可和版本以各自发行包为准。[PyTorch 2.8](https://docs.pytorch.org/docs/2.8/) · [NumPy](https://numpy.org/)
"""


def members():
    files = {"README.md":START.encode(),"LICENSE.md":(ROOT/"LICENSE.md").read_bytes(),
             "THIRD_PARTY_NOTICES.md":NOTICE.encode()}
    for lab, extra in NAMES.items():
        for name in ["README.md","requirements.txt","check_examples.py",*extra]:
            member = f"labs/{lab}/{name}"
            raw = (ROOT/member).read_bytes()
            if name == "README.md" and lab.startswith(("12-", "13-")):
                raw, n = re.subn(rb"\]\(\.\./\.\./docs/(zh-cn/[^)]+)\.md\)",
                                 rb"](https://docjlm.github.io/llm-from-zero/\1)",raw)
                assert n == 3
            files[member] = raw
    return files


def pack(build):
    files = members()
    buffer = BytesIO()
    with ZipFile(buffer,"w") as z:
        for name, raw in sorted(files.items()):
            member = ZipInfo(name, (2026,1,1,0,0,0))
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            z.writestr(member, raw, compress_type=ZIP_DEFLATED, compresslevel=9)
    archive = buffer.getvalue()
    sums = (sha256(archive).hexdigest()+"  "+ZIP.name+"\n").encode()
    if build:
        ZIP.parent.mkdir(exist_ok=True,parents=True)
        ZIP.write_bytes(archive)
        ZIP.with_name("SHA256SUMS.txt").write_bytes(sums)
    assert ZIP.read_bytes()==archive and ZIP.with_name("SHA256SUMS.txt").read_bytes()==sums
    with ZipFile(ZIP) as z:
        assert z.testzip() is None and z.namelist()==sorted(files)
        assert all(z.read(name)==raw for name,raw in files.items())
    return files


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--build",action="store_true")
    files=pack(parser.parse_args().build)
    print(len(files),ZIP.stat().st_size,digest(ZIP))
