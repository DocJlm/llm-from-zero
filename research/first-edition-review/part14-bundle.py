"""Build the reader archive for the evaluation course."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NAME='evaluation-reliability'
PUBLIC=ROOT/'docs/public/labs'/NAME/(NAME+'.zip')
START="""第十四编 · 评测与可靠性
从解压后包含 labs 与 research 的目录开始。以下两步只需 Python 3.10+ 标准库。
1. python -X utf8 research/first-edition-review/part14-score-sheet.py 复算保存的 12 份作答。plan.json 在发送前固定输入与结束判据；grades.json 是 Codex 逐份阅读后给出的判断。
2. python -X utf8 labs/83-text-code-scoring/run_lab.py --out my-runs/report.json 运行文本和代码评分示例。python -X utf8 labs/83-text-code-scoring/test_scoring.py 检查评分器。
labs/82-task-evaluation 内四份手写示例与 research/first-edition-review/part14-cpu-sheet 内十二份模型回答分开保存。
若要重新生成一轮，另备第 1309 节的固定 llama.cpp 与 Qwen3-0.6B Q8_0，运行 part14-run-sheet.py --help；输出目录必须是新目录。一次服务器只运行本轮，单槽依次作答。评分者需要对新文本重新逐项判断。
"""


def members():
    paths = [ROOT / name for name in [
        'LICENSE.md', 'THIRD_PARTY_NOTICES.md', 'labs/81-inference-benchmark/cases.json',
        'labs/23-language-generation/validation/default/report.json',
        'labs/54-small-sft/outputs/comparison-v2/report.json',
        'labs/54-small-sft/outputs/comparison-v2/selection-before-heldout.json',
        'research/reading/retention-review-fixture.json',
        'research/retention-review-statistical-check-v2.json',
        'research/evaluation-text-lab-verification.md']]
    paths.extend(HERE / name for name in ['part14-run-sheet.py','part14-score-sheet.py'])
    paths.extend((HERE / 'part14-cpu-sheet').glob('*.json'))
    for name in ['82-task-evaluation', '83-text-code-scoring']:
        paths.extend(p for p in (ROOT / 'labs' / name).rglob('*') if p.is_file()
                     and p.suffix in {'.md','.py','.json','.jsonl','.csv'})
    return {p.relative_to(ROOT).as_posix():p.read_bytes() for p in paths}


if __name__=='__main__':
    files=members()
    files['START.txt']=START.encode()
    PUBLIC.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(PUBLIC,'w') as z:
        for path,raw in sorted(files.items()):
            entry=ZipInfo(NAME+'/'+path,(2026,11,15,0,0,0))
            entry.create_system=3
            entry.external_attr=0o100644 << 16
            z.writestr(entry,raw,compress_type=ZIP_DEFLATED)
    with ZipFile(PUBLIC) as z:
        assert z.testzip() is None
        assert {n.partition('/')[2]:z.read(n) for n in z.namelist()}==files
    result=dict(archive=PUBLIC.relative_to(ROOT).as_posix(),bytes=PUBLIC.stat().st_size,
                sha256=sha256(PUBLIC.read_bytes()).hexdigest(),members={k:sha256(v).hexdigest() for k,v in sorted(files.items())})
    (HERE/'part14-bundle.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8',newline='\n')
    print(result['bytes'],len(files),result['sha256'])
