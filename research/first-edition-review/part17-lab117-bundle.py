"""Ship the observed numeric states, local analysis and runner. Do not redistribute upstream code."""
from pathlib import Path
import json
from tempfile import TemporaryDirectory
import subprocess
import sys
from zipfile import ZipFile

from part16_reader_archive import pack
from part17_reader_zip import ROOT,HERE,read,write,digest

LAB=Path('labs/117-replication-target')
PROOF=HERE/'part17-lab117'
WIDGET=ROOT/'docs/.vitepress/theme/data/replication-null-direction.json'
DEST=ROOT/'docs/public/labs/linear-directions/linear-directions.zip'
GUIDE="""第 1703 节 · 只改输入的最后一位，这次能检出错误吗？

解压后进入含有 labs 和 research 的目录。下面一条只用 Python 3.12 或更新版本的标准库，复核已经保存的 CPU 报告。
python -B -X utf8 labs/117-replication-target/inspect_rows.py --report research/first-edition-review/part17-lab117/challenge.json

输出最前面的三行依次给出三份输入的 Ax、BAx、基座结果及三套参考。接着每个观察状态各列三串数字。每一位对应一个输入，1 表示至少一个坐标不满足该参考的容差。
declared 是按公式写的参照，missing 漏乘缩放，double 重复加增量。后两种是本书故意写错的参照，没有改动上游代码。
非零 B 时请对照 missing=001 和 double=001。再看最后一组零 B，为何两串都成了 000？

可选的真实前向重跑需要匹配的 CPU 环境以及单独取得并核对的 Microsoft LoRA 固定源码和许可。阅读实验手册后执行下面两条，第二条才会加载已核对源码。
python -B -X utf8 labs/117-replication-target/fetch_source_v1.py --output-dir .references/linear-reader
python -B -X utf8 labs/117-replication-target/replicate_v1.py --layers .references/linear-reader/layers.py --fixture labs/117-replication-target/probe-null-direction.json --output my-directions
把第一条读报告命令中 --report 后的路径改为 my-directions/report.json，复算你自己的结果。

程序和例子采用本仓库的许可，见 LICENSE.md 与 THIRD_PARTY_NOTICES.md。上游固定版本与 MIT 许可入口见 protocol-v1.json。这里只核对小层的数值与状态，不测任务表现、速度或显存。
"""


def main():
    data=read(PROOF/'challenge.json')
    audit=read(PROOF/'audit.json')
    assert digest(PROOF/'challenge.json')==audit['runs']['challenge']['projection_sha256']
    assert digest(ROOT/LAB/'inspect_rows.py')==audit['independent_check']
    assert digest(ROOT/LAB/'probe-null-direction.json')==data['sources']['fixture']['sha256']
    subset=[]
    for case in data['cases']:
        if case['dtype']=='float64' and not case['fan_in_fan_out'] and case['merge_weights']:
            subset.append({**case,'states':[case['states'][0]]})
    assert [c['zero_b_control'] for c in subset]==[False,True]
    write(WIDGET,dict(cases=subset,runtime=data['runtime'],sources=data['sources'],
             fixture=read(ROOT/LAB/'probe-null-direction.json'),report_sha256=digest(PROOF/'challenge.json')))
    paths=[ROOT/LAB/s for s in ('inspect_rows.py','probe-null-direction.json','protocol-v1.json',
           'replicate_v1.py','oracle_v1.py','fetch_source_v1.py')]
    paths.extend([PROOF/'challenge.json',ROOT/'LICENSE.md',ROOT/'THIRD_PARTY_NOTICES.md'])
    pack('linear-directions',DEST,paths,GUIDE,HERE/'part17-lab117-bundle.json')
    with TemporaryDirectory(prefix='directions-') as tmp, ZipFile(DEST) as z:
        base=Path(tmp).resolve()
        for n in z.namelist():
            f=(base/n).resolve()
            assert f.is_relative_to(base)
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(z.read(n))
        cwd=base/'linear-directions'
        report=PROOF.relative_to(ROOT)/'challenge.json'
        cmd=[sys.executable,'-B','-S','-X','utf8',LAB/'inspect_rows.py','--report',report]
        out=subprocess.check_output(cmd,cwd=cwd,timeout=30).decode().splitlines()
        assert len(out)==57 and all('declared=000' in row for row in out if 'missing=' in row)
        assert sum('missing=001 double=001' in row for row in out)==40
        assert sum('missing=000 double=000' in row for row in out)==5
        data['cases'][0]['states'][0]['output'][1][0]+=1
        write(cwd/report,data)
        failure=subprocess.run(cmd,cwd=cwd,capture_output=True,timeout=30)
        assert failure.returncode and b'output mismatch' in failure.stderr
        print('9 conditions, 45 states, changed output rejected')


if __name__=='__main__':
    main()
