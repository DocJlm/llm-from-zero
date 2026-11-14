"""Package the five adaptation experiments and the inputs used to verify their saved runs."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NAME='finetuning-experiments'
PUBLIC=ROOT/'docs/public/labs'/NAME/(NAME+'.zip')
START="""第十编 CPU 实验
从解压后包含 labs 和 research 的目录运行。先按相应实验的 README.md 安装 CPU 版 PyTorch。归档微调检查点使用 Python 3.12.10、torch 2.8.0+cpu；恢复归档时环境身份须匹配。新训练可以使用新的输出目录。
Lab53 低秩增量与量化，Lab54 监督微调与能力保留，Lab55 直接偏好优化，Lab56 蒸馏，Lab57 模型合并。
第一次尝试可以运行 python -X utf8 labs/53-low-rank-adaptation/check_examples.py
若要从原始训练状态复核第十编的旧能力结果，可照 Lab54 README 先重训两个分支，再用 verify_saved.py 检查。包中保留Lab30 底座、原词表、旧语料和第一次选择权重的记录。实验使用原创小模型。第 1002 节的真实 Qwen 分词器按该节单独加载。
"""


def members():
    extras = [
        'LICENSE.md', 'THIRD_PARTY_NOTICES.md', 'labs/28-transformer-block/decoder.py',
        'labs/30-first-lm-training/train.py', 'labs/30-first-lm-training/verify_saved_run.py',
        'labs/30-first-lm-training/data/notes.jsonl',
        'labs/30-first-lm-training/outputs/formal-20260920/best-for-generation.pt',
        'labs/30-first-lm-training/outputs/formal-20260920/vocabulary.json',
        'research/reading/sft-training-design-config.json',
        'research/reading/sft-training-design-protocol-audit.json',
        'research/reading/sft-training-lab-before-lineage-fix/reports.py',
        'research/reading/dpo-lab-failures.md',
    ]
    paths = [ROOT / name for name in extras]
    archives = {
        53: ['outputs/cpu-formal'],
        54: ['data', 'outputs/smoke-v1', 'outputs/full-v1', 'outputs/assistant-v1',
             'outputs/comparison-v1', 'outputs/comparison-v2'],
        55: ['outputs/cpu-formal', 'outputs/cpu-formal-identity-v2'],
        56: ['outputs/cpu-formal-v1'],
        57: ['results/reference-v1'],
    }
    for number, subdirectories in archives.items():
        lab = next((ROOT / 'labs').glob(f'{number}-*'))
        paths.extend(f for f in lab.iterdir() if f.is_file() and f.suffix in {'.py', '.json', '.md', '.txt'})
        for subdirectory in subdirectories:
            directory = lab / subdirectory
            assert directory.is_dir(), directory
            paths.extend(f for f in directory.rglob('*') if f.is_file() and '__pycache__' not in f.parts)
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
    (HERE/'part10-bundle.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(result['bytes'],len(files),result['sha256'])
