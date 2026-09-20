"""Verify immutable author/repair identities before integrating two reviewed articles."""
from pathlib import Path
import hashlib
import json
import difflib

ROOT = Path(__file__).resolve().parents[1]
READ = ROOT/'research/reading'
def sha(file): return hashlib.sha256(file.read_bytes()).hexdigest()
freeze = READ/'moe-mtp-repair-freeze.json'
assert sha(freeze) == 'b1a4b41ad505fb87e97c30d26cc1694be827d4d02b0a63108f23d34591011729'
frozen = json.loads(freeze.read_text(encoding='utf8'))
for row in frozen['files']:
    file = ROOT/row['path']
    assert sha(file) == row['sha256'] and file.stat().st_size == row['bytes'], row['path']
original = json.loads((READ/'moe-mtp-lab-freeze.json').read_text(encoding='utf8'))
archive = json.loads((READ/'moe-mtp-repair-before/manifest.json').read_text(encoding='utf8'))
mapping = {row['path']: row['archive'] for row in archive['files']}
for row in original['files']:
    file = ROOT/mapping.get(row['path'], row['path'])
    assert sha(file) == row['sha256'] and file.stat().st_size == row['bytes'], row['path']
for row in archive['files']:
    before = (ROOT/row['archive']).read_text(encoding='utf8')
    after = (ROOT/row['path']).read_text(encoding='utf8')
    if before != after:
        print(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile=row['archive'],tofile=row['path'])))
report = {'repair_files_checked':len(frozen['files']),'original_files_checked_using_archive':len(original['files']), 'rows':[]}
identities = {
 'mixture-of-experts':'e570a2dd436b4b920e96697837f705b5fb61f927c7af62d9b1e1acd327ca98cf',
 'multi-token-prediction':'40ed0d907e5bc8d8782bbace971891671e856955f4d7210b3f111503ab48cee6',
}
for name, digest in identities.items():
    source = READ/f'moe-mtp-drafts/{name}.md'
    target = ROOT/f'docs/zh-cn/course/09-modern-architectures/{name}.md'
    assert sha(source) == digest
    assert not target.exists()
for name, digest in identities.items():
    source = READ/f'moe-mtp-drafts/{name}.md'
    target = ROOT/f'docs/zh-cn/course/09-modern-architectures/{name}.md'
    text = source.read_text(encoding='utf8')
    if name == 'mixture-of-experts':
        old = '这来自 softmax 导数：对 $P_e$ 先得到 $\\alpha E f_e/S$'
        new = '这来自 softmax 导数：先对第 $s$ 行的概率 $p_{s,e}$ 求导，得到 $\\alpha E f_e/S$'
        assert text.count(old) == 1
        text = text.replace(old,new)
        old = '容量常由本地路由组的有效 token 数 $S$、专家数 $E$ 和容量因子 $c$ 决定：先考虑 $cS/E$，再按实现规定取整、设最小值或上限。不是所有程序都向上取整，也不能拿全局训练 batch 的 token 数去算一个小路由组的容量。'
        new = '容量常从本地路由组大小 $S$、专家数 $E$ 和容量因子 $c$ 算起：先考虑 $cS/E$，再按实现规定取整、设最小值或上限。这里还要核对 $S$ 怎样计数。Lab49先取出有效行；Switch的这份固定实现则用张量的物理 `group_size` 构造容量，之后才处理无效位置，因此有padding时，它不一定等于有效token数。不是所有程序都向上取整，也不能拿全局训练batch的token数去算一个小路由组的容量。[容量构造源码](https://github.com/tensorflow/mesh/blob/e6798a2610a2c2f4c4cd236d8214422cb1ecc00a/mesh_tensorflow/transformer/moe.py#L380)'
        assert text.count(old) == 1
        text = text.replace(old,new)
    with target.open('x',encoding='utf8',newline='\n') as f: f.write(text)
    report['rows'].append({'source':source.relative_to(ROOT).as_posix(),'source_sha256':digest,'target':target.relative_to(ROOT).as_posix(),'initial_target_sha256':sha(target)})
with (READ/'moe-mtp-integration-sources.json').open('x',encoding='utf8') as f:json.dump(report,f,ensure_ascii=False,indent=2)
print(json.dumps(report,ensure_ascii=False,indent=2))
