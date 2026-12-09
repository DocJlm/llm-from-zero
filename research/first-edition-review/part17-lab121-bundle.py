"""Publish only the bounded CPU pair exercise, the author fixture and reports, no weights."""
from pathlib import Path

from part16_reader_archive import pack
from part17_reader_zip import ROOT, HERE, digest, read, write

LAB = ROOT/'labs/121-small-lm-project'
RUN = LAB/'results/ddp-cpu-v2'
EV = HERE/'part17-lab121-compare.json'
DATA = ROOT/'docs/.vitepress/theme/data/cpu-pair.json'
DEST = ROOT/'docs/public/labs/cpu-pair/cpu-pair.zip'
INDEX = HERE/'part17-lab121-bundle.json'
START = """第 1707 节 · 两个进程如何接上第 3 步

解压后进入能看到 labs 的那一层。先读 labs/121-small-lm-project/CPU-PAIR.md。
先看 trace.json 即可对照两条轨迹。另选已准备好 PyTorch、NumPy 和 Gloo 的独立 CPU 环境复跑。
python -E -B -X utf8 labs/121-small-lm-project/run_cpu_pair.py --output my-pair

仅使用作者自写工程数据。这个包不含软件依赖、旧检查点或上游文本，不启动云服务。
原版完整实验、第一次通信失败和更多来源另见 Lab 121 主练习包 V3。
训练与审计沿用 V3 原件。新增启动、分界状态检查及抽样对照，见 CPU-PAIR.md。
PyTorch 2.7 通信文档 https://docs.pytorch.org/docs/2.7/distributed.html
PyTorch 2.7 序列化说明 https://docs.pytorch.org/docs/2.7/notes/serialization.html
许可与说明见 LICENSE.md 和 THIRD_PARTY_NOTICES.md。
"""


def bundle():
    stage = read(RUN/'stage.json')
    evidence = read(EV)
    files = []
    for name, sha in stage['from_v3'].items():
        assert digest(LAB/name) == sha
        files.append(LAB/name)
    runner = LAB/'run_cpu_pair.py'
    assert digest(runner) == evidence['controller'] == stage['added_launcher']
    assert all(digest(RUN/k) == h for k, h in evidence['inputs'].items())
    reports = [read(RUN/n/'run.json') for n in ['continuous', 'prefix', 'resumed']]
    assert reports[1]['history'] == reports[0]['history'][:2]
    assert reports[0]['history'] == reports[2]['history']
    audit = read(RUN/'audit.json')
    assert audit['passed'] and all(audit['state_comparisons'].values())
    payload = dict(records=evidence['records'], gradient=audit['first_gradient_max_abs'],
                   comparison_sha256=digest(EV), history=reports[0]['history'],
                   torch=reports[0]['identity']['torch'], manifest=reports[0]['identity']['prepared_manifest_sha256'])
    for row in payload['records']:
        for sample in row['samples']:
            rank = sample['rank']
            assert sample['reset'] == payload['history'][0]['window_starts_by_rank'][rank]
            if row['step'] == 2:
                assert sample['restored'] == payload['history'][2]['window_starts_by_rank'][rank]
            else:
                assert sample['restored'][0] == audit['next_starts_by_rank'][rank]
    write(DATA, payload)
    write(LAB/'trace.json', payload)
    files += [ROOT/'LICENSE.md', ROOT/'THIRD_PARTY_NOTICES.md', LAB/'CPU-PAIR.md', runner, LAB/'trace.json',
              RUN/'stage.json', RUN/'audit.json', RUN/'boundaries.json']
    for name in ['continuous', 'prefix', 'resumed']:
        files += [RUN/name/'run.json', RUN/(name+'-exit.json')]
        if name != 'resumed':
            files.append(RUN/name/'first-gradient-reference.json')
    pack('cpu-pair', DEST, files, START, INDEX)
    (DEST.parent/'SHA256SUMS.txt').write_bytes((digest(DEST)+'  cpu-pair.zip\n').encode())


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError("assertions required")
    bundle()
