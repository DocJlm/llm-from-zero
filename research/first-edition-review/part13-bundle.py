"""Build the reader archive for the inference course."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NAME='inference-experiments'
PUBLIC=ROOT/'docs/public/labs'/NAME/(NAME+'.zip')
START="""第十三编 · 推理与部署实验
解压后从包含 labs 的目录运行。读取第 1301、1303 节保存的采样轨迹和缓存不必下载模型。
Lab77 精确量化算术；Lab78 推测采样的概率分解；Lab79 校验官方 GGUF；Lab80 单请求客户端；Lab81 有限请求计划与结果汇总。
先运行 python -X utf8 labs/78-speculative-probability/speculative_probability.py --output my-runs/speculative.json 取得自己的概率表。
无需显卡也可用 Python 3.12 运行 python -X utf8 -m unittest discover -s labs/80-model-service -p test_loopback.py -v，在本机临时端口检验人工响应。连接第 1310 节的服务时再用 probe.py。
Lab77–79 的教学与校验脚本用 Python 3.10+ 标准库，Lab80、81 的复算用 Python 3.12。各目录 README.md 说明了运行前提；包内的 Lab53 是量化章节引用的补充实验，需要 CPU PyTorch。
要运行第 1309 节的本地模型，按正文另取指定版本的 llama.cpp 和 Qwen3 权重，并核对 labs/79-local-deployment/artifact.json。服务端与客户端各自启动；第 1310、1311 节的 vLLM 环境要求见正文。
"""


def members():
    paths = [ROOT/name for name in ['LICENSE.md', 'THIRD_PARTY_NOTICES.md',
        'labs/23-language-generation/validation/default/report.json',
        'labs/43-attention-positions/runs/2026-09-20-cpu-v1/report.json']]
    for number in [53, 77, 78, 79, 80, 81]:
        lab = next((ROOT/'labs').glob(f'{number}-*'))
        paths.extend(f for f in lab.iterdir() if f.is_file() and f.suffix in {'.md','.py','.json','.txt'})
        if number in (53,77,78):
            paths.extend(f for f in (lab/'outputs').rglob('*') if f.is_file() and '__pycache__' not in f.parts)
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
    (HERE/'part13-bundle.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(result['bytes'],len(files),result['sha256'])
