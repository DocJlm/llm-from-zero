"""Build the chapter 8 reader package from the fixed course inputs, scripts and saved outputs."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = 'data-pretraining'
DEST = ROOT/'docs/public/labs'/NAME/(NAME + '.zip')
LABS = {
    '34-data-pipeline': ('data','outputs/formal-20260920','outputs/formal-20260920-oracle-review.json'),
    '37-data-mixture-packing': ('outputs/cpu-float64-20260920',),
    '39-pretraining-stability': ('outputs/cpu-two-backends-20260920',),
}
START = """第八编 CPU 实验
在能看到 labs 文件夹的目录打开终端。包内包含三个实验的原创输入、配置、检查脚本、正式运行结果，以及 Lab39 需要的两份固定模型实现。

1. 来源和去重只使用 Python 标准库。对照归档时的 Unicode 数据库为 15.0.0。
python -X utf8 labs/34-data-pipeline/pipeline.py
python -X utf8 labs/34-data-pipeline/oracle_review.py
python -X utf8 labs/34-data-pipeline/verify_saved.py

2. 混合与打包使用 CPU PyTorch。
python -X utf8 labs/37-data-mixture-packing/mixture_packing.py
python -X utf8 labs/37-data-mixture-packing/verify_saved.py

3. 稳定性实验会重新训练模型。复核书中附带的检查点，请在 Python 3.12.10 与 torch 2.8.0+cpu 环境中运行。
python -X utf8 labs/39-pretraining-stability/verify_saved.py
也可在自己的 CPU 环境中新建运行，使用该环境复核新运行。
python -X utf8 labs/39-pretraining-stability/stability.py --output my-lab39-run
python -X utf8 labs/39-pretraining-stability/verify_saved.py --run my-lab39-run

三个实验目录各有 README.md 和 check_examples.py。Lab34 的候选数据包含刻意构造的误删和漏检，Lab37 和 Lab39 有各自的原创输入。
"""


def members():
    paths = [ROOT/name for name in ['LICENSE.md','THIRD_PARTY_NOTICES.md','labs/28-transformer-block/decoder.py',
                                     'labs/32-training-upgrade/training_upgrade.py']]
    for name, extra in LABS.items():
        folder = ROOT/'labs'/name
        paths.extend(p for p in folder.iterdir() if p.is_file() and p.suffix in ('.py','.json','.md','.txt'))
        for rel in extra:
            path = folder/rel
            paths.extend(sorted(v for v in path.rglob('*') if v.is_file()) if path.is_dir() else [path])
    return {p.relative_to(ROOT).as_posix():p for p in paths}


if __name__=='__main__':
    files={name:path.read_bytes() for name,path in members().items()}
    files['START.txt']=START.encode()
    DEST.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(DEST,'w') as z:
        for name,data in sorted(files.items()):
            member=ZipInfo(NAME+'/'+name,(2026,11,15,0,0,0))
            member.create_system=3
            member.external_attr=0o100644 << 16
            z.writestr(member,data,compress_type=ZIP_DEFLATED)
    with ZipFile(DEST) as z:
        assert z.testzip() is None
        assert {n.partition('/')[2]:z.read(n) for n in z.namelist()}==files
    summary=dict(path=DEST.relative_to(ROOT).as_posix(),bytes=DEST.stat().st_size,
                 sha256=sha256(DEST.read_bytes()).hexdigest(),
                 members={n:sha256(b).hexdigest() for n,b in sorted(files.items())})
    (HERE/'part08-bundle.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8')
    print(summary['bytes'],len(files),summary['sha256'])
