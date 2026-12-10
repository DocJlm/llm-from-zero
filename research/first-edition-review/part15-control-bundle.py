"""Build the reader archive for the control, recovery and assistant-delivery chapters."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = 'assistant-workbook'
ARCHIVE = ROOT/'docs/public/labs'/NAME/(NAME+'.zip')
LAB93 = ROOT/'labs/93-agent-control'
LAB94 = ROOT/'labs/94-task-state'
LAB95 = ROOT/'labs/95-trust-boundaries'
CASES = ['N01','E01','E07','E08','E09']
START = """第十五编 · 从控制循环到可安装的学习助手
解压后从包含 labs、research 和 dist 的目录运行。实验使用 Python 3.13、jsonschema 4.26.0；安装版助手支持 Python 3.12 及以上。建议用 python -m venv .reader-env 新建环境，激活后执行：
python -m pip install -r labs/93-agent-control/requirements.txt

1511：python -X utf8 -B labs/93-agent-control/replay.py --output labs/93-agent-control/results/my-run
在 runs/S12、S48、S67 中分别对照实际动作和停止原因。reference-v1 是保存的参照。
1512：python -X utf8 -B labs/94-task-state/run.py --output results/my-run
父进程会启动并回收多个本地子进程，保存应用数据库、工具数据库及真实退出码。Lab94 的 README 是最初冻结的输入；实际使用说明在 IMPLEMENTATION.md。新目录名必须尚未使用。
1513：python -X utf8 -B research/first-edition-review/part15-permission-check.py
这里提供五份既有运行的只读评审材料，覆盖正常保存、重复回执、观察丢失、事件日志缺失和权限修订。可只用文本编辑器阅读 evaluation-view 下的事件，再与 evaluation.json 比较。
1514：python -m pip install dist/llm_study_assistant-0.1.0.dev1-py3-none-any.whl
请在新环境中安装。此开发包为 v9 构建，任务名和笔记标题上限各为 160 个 Unicode 码点。若与同名旧包混用，检查安装环境和文件摘要。
llm-study doctor --workspace my-study --json
llm-study init --workspace my-study
llm-study serve --workspace my-study
打开启动时给出的本地地址，将当次连接令牌粘贴进页面。普通摘录模式无需模型。要查看构建源代码或重建 wheel，解开 dist 内的同版本源码包，按 INSTALL.md 操作。
"""


def files():
    paths = [ROOT/'LICENSE.md', ROOT/'THIRD_PARTY_NOTICES.md',
             ROOT/'research/application-agent-control-lab-freeze.json',HERE/'part15-permission-check.py',
             HERE/'part15-recovery-traces.py', HERE/'part15-recovery-traces.json']
    for lab in [LAB93,LAB94]:
        paths.extend(f for f in lab.iterdir() if f.is_file())
        for folder in ['raw','negative']:
            paths.extend(f for f in (lab/folder).rglob('*') if f.is_file())
    paths.extend(ROOT/r['path'] for r in json.loads((LAB93/'source-bindings.json').read_bytes())['files'])
    paths.extend(p for p in (LAB93/'results/reference-v1').rglob('*') if p.is_file())
    paths.extend(LAB95/name for name in ['common.py','evaluator.py','schemas.json','requirements.txt'])
    for case in CASES:
        folder=LAB95/'results/reference-v1/runs'/case/'task_scoped'
        paths.extend([folder/'evaluation.json', folder/'backend-trace.json',folder/'runtime.json'])
        paths.extend(p for p in (folder/'evaluation-view').iterdir() if p.is_file())
    for name in ['agent-control-loop','task-state-and-memory']:
        paths.append(ROOT/'docs/zh-cn/course/15-applications'/(name+'.md'))
    result={p.relative_to(ROOT).as_posix():p.read_bytes() for p in paths}
    release=ROOT/'labs/96-assistant-delivery/results/release-build-v9'
    for ext in ['*.whl','*.tar.gz']:
        p,=release.glob(ext)
        result['dist/'+p.name]=p.read_bytes()
    result['START.txt']=START.encode()
    return result


def build():
    data=files()
    ARCHIVE.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(ARCHIVE,'w') as z:
        for name,raw in sorted(data.items()):
            entry=ZipInfo(NAME+'/'+name,(2026,11,15,0,0,0))
            entry.create_system=3
            entry.external_attr=0o100644 << 16
            z.writestr(entry,raw,compress_type=ZIP_DEFLATED)
    with ZipFile(ARCHIVE) as z:
        assert z.testzip() is None and len(z.namelist()) == len(data)
        for name,raw in data.items():
            assert z.read(NAME+'/'+name)==raw
    result=dict(archive=ARCHIVE.relative_to(ROOT).as_posix(),bytes=ARCHIVE.stat().st_size,
                sha256=sha256(ARCHIVE.read_bytes()).hexdigest(),
                members={p:sha256(raw).hexdigest() for p,raw in sorted(data.items())})
    (HERE/'part15-control-bundle.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(len(data),result['bytes'],result['sha256'])


if __name__=='__main__':
    build()
