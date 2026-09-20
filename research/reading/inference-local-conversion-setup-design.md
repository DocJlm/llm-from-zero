# 1309 转换延伸：原模型取得与独立 Python 环境设计

状态：2026-09-21，给主任务整合进第 8 节的补充设计。只写本文件；以下代码、安装、下载、文件校验、构建和转换均未执行。本批没有取得任何权重或 GGUF，没有新建实验产物，也没有改动主线构建步骤。主线仍是固定官方 Q8_0 文件，下面是读者自行转换的可选延伸。

## 一、先说明要取得什么

这一步要取得的是 **`Qwen/Qwen3-0.6B` 的原始模型目录**，固定提交：

```text
c1899de289a04d12100db370d81485cdf75e47ca
```

它与主线下载的 `Qwen/Qwen3-0.6B-GGUF` 是两个仓库。不要把 Q8_0 GGUF 放进原始模型目录，也不要把本书其他实验里仅有配置的目录当作完整权重。文件入口是[固定原模型文件页](https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca)，身份来自此前已保存的[固定 revision API](https://huggingface.co/api/models/Qwen/Qwen3-0.6B/revision/c1899de289a04d12100db370d81485cdf75e47ca?blobs=true)。

这个提交完整清单只有以下 10 个文件。转换所需的权重、配置、分词材料和来源说明一并保存，避免先删掉“看起来用不到”的文件再排错。

| 文件 | API 内容字节数 | 本例作用 |
|---|---:|---|
| `.gitattributes` | 1,570 | 仓库的 LFS 文件规则；保留来源清单，转换器不靠它实现模型 |
| `LICENSE` | 11,343 | 原模型许可 |
| `README.md` | 13,965 | 原模型说明与来源信息 |
| `config.json` | 726 | 架构、维度、层数、RoPE 等配置 |
| `generation_config.json` | 239 | 原模型公开的生成默认配置；不能自动当作 llama.cpp 的运行参数 |
| `merges.txt` | 1,671,853 | BPE 合并规则材料 |
| `model.safetensors` | 1,503,300,328 | 完整原权重；此提交只有一个权重文件 |
| `tokenizer.json` | 11,422,654 | 分词器结构与词表等材料 |
| `tokenizer_config.json` | 9,732 | 特殊 token 与内嵌聊天模板等配置 |
| `vocab.json` | 2,776,833 | BPE 词表材料 |

合计 1,519,209,243 字节，约 1.52 GB 十进制。这只是上述源文件的下载量，此外还有 Python 环境、下载缓存和将生成的两个 GGUF 文件。此提交没有分片索引，也没有独立的 `chat_template.jinja`；不要为凑目录结构而编造这些文件。模板位于固定 `tokenizer_config.json` 中。

原权重的 API 身份是：

```text
文件：model.safetensors
内容字节数：1503300328
内容 SHA-256：f47f71177f32bcd101b7573ec9171e6a57f4f4d31148d38e382306f42996874b
```

这仍是官方 API 报告的远端身份；本批未对权重本体计算散列。原权重的 Git blob `a0458bbfda764d86cf930900d5f0f933933da9a3` 标识 LFS 指针，不能拿它与权重内容的 SHA-256 比较。

**不要使用 Lab 79 的官方 Q8_0 清单检验这个原权重。** 两者的文件名、字节数和内容 SHA 都不同。下面直接带有这 10 个原模型文件的专用校验值，校验对象没有切换成主线 GGUF。

## 二、在现有练习目录建立专用环境

以下继续在本章已经建立的 `labs/runs/local-deployment` 目录执行。它应已有固定源码子目录 `llama.cpp`，Git 提交为：

```text
b29c606e28a01b1bc8c1351026a0fa6e616bf6c4
```

先确认当前终端所在位置，运行 `git -C llama.cpp rev-parse HEAD` 核对这串提交。下面建议用 **Python 3.12**。没有安装时先按本书 Python 安装章节完成安装；不要把创建虚拟环境的命令误认为安装 Python 本身。

Windows PowerShell：

```powershell
py -3.12 --version
py -3.12 -m venv .venv-convert
New-Item -ItemType Directory -Force models, records
.\.venv-convert\Scripts\python.exe -m pip install -r llama.cpp/requirements/requirements-convert_hf_to_gguf.txt "huggingface-hub==0.36.0"
.\.venv-convert\Scripts\python.exe -m pip check
.\.venv-convert\Scripts\python.exe -m pip freeze | Set-Content -LiteralPath records/convert-pip-freeze.txt -Encoding utf8
.\.venv-convert\Scripts\python.exe --version | Set-Content -LiteralPath records/convert-python-version.txt -Encoding utf8
git -C llama.cpp rev-parse HEAD | Set-Content -LiteralPath records/convert-llama-commit.txt -Encoding utf8
```

Linux 或 macOS：

```bash
python3.12 --version
python3.12 -m venv .venv-convert
mkdir -p models records
./.venv-convert/bin/python -m pip install -r llama.cpp/requirements/requirements-convert_hf_to_gguf.txt "huggingface-hub==0.36.0"
./.venv-convert/bin/python -m pip check
./.venv-convert/bin/python -m pip freeze > records/convert-pip-freeze.txt
./.venv-convert/bin/python --version > records/convert-python-version.txt
git -C llama.cpp rev-parse HEAD > records/convert-llama-commit.txt
```

每行成功后再执行下一行。这里直接指定虚拟环境中的 Python，无须依赖终端是否激活环境。`.venv-convert` 应是这次新建的环境，三份 `records/convert-*` 记录也用于本轮；已有成果要保留时另用新记录名，不覆盖旧记录。

**相对路径的起点不要换。** 上面的 `-r llama.cpp/requirements/requirements-convert_hf_to_gguf.txt` 是相对 `local-deployment`，不是相对源码根目录；requirements 文件内部的 `-r ./requirements-convert_legacy_llama.txt` 由 pip 按该 requirements 文件位置继续寻找。若自行进入 `llama.cpp`，外层路径就要改成 `requirements/requirements-convert_hf_to_gguf.txt`，不能把两种写法混用。

固定转换 requirements 要求 `torch==2.11.0`、`transformers==4.57.6`，并对 NumPy、SentencePiece、protobuf、gguf 等设置约束。Transformers 4.57.6 的 Hub 要求是 `huggingface-hub>=0.34.0,<1.0`，所以本设计选择的 **0.36.0 在这个范围内**。把它与 requirements 放在同一次 pip 安装命令中，由依赖解析器共同处理；`pip check` 若失败，先处理环境，不能继续把后续报错归因于权重。[转换 requirements](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/requirements/requirements-convert_hf_to_gguf.txt)、[其包含的 requirements](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/requirements/requirements-convert_legacy_llama.txt)、[Transformers 的固定 Hub 约束](https://github.com/huggingface/transformers/blob/v4.57.6/src/transformers/dependency_versions_table.py#L27)

这里核的是声明约束，不是已经完成全平台安装。传递依赖没有全部锁定，`pip freeze` 保存的是读者实际安装后的版本清单；它不能替代 Python/操作系统信息，也不保证跨平台逐字节重建。本次未做平台 wheel 矩阵检查。

## 三、取得固定原模型，然后核对实际文件

在 `local-deployment` 新建一个 UTF-8 文本文件，名为 `download_qwen3_hf.py`，把下面完整代码保存进去。它将下载约 1.52 GB 的原模型文件；想只完成主线预制模型练习的读者，可以跳过整个转换延伸。

代码中每条记录依次是文件名、字节数、身份类型、身份值。`sha256` 用于 LFS 内容；`git-blob-sha1` 用于普通 Git 文本文件，计算时包含 Git 的 `blob <长度>\0` 头。这两种值没有混着比较。每个文件还会另存实际内容 SHA-256，便于后续追溯。

```python
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
import hashlib
import json

from huggingface_hub import snapshot_download

REPO = "Qwen/Qwen3-0.6B"
REVISION = "c1899de289a04d12100db370d81485cdf75e47ca"
TARGET = Path("models/qwen3-hf")
REPORT = Path("records/qwen3-hf-files.json")
FILES = [
    (".gitattributes", 1570, "git-blob-sha1", "52373fe24473b1aa44333d318f578ae6bf04b49b"),
    ("LICENSE", 11343, "git-blob-sha1", "6634c8cc3133b3848ec74b9f275acaaa1ea618ab"),
    ("README.md", 13965, "git-blob-sha1", "a50b19e76f5274f9ec99f5a5d99873dca5bff25e"),
    ("config.json", 726, "git-blob-sha1", "f5c3703b78ae2a478ae15b247e9f855e0ce2107b"),
    ("generation_config.json", 239, "git-blob-sha1", "20a8a9156fc8c3f25295ca067f61fdf120d517c5"),
    ("merges.txt", 1671853, "git-blob-sha1", "31349551d90c7606f325fe0f11bbb8bd5fa0d7c7"),
    ("model.safetensors", 1503300328, "sha256", "f47f71177f32bcd101b7573ec9171e6a57f4f4d31148d38e382306f42996874b"),
    ("tokenizer.json", 11422654, "sha256", "aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4"),
    ("tokenizer_config.json", 9732, "git-blob-sha1", "417d038a63fa3de29cfde265caedae14d1a58d92"),
    ("vocab.json", 2776833, "git-blob-sha1", "4783fe10ac3adce15ac8f358ef5462739852c569"),
]

if version("huggingface-hub") != "0.36.0":
    raise RuntimeError("请使用上面创建的转换环境：huggingface-hub 必须为 0.36.0")
if TARGET.exists() or REPORT.exists():
    raise FileExistsError("模型目录或记录已存在；请保留旧目录，为新一轮选择新路径")

TARGET.mkdir(parents=True)
REPORT.parent.mkdir(parents=True, exist_ok=True)
snapshot_download(
    repo_id=REPO,
    repo_type="model",
    revision=REVISION,
    local_dir=TARGET,
    allow_patterns=[item[0] for item in FILES],
    max_workers=2,
    token=False,
)

checked = []
for name, expected_size, identity_kind, expected_identity in FILES:
    path = TARGET / name
    if not path.is_file():
        raise FileNotFoundError(f"缺少文件：{name}")
    actual_size = path.stat().st_size
    if actual_size != expected_size:
        raise ValueError(f"{name} 大小不符：{actual_size}，应为 {expected_size}")
    sha256 = hashlib.sha256()
    git_blob = hashlib.sha1(usedforsecurity=False)
    git_blob.update(f"blob {actual_size}\0".encode("ascii"))
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            sha256.update(chunk)
            git_blob.update(chunk)
    content_sha256 = sha256.hexdigest()
    actual_identity = content_sha256 if identity_kind == "sha256" else git_blob.hexdigest()
    if actual_identity != expected_identity:
        raise ValueError(f"{name} 内容校验失败，不能继续转换")
    checked.append({
        "file": name,
        "bytes": actual_size,
        "sha256": content_sha256,
        "checked_identity_kind": identity_kind,
        "checked_identity": expected_identity,
    })
    print(f"已核对：{name}，{actual_size} 字节")

report = {
    "checked_at_utc": datetime.now(timezone.utc).isoformat(),
    "repo_id": REPO,
    "revision": REVISION,
    "huggingface_hub_version": version("huggingface-hub"),
    "directory": str(TARGET.resolve()),
    "scope": "10 个原模型文件的字节身份；尚未转换、加载或验证模型回答",
    "files": checked,
}
with REPORT.open("x", encoding="utf-8") as stream:
    json.dump(report, stream, ensure_ascii=False, indent=2)
    stream.write("\n")
print(f"10 个文件全部通过，记录已保存到 {REPORT}")
```

保存好后，用同一个专用环境运行：

Windows：

```powershell
.\.venv-convert\Scripts\python.exe download_qwen3_hf.py
```

Linux 或 macOS：

```bash
./.venv-convert/bin/python download_qwen3_hf.py
```

代码按 1 MiB 小块读取文件计算散列，不把 1.5 GB 权重一次读入 Python 内存。成功时应出现 **10 条对应文件的通过提示**，并生成 `records/qwen3-hf-files.json`；本设计没有预填这些输出，只有读者真正运行后才有结果。少文件、大小不同或任一散列不符都应停止，不进入转换。

中断后可能留下不完整目录。此设计故意不自动覆盖已有目录，也不把再次返回同一路径当成完成；保留失败现场，为新的尝试在代码中同时更换 `TARGET` 和 `REPORT`，并在后续转换命令中使用新的模型路径。不要靠删除校验判断来“让它过”。下载器可能创建 `models/qwen3-hf/.cache/huggingface`，那是下载记录，不是第 11 个模型文件。

这 10 项与固定 API 全体 `siblings` 一致。`allow_patterns` 只是限定下载名，不会保证列出的文件一定都存在，也不会替你保证本地内容完整。0.36.0 的函数在某些网络失败情形下会返回已有的非空 `local_dir`，所以必须执行之后的逐文件校验。[固定 snapshot_download 定义与参数](https://github.com/huggingface/huggingface_hub/blob/v0.36.0/src/huggingface_hub/_snapshot_download.py#L28-L135)、[已有目录回退](https://github.com/huggingface/huggingface_hub/blob/v0.36.0/src/huggingface_hub/_snapshot_download.py#L191-L252)、[筛选及把实际提交传给单文件下载](https://github.com/huggingface/huggingface_hub/blob/v0.36.0/src/huggingface_hub/_snapshot_download.py#L254-L343)

## 四、接回候选第 8 节的两步转换

只有文件校验通过后才到这里。`models/qwen3-f16.gguf` 和 `models/qwen3-q4_k_m.gguf` 均使用尚不存在的新文件名，保留原始权重和前一阶段产物。

Windows，继续使用主线配置好的 `build-cpu`：

```powershell
.\.venv-convert\Scripts\python.exe llama.cpp/convert_hf_to_gguf.py models/qwen3-hf --outfile models/qwen3-f16.gguf --outtype f16
cmake --build build-cpu --config Release --target llama-quantize --parallel 4
.\build-cpu\bin\Release\llama-quantize.exe models/qwen3-f16.gguf models/qwen3-q4_k_m.gguf Q4_K_M
```

Linux 或 macOS，继续使用主线配置好的 `build-cpu`：

```bash
./.venv-convert/bin/python llama.cpp/convert_hf_to_gguf.py models/qwen3-hf --outfile models/qwen3-f16.gguf --outtype f16
cmake --build build-cpu --config Release --target llama-quantize --parallel 4
./build-cpu/bin/llama-quantize models/qwen3-f16.gguf models/qwen3-q4_k_m.gguf Q4_K_M
```

这里没有重新配置主线 build；只是说明主线此前只构建 `llama-cli`，量化工具需要显式增加构建目标。若换成其他生成器，应采用那个生成器的实际可执行文件位置，不能把 Windows 的 `Release` 子目录套到所有平台。

把两步实际命令、终端输出及产物的实际字节数、SHA-256 与这轮环境记录放在一起。Windows 可对新产物使用 `Get-Item` 和 `Get-FileHash -Algorithm SHA256`；Linux 用 `sha256sum`，macOS 用 `shasum -a 256`。这些生成产物没有本设计预知的正确 SHA，不能拿官方 Q8_0 的 SHA 作为目标值。记录自行转换的身份不等于已经验证转换前后输出、质量或模型兼容性；后续按本章同请求协议检查实际加载与回答。

## 五、本批实际证据与未执行边界

复用了已经保存的模型产物 B 清单与原 API：`.references/inference-local/qwen-artifacts/base-pinned-api.json`，9,940 字节，SHA-256 `19169f9c9fe1f02cc1841c2a2e0ddb8f709405776968a4ce8d6cdc3c783a3f1b`。本次实际读取全部 10 个 siblings 元数据、B 笔记及候选的起始目录/构建/转换相关段落，没有取得这些 10 个文件的正文或权重作为新下载。

新核的官方小源码仅通过 HTTPS 读为文字，未另写缓存文件、未 import：

| 来源 | 实际读取范围 | 返回字节 / SHA-256 |
|---|---|---|
| `huggingface_hub` 标签 `v0.36.0` 的 `src/huggingface_hub/_snapshot_download.py` | 全文 1–343，包含完整 snapshot_download 及必要内部调用点 | 16,166 / `6fe37361072f92db008ab21f1902a0cd0c2ef30d12ea58414ef9c9e52eac6b0f` |
| 同标签 `setup.py` | 1–45、139–163；完整 get_version、直接依赖声明、Python 要求及分类；另定位 123 行 | 5,055 / `a950d5ffcf4746bc50662a5a7385cd889e9f21f64d8710b44ab13329fa7750e5` |
| Transformers 标签 `v4.57.6` 的 `src/transformers/dependency_versions_table.py` | 只定位读取第 27 行 Hub 约束，不记全表通读 | 3,855 / `d2b53b3edb55fe773d7b843a3586b17c75beb610490f00adf38f7b9aaaa058f9` |

Hub 0.36.0 的 `setup.py` 要求 Python `>=3.8.0`，分类包含 Python 3.12；llama.cpp 根声明 `>=3.10,<3.15`，所以建议 3.12 同时落在这两者声明范围。Hub 对 `hf-xet` 等还有平台条件依赖；本次不扩展下载后端或完整 wheel 审计。[Hub 固定 setup.py](https://github.com/huggingface/huggingface_hub/blob/v0.36.0/setup.py#L14-L23)、[Python 声明](https://github.com/huggingface/huggingface_hub/blob/v0.36.0/setup.py#L143-L158)、[llama.cpp 项目声明](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/pyproject.toml#L1-L17)

访问 Hub 0.36.0 文档页时网页工具返回不可访问，随后读固定标签官方源码。尝试 GitHub tag API 解析不可变提交时遇到 403 rate limit；没有使用凭据或继续扩大请求。因此这次新增 Hub/Transformers 来源身份记录为**版本标签 URL + 实际返回字节 SHA-256**，不编造未取得的 tag 对象或 commit。llama.cpp 和原模型的完整提交仍沿用前面已核身份。

执行范围只有阅读本地文字、标准库 JSON 元数据查看，以及官方小源码文字获取与散列。上面的下载/校验设计块没有被保存成可执行脚本，也没有被运行；没有新实验或验证报告。安装兼容、实际下载、10 文件身份核验、转换和推理是否成功，均仍属于读者操作或以后另行授权的执行范围。
