"""Build the self-contained reader materials for chapters 1501–1510."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = 'application-retrieval'
ARCHIVE = ROOT/'docs/public/labs'/NAME/(NAME+'.zip')
START = """第十五编 · 从请求到检索答案（1501–1510）
解压后，从能看见 labs 和 research 的目录运行下列命令。
1. python -X utf8 labs/84-prompt-assembly/assemble.py --out my-runs/prompts
2. 安装 labs/85-structured-output/requirements.txt 后，运行 python -X utf8 research/first-edition-review/part15-structured-check.py。四个原始响应在同目录的 part15-structured-record 内，可直接阅读。
3. 在 Lab86 README 查看如何重放本地只读卡片查询。Lab87 记录资料修订、位置与可见性，Lab88 在这套资料上运行倒排检索；各自 README 有完整命令和所需依赖。
4. Lab89、90 采用 CPU 运行指定版本的向量模型和重排模型。Lab91 只使用分词器、模板和保存的回答。权重、分词器与运行环境须按各 Lab 的 README 另行准备。各自的 results/reference-v1 提供可直接阅读的参考记录。
5. Lab92 只使用包内材料和 Python 标准库，运行 python -X utf8 labs/92-rag-evaluation/evaluate.py --output results/my-run 查看检索、回答与标注之间的对应。
6. 重新生成四份结构化回答需要第 1309 节指定的 CPU llama-server 和 Qwen3 Q8_0 模型。运行 python research/first-edition-review/part15-structured-run.py --help 查看参数。
"""


def members():
    labs = [next((ROOT/'labs').glob(f'{i}-*')).relative_to(ROOT).as_posix() for i in range(84,93)]
    paths = subprocess.check_output(['git','ls-files','-z','--',*labs],cwd=ROOT).decode().split('\0')[:-1]
    paths += ['LICENSE.md','THIRD_PARTY_NOTICES.md',
              'research/application-index-fixtures-freeze-v1.json','research/application-sparse-fixtures-freeze-v1.json',
              'research/application-dense-fixtures-freeze-v1.json','research/application-rerank-fixtures-freeze-v1.json',
              'research/application-rag-fixtures-freeze-v1.json','research/application-rag-eval-lab-freeze.json',
              'research/reading/application-rag-eval-hand-inputs.json','research/results/application-rag-eval-hand-v1.json',
              'research/manifests/inference-local-qwen-artifacts.json','research/results/application-rerank-model-sanity-v1.json',
              'research/first-edition-review/part15-structured-run.py','research/first-edition-review/part15-structured-check.py']
    paths.extend(f.relative_to(ROOT).as_posix() for f in (HERE/'part15-structured-record').glob('*.json'))
    for chapter in ['retrieval-vectors','fusion-and-reranking','retrieval-grounded-answers','retrieval-answer-evaluation']:
        paths.append(f'docs/zh-cn/course/15-applications/{chapter}.md')
    return {p:(ROOT/p).read_bytes() for p in paths}


def build():
    files = members()
    files['START.txt'] = START.encode()
    ARCHIVE.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(ARCHIVE,'w') as z:
        for name,raw in sorted(files.items()):
            entry = ZipInfo(NAME+'/'+name,(2026,11,15,0,0,0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            z.writestr(entry,raw,compress_type=ZIP_DEFLATED)
    with ZipFile(ARCHIVE) as z:
        assert z.testzip() is None and len(z.namelist())==len(files)
        for name,raw in files.items():
            assert z.read(NAME+'/'+name)==raw
    result = dict(archive=ARCHIVE.relative_to(ROOT).as_posix(),bytes=ARCHIVE.stat().st_size,
                  sha256=sha256(ARCHIVE.read_bytes()).hexdigest(),
                  members={p:sha256(raw).hexdigest() for p,raw in sorted(files.items())})
    (HERE/'part15-retrieval-bundle.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(len(files),result['bytes'],result['sha256'])


if __name__=='__main__':
    build()
