"""Bundle the seven architecture experiments, their recorded runs and fixed decoder dependency."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NAME='architecture-experiments'
PUBLIC=ROOT/'docs/public/labs'/NAME/(NAME+'.zip')
START="""第九编的七个 CPU 实验
打开解压后包含 labs 的目录，沿用课程的 Python 3.12、PyTorch 2.8.0+cpu 环境。复算归档使用 Python 3.12.10。
参数与算量：labs/41-architecture-scaling
共享 KV 与旋转位置：labs/43-attention-positions
潜在表示与混合注意力：labs/44-latent-hybrid
专家路由与多 token 预测：labs/49-moe-mtp
线性注意力与状态：labs/50-linear-state
选择性状态空间：labs/51-selective-state
离散扩散：labs/52-diffusion-language

先打开相应实验目录的 README.md。照正文示例从包的根目录运行，检查脚本可以读取 runs 中的参考结果。例如：
python -X utf8 labs/41-architecture-scaling/check_examples.py
python -X utf8 labs/41-architecture-scaling/verify_saved.py
需要另存计算结果时指定一个新目录。包内含 Lab41 会按 SHA-256 核对的 Lab28 解码器，以及 Lab49 旧版对照命令需要的历史代码。
"""


def members():
    paths=[ROOT/f for f in ['LICENSE.md','THIRD_PARTY_NOTICES.md','labs/28-transformer-block/decoder.py']]
    for num in [41,43,44,49,50,51,52]:
        folder=next((ROOT/'labs').glob(f'{num}-*'))
        paths.extend(p for p in folder.iterdir() if p.suffix in {'.md','.py','.json','.txt'} and p.is_file())
        paths.extend(p for p in (folder/'runs').glob('*/*') if p.is_file())
    archive=ROOT/'research/reading/moe-mtp-repair-before/labs/49-moe-mtp'
    paths.extend(p for p in archive.iterdir() if p.is_file())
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
    (HERE/'part09-bundle.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(result['bytes'],len(files),result['sha256'])
