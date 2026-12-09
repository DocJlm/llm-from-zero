"""Build and run a self-contained supplement. Reads only frozen v1 inputs."""
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part16_reader_archive import pack
from part17_reader_zip import ROOT,HERE,read,write,digest

LAB=Path('labs/118-controlled-comparisons')
DOC=LAB/'MISSING_CELL.md'
SCRIPT=LAB/'missing_cell.py'
DEST=ROOT/'docs/public/labs/missing-condition/missing-condition.zip'
MANIFEST=HERE/'part17-lab118-bundle.json'
AUDIT=HERE/'part17-lab118-audit.json'
START="""第 1704 节 · 哪些结论还取决于缺失的那组结果？

解压后，在能看到 labs 的目录里打开终端。使用 Python 3.12 或更高版本的标准库，不需要联网。
先打开 labs/118-controlled-comparisons/MISSING_CELL.md。猜一猜，成功六题时，能确定交互量是零吗？

python -B -X utf8 labs/118-controlled-comparisons/missing_cell.py --hide 11 --example 11001111 --example 11111100
python -B -X utf8 labs/118-controlled-comparisons/missing_cell.py --hide 01 --example 00000000 --example 11111111

--hide 只选 00、10、01、11 之一。每个 --example 都给出那一整组的假想答案，按 Q1 到 Q8 排列，保留前导零。
examples 只列出指定的例子。最外层的 question 和 parent 汇总全部 256 份假想答卷，分别给每题相同权重、每份材料相同权重。
这里只用作者构造的表格做算术。不能从枚举次数推断真实发生概率。程序不会改动题表，也不会训练模型。
本书原创的文字、算例与程序按仓库许可使用，详见 LICENSE.md 和 THIRD_PARTY_NOTICES.md。
"""


def run_archive(archive):
    audit=read(AUDIT)
    meta=read(MANIFEST)
    assert digest(archive)==meta['sha256']
    with TemporaryDirectory(prefix='missing-') as tmp, ZipFile(archive) as z:
        root=Path(tmp).resolve()
        members=meta['members']
        assert z.testzip() is None
        assert sorted(z.namelist())==sorted('missing-condition/'+n for n in members)
        for name,h in members.items():
            dest=(root/name).resolve()
            assert dest.is_relative_to(root)
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(z.read('missing-condition/'+name))
            assert digest(dest)==h
        guide=(root/DOC).read_text(encoding='utf8')
        for link in re.findall(r'\]\(([^)]+)\)',guide):
            assert ((root/DOC).parent/link).is_file()
        commands=re.findall(r'^python .*$',guide,re.M)
        assert len(commands)==2 and all(s in START for s in commands)
        def invoke(*args):
            return json.loads(subprocess.check_output([sys.executable,'-B','-S','-X','utf8',SCRIPT,*args],
                                                     cwd=root,timeout=20))
        examples=[]
        for line in commands:
            parts=line.split()
            assert parts[:5]==['python','-B','-X','utf8',SCRIPT.as_posix()]
            report=invoke(*parts[5:])
            want=audit['enumeration']
            assert report['examples']==(want['by_hidden_cell']['11']['examples'] if report['hidden']=='11'
                                        else want['examples_01'])
            examples.append(report['examples'])
        vectors=[format(i,'08b') for i in range(256)]
        all_args=[token for bits in vectors for token in ('--example',bits)]
        checks=0
        for key,reference in audit['enumeration']['by_hidden_cell'].items():
            report=invoke('--hide',key,*all_args)
            assert list(report['examples'])==vectors
            for mode in ['question','parent']:
                assert report[mode]==reference[mode]
                actual=Counter()
                for bits,pair in report['examples'].items():
                    u,v=bits[:4].count('1'),bits[4:].count('1')
                    mean=Fraction(u+v,8) if mode=='question' else Fraction(2*u+v,12)
                    assert str(mean)==pair[mode]['mean']
                    actual[pair[mode]['interaction']]+=1
                    checks+=1
                assert actual==reference[mode]['counts']
        assert all(digest(root/n)==h for n,h in members.items())
    return dict(archive=meta['sha256'],members=len(members),audit=digest(AUDIT),
                commands=commands,examples=examples,all_vector_weight_pairs=checks,
                no_changed_sources=True,script=digest(Path(__file__)))


if __name__=='__main__':
    assert not sys.flags.optimize
    audit=read(AUDIT)
    assert digest(ROOT/SCRIPT)==audit['supplement']
    paths=[ROOT/DOC,ROOT/SCRIPT,ROOT/LAB/'author-table-v1.json',ROOT/LAB/'compare_v1.py',
           ROOT/'LICENSE.md',ROOT/'THIRD_PARTY_NOTICES.md']
    for f in paths[2:]:
        assert digest(f)==audit['archive']['members'][f.relative_to(ROOT).as_posix()]
    pack('missing-condition',DEST,paths,START,MANIFEST)
    result=run_archive(DEST)
    write(HERE/'part17-lab118-offline.json',result)
    print(result['all_vector_weight_pairs'],'answer and weighting combinations')
