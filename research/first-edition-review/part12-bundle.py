"""Build the reader archive for the training systems course."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NAME='training-systems'
PUBLIC=ROOT/'docs/public/labs'/NAME/(NAME+'.zip')
START="""第十二编 · 训练系统实验
解压后打开包含 labs 和 research 的目录。Lab66–68 使用 Python 3.12 和 PyTorch 2.8.0+cpu。先从 Lab66 的两次更新开始：
python -B -X utf8 labs/66-training-execution/observe.py --output labs/66-training-execution/results/my-observation
Lab67 把普通计时和 Profiler 分开。results/reference-v1 是首次导出失败时的原始记录；trace-recovery-v1 中有补采的两个 trace。读者新运行请指定新目录。
Lab69–71、73、75 用 Python 标准库核对分块、通信或排程。Lab74、76 另用 CPU PyTorch 自动求导作梯度参照。Lab75 的 reference-v1/timeline.html 可离线打开。
Lab72 用两个真实进程核验 DDP，需要 Linux、Python 3.12、PyTorch 2.8.0+cpu 和可用的 Gloo 传输。要先了解结果，可以用标准库运行
python labs/72-data-parallel-training/run_lab.py --verify labs/72-data-parallel-training/results/reference-linux-v1
各实验的 README.md 说明了输入、结果文件和命令。第 1205 节另引用第七编的 Lab32。GPU 精度、Triton 内核与集群扩展部分按正文给出的环境和验证设计阅读。
"""


def members():
    # These frozen design files are checked by the normal experiment entry points.
    contracts = {
        'profiler': ['design.md', 'root-results.md'], 'recompute': ['design.md'],
        'triton': ['design.md', 'freeze.json', 'handoff.md'],
        'flash-attention': ['notes.md', 'design.md', 'independent-design-review.md', 'execution-design.md'],
        'collectives': ['design.md', 'design.json', 'execution-design.md'],
        'ddp': ['notes.md', 'design.md', 'design.json', 'execution-design.md', 'independent-design-review.md', 'linux-execution-addendum.md'],
        'sharding': ['design.md', 'design.json', 'notes.md'],
        'tensor-parallel': ['design.md', 'design.json', 'notes.md'],
        'pipeline': ['design.md', 'design.json', 'reading.md'],
        'expert-parallel': ['design.md', 'design.json', 'notes.md'],
    }
    paths = [ROOT / name for name in ['LICENSE.md', 'THIRD_PARTY_NOTICES.md', 'labs/28-transformer-block/decoder.py']]
    paths.extend(ROOT/'research/reading'/f'training-systems-{topic}-{suffix}'
                 for topic, suffixes in contracts.items() for suffix in suffixes)
    for number in range(66,77):
        lab = next((ROOT/'labs').glob(f'{number}-*'))
        paths.extend(f for f in lab.iterdir() if f.is_file() and f.suffix in {'.md','.py','.json','.html','.txt'})
        archives = ['reference-v1']
        if number == 67:
            archives.extend(['export-probe-v1', 'trace-recovery-v1'])
        if number == 72:
            archives.append('reference-linux-v1')
            paths.append(lab/'archived-source/reference-v1/run_lab.py')
        for name in archives:
            folder = lab/'results'/name
            assert folder.is_dir(), folder
            paths.extend(f for f in folder.rglob('*') if f.is_file() and '__pycache__' not in f.parts)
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
    (HERE/'part12-bundle.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(result['bytes'],len(files),result['sha256'])
