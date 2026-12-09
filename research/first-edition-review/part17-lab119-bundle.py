"""Derive reader controls and a separate download from the checked Lab119 reports."""
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part16_reader_archive import pack
from part17_reader_zip import HERE,ROOT,digest,read,write

LAB=Path('labs/119-failure-evidence')
PUBLIC=ROOT/'docs/public/labs/failure-intervals/failure-intervals.zip'
MANIFEST=HERE/'part17-lab119-bundle.json'
AUDIT=HERE/'part17-lab119-precision.json'
DATA=ROOT/'docs/.vitepress/theme/data/failure-intervals-v2.json'
SCRIPT=LAB/'interpret_v2.py'
BASE=LAB/'normal-scenarios-v1.json'
LIMIT=LAB/'boundary-scenarios-v2.json'
START="""第 1705 节 · 端点看起来都是 0.2000，判断为什么不同？

进入解压后含 labs 的目录。使用 Python 3.12 或更新版本的标准库。下面两次运行的结果目录都应尚不存在。
python -B -X utf8 labs/119-failure-evidence/interpret_v2.py --input labs/119-failure-evidence/normal-scenarios-v1.json --output five
python -B -X utf8 labs/119-failure-evidence/interpret_v2.py --input labs/119-failure-evidence/boundary-scenarios-v2.json --output edge

请用 interpret_v2.py 作为入口。interpret_v1.py 保留初版计算函数和文件身份，初版终端字段名只适用于 alpha 等于 0.05 的情况。
每次输出含输入、计算程序和入口副本、原数值报告 report.json 和带实际区间水平的 summary.json。零差异看 zero_difference，等效看 equivalence。各自 interval_level 是区间水平，interval 是端点。reject 为 true 表示拒绝该检验的原假设。等效检验拒绝的是边界上或边界外的联合原假设。null 表示临界位置的数值判断待核。

在 edge 中核前两行。两者的等效区间右端点保留四位都写成 0.2000，但只第一行严格低于上界。再看负向两行和最后两行。
把 normal-scenarios-v1.json 复制为 my-input.json，只在副本里把 alpha 改成 0.1。换新的输出目录，用 --input my-input.json 运行，核对新的两个区间水平。不要根据得到的结果挑选研究门槛。
所有数字均为作者设定的已知标准误正态例子。三份历史案例的出处见 archived-cases-v1.json，不能从这些存档推出这里的标准误。笔记模板供另存填写。

原文入口与采用范围见课程 1705。
https://pure.tue.nl/ws/portalfiles/portal/80918653/lakeequi2017.pdf
https://jmlr.org/papers/v22/20-303.html
https://docs.python.org/3.13/library/statistics.html#statistics.NormalDist
例子与程序按仓库许可使用，见 LICENSE.md 和 THIRD_PARTY_NOTICES.md。
"""
KEYS=[('original','boundary'),('alpha10','boundary10'),('alpha01','boundary01')]


def offline(path):
    audit=read(AUDIT)
    manifest=read(MANIFEST)
    assert digest(path)==manifest['sha256']
    checks=[]
    with ZipFile(path) as z, TemporaryDirectory(prefix='intervals-v2-') as tmp:
        root=Path(tmp).resolve()
        members=manifest['members']
        assert z.testzip() is None and sorted(z.namelist())==sorted('failure-intervals/'+k for k in members)
        for name,h in members.items():
            f=(root/name).resolve()
            assert f.is_relative_to(root)
            f.parent.mkdir(exist_ok=True,parents=True)
            f.write_bytes(z.read('failure-intervals/'+name))
            assert digest(f)==h
        for pair in KEYS:
            for key,source in zip(pair,[BASE,LIMIT]):
                record=audit['runs'][key]
                src=root/source
                if record['alpha']!=0.05:
                    changed=read(src)
                    changed['alpha']=record['alpha']
                    src=root/(key+'.json')
                    write(src,changed)
                assert digest(src)==record['source_sha256']
                out=root/key
                cmd=[sys.executable,'-B','-I','-S','-X','utf8',SCRIPT,'--input',src,'--output',out]
                summary=json.loads(subprocess.check_output(cmd,cwd=root,timeout=30))
                assert summary==read(out/'summary.json')
                assert summary['report_sha256']==digest(out/'report.json')
                assert read(out/'report.json')['cases']==record['cases']
                checks.append(dict(key=key,levels=record['levels'],cases=len(record['cases'])))
        core=root/LAB/'interpret_v1.py'
        core.write_bytes(core.read_bytes()+b'\n')
        refused=subprocess.run([sys.executable,'-B','-I','-S','-X','utf8',SCRIPT,'--input',BASE,
                                '--output','bad'],cwd=root,capture_output=True,timeout=20)
        assert refused.returncode and b'unexpected_core_sha256' in refused.stderr and not (root/'bad').exists()
    return dict(archive=manifest['sha256'],members=len(members),runs=checks,changed_core_rejected=True)


if __name__=='__main__':
    assert __debug__
    recorded=read(AUDIT)
    assert digest(ROOT/SCRIPT)==recorded['entry']
    paths=[ROOT/LAB/s for s in ('interpret_v1.py','interpret_v2.py','normal-scenarios-v1.json',
           'boundary-scenarios-v2.json','archived-cases-v1.json','failure-notebook-template.md')]
    paths.extend([ROOT/'LICENSE.md',ROOT/'THIRD_PARTY_NOTICES.md'])
    pack('failure-intervals',PUBLIC,paths,START,MANIFEST)
    result=offline(PUBLIC)
    PUBLIC.with_name('SHA256SUMS.txt').write_bytes((digest(PUBLIC)+'  '+PUBLIC.name+'\n').encode('ascii'))
    views=[]
    for first,second in KEYS:
        group=[recorded['runs'][k] for k in (first,second)]
        cases=[r for g in group for r in g['cases']]
        assert len(cases)==len(set(c['id'] for c in cases))==11
        assert all(c['alpha']==group[0]['alpha'] and c['bounds']==[-.2,.2] for c in cases)
        views.append(dict(alpha=group[0]['alpha'],cases=cases,
                          inputs=[g['source_sha256'] for g in group],
                          reports=[g['report_sha256'] for g in group]))
    original=read(ROOT/LAB/'results/reference-v1/execution/report.json')
    assert views[0]['cases'][:5]==original['cases']
    write(DATA,dict(views=views,precision_audit_sha256=digest(AUDIT),entry_sha256=recorded['entry'],
                    core_sha256=original['sources']['script_sha256']))
    result.update(data_sha256=digest(DATA),script=digest(Path(__file__)))
    write(HERE/'part17-lab119-offline.json',result)
    print('33 retained cases; altered core refused before output')
