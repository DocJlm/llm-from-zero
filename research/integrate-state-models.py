"""Integrate reviewed 909/910 drafts without rewriting frozen author records."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
READ = ROOT/'research/reading'
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def verify(entries, mapping=None):
    mapping = mapping or {}
    for row in entries:
        file = ROOT/mapping.get(row['path'],row['path'])
        assert sha(file)==row['sha256'], row['path']
        if 'bytes' in row: assert file.stat().st_size==row['bytes'],row['path']
    return len(entries)

checked = {}
repair=json.loads((READ/'linear-state-repair-freeze.json').read_text(encoding='utf-8'))
assert sha(READ/'linear-state-repair-freeze.json')=='8c2cf8a4fa08107442f878a0b7bcf915d36e34145f0d128f1b871d13beb17422'
checked['lab50_repair']=verify(repair['files'])
original=json.loads((READ/'linear-state-lab-freeze.json').read_text(encoding='utf-8'))
before=json.loads((READ/'linear-state-repair-before.json').read_text(encoding='utf-8'))
mapping={row['original']['path']:row['archived']['path'] for row in before['files']}
checked['lab50_original_using_archive']=verify(original['files'],mapping)
checked['lab50_read_only_sources']=verify(original['read_only_source_identities'])
independent=json.loads((READ/'linear-state-independent-freeze.json').read_text(encoding='utf-8'))
checked['lab50_independent']=verify(independent['files'])
original51=json.loads((READ/'selective-state-drafts/lab51-freeze.json').read_text(encoding='utf-8'))
before51=json.loads((READ/'selective-state-repair-before/archive.json').read_text(encoding='utf-8'))
checked['lab51_original_using_archive']=verify(original51['files'],{r['original']:r['archive'] for r in before51})

rows=[]
for name, folder, expected in (
    ('linear-attention-and-state','linear-state-drafts','402afbb02378569d6457d34a7d6d522d66f32394766c758acd161e754d5c5135'),
    ('selective-state-spaces','selective-state-drafts','ca72a4ad0e1e4e313591f03cb7b952e61744195d91275343fa4fe260a5b795a8'),
):
    source=READ/f'{folder}/{name}.md'
    target=ROOT/f'docs/zh-cn/course/09-modern-architectures/{name}.md'
    assert sha(source)==expected
    assert not target.exists()
    content=source.read_text(encoding='utf-8')
    if name=='linear-attention-and-state':
        old='Lab50的检查点同时绑定固定输入、映射、精度、$\\varepsilon$、状态形状和代码身份，避免把一种计算的状态接到另一种计算中。'
        new='Lab50还会保存固定输入文件、特征映射、精度和 $\\varepsilon$ 等配置身份，加载时逐项对照，再核状态形状和文档位置。标准入口从这份固定输入建立张量；保存函数本身不检查调用者此前有没有改过张量。状态是否与前缀计算一致，由独立验证器重新算一遍确认。'
        assert content.count(old)==1
        content=content.replace(old,new)
        marker='这解释了原论文算法1为什么前向累计一次、反向累计一次。'
        assert content.count(marker)==1
        # Name both paths through a vector divided by a scalar.
        supplement=r'''真正的输出还有一次除法。暂时省略位置下标，记向量分子为 $n=q^TS$、标量分母为 $d=q^Tz+\varepsilon$，则 $o=n/d$。若后续传回向量梯度 $g=\partial L/\partial o$，除法把它分成两条支路：

$$
\frac{\partial L}{\partial n}=\frac{g}{d},
\qquad
\frac{\partial L}{\partial d}=-\frac{g\cdot n}{d^2}.
$$

第二条支路还要传回查询 $q$ 和累计键 $z$。例如只有一个值 $v$ 且 $\varepsilon=0$ 时，输出 $(q^Tk)v/(q^Tk)=v$ 不随查询改变；分子支路和分母支路对查询的影响正好抵消。若只算分子，就会错过这个抵消。

'''
        content=content.replace(marker,supplement+marker)
    else:
        content, count = re.subn(r'(?<![\\A-Za-z])q?quad\b',lambda match:'\\'+match.group(),content)
        assert count==11,count
    with target.open('x',encoding='utf-8',newline='\n') as f:f.write(content)
    rows.append({'source':source.relative_to(ROOT).as_posix(),'source_sha256':expected,
                 'target':target.relative_to(ROOT).as_posix(),'initial_target_sha256':sha(target)})
result={'scope':'Root full draft/code review, independent numerical review, and targeted checkpoint fixes completed; website acceptance pending.',
        'identities_checked':checked,'rows':rows}
with (READ/'state-models-integration-sources.json').open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
print(json.dumps(result,ensure_ascii=False,indent=2))
