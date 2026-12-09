"""Create a supplement without changing the original author cases, research design or CLI."""
from hashlib import sha256
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory
import subprocess
from zipfile import ZipFile

from part16_reader_archive import ROOT,pack

HERE=Path(__file__).resolve().parent
LAB=Path('labs/115-research-question')
PUBLIC=ROOT/'docs/public/labs/weight-reversal/weight-reversal.zip'
MANIFEST=HERE/'part17-lab115-bundle.json'
GUIDE="""第 1701 节 · 同一份答卷，两种算法会选出谁？

解压后在含有 labs 的目录运行。只需要 Python 3.12 或更新版本的标准库。
python -B -X utf8 labs/115-research-question/compare_weights.py --census
python -B -X utf8 labs/115-research-question/compare_weights.py --a 11000000 --b 00001111 --reserved 81 --output my-count.json

每行从 Q1 排到 Q8。0 表示已完成但未成功，1 表示已完成且成功。本练习中没有超时和未运行。
labels.question 是每题等权的 B 减 A，labels.parent 是三份材料各占三分之一时的 B 减 A。按网页的两行数字替换 --a 和 --b，保留前导零。输出路径需尚不存在。
--census 是按二项式系数计数，表示构造表数量，没有模型准确率含义。

budget_example 是另一项演算。给指令、问题、分隔符等留出 reserved 个位置，剩下的依次装入各段的前缀。假定四段分别长 150、160、122、90。可改为 79、80、81，比较第三段末尾有没有留下、第四段能读到多少。
这些长度均为题设，不曾调用分词器。study-question-v1.json 保留未执行的设计状态。author-cases-v1.json 提供分组和原始算例，原表 B 的 Q6 超时，与这里的全完成题表分开。
原创脚本、文字与例子依仓库许可使用，见 LICENSE.md 和 THIRD_PARTY_NOTICES.md。
"""


def read(p):
    return json.loads(p.read_bytes())


def main():
    sys.path.insert(0,str(ROOT/LAB))
    import compare_weights as exercise
    checked=0
    for reserve in range(513):
        report=exercise.budget(reserve)
        for name,n in [('A',2),('B',4)]:
            row=report['packing'][name]
            # Count occupied positions on an untruncated tape, independently of the greedy implementation.
            stops=[0,150,310,432,522]
            expected=[sum(t<512-reserve for t in range(stops[k],stops[k+1])) for k in range(n)]
            assert row['kept']==expected and row['total']==min(512,reserve+stops[n])
            assert row['total']+row['unused']==512
            checked+=1
    archive_inputs=[ROOT/LAB/name for name in ['compare_weights.py','summarize_v1.py','author-cases-v1.json','study-question-v1.json']]
    pack('weight-reversal',PUBLIC,[*archive_inputs,ROOT/'LICENSE.md',ROOT/'THIRD_PARTY_NOTICES.md'],GUIDE,MANIFEST)
    with ZipFile(PUBLIC) as z, TemporaryDirectory() as tmp:
        parent=Path(tmp).resolve()
        for name in z.namelist():
            f=(parent/name).resolve()
            assert f.is_relative_to(parent)
            f.parent.mkdir(exist_ok=True,parents=True)
            f.write_bytes(z.read(name))
        root=parent/'weight-reversal'
        cmd=[sys.executable,'-B','-S','-X','utf8',str(LAB/'compare_weights.py')]
        def call(*args,success=True):
            proc=subprocess.run([*cmd,*args],cwd=root,capture_output=True,timeout=20)
            if success:
                assert proc.returncode==0,proc.stderr
                return json.loads(proc.stdout)
            assert proc.returncode!=0
            return proc.stderr
        default=call('--census','--output','default.json')
        assert default==read(HERE/'part17-lab115-example.json')==read(root/'default.json')
        assert default['census']['opposite']==read(HERE/'part17-lab115-counts.json')['counts']['opposite_sign']
        saved=(root/'default.json').read_bytes()
        assert b'FileExistsError' in call('--output','default.json',success=False)
        assert saved==(root/'default.json').read_bytes()
        subsets=[]
        for bits,reserve,parent_diff,q_diff in [('00001111',81,'0','1/4'),('00001100',79,'-1/6','0')]:
            r=call('--a','11000000','--b',bits,'--reserved',str(reserve))
            assert r['labels']['parent']==parent_diff and r['labels']['question']==q_diff
            subsets.append(r)
        for args in [('--a','00000000'),('--a','00000000','--b','00000002'),('--reserved','513'),('--reserved','-1')]:
            call(*args,success=False)
    output=dict(script_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),packed_sha256=read(MANIFEST)['sha256'],
                budget_cases=checked,defaults_match=True,variants=subsets,invalid_inputs_rejected=4,
                repeated_output_preserved=True,model_execution=False)
    (HERE/'part17-lab115-offline.json').write_bytes((json.dumps(output,indent=2)+'\n').encode())
    print(checked, 'budget checks')


if __name__=='__main__':
    main()
