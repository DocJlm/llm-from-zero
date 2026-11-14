"""Run the four seat-map controls against every row of the independent CPU report."""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CLI = sys.argv[1]
expected = json.loads((ROOT/'labs/167-seat-map-packing/reference.json').read_bytes())['rows']
javascript = (HERE/'controls.js').read_text('utf8')
result = subprocess.run(['node',CLI,'-s=pixtralpages','run-code',javascript],
                        cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
raw = result.stdout.decode('utf8',errors='replace')
scratch = ROOT/'.references/pixtral-pages-v1'
(scratch/'controls-cli.log').write_bytes(raw.encode())
if result.returncode or '### Result\n' not in raw or '### Error' in raw:
    raise SystemExit(raw[:2300])
report,_ = json.JSONDecoder().raw_decode(raw.split('### Result\n',1)[1].lstrip())
assert not report['errors'] and len(report['samples'])==len(expected)==24
for sample,row in zip(report['samples'],expected):
    first,second = row['order']
    assert (sample['order'],sample['window'],sample['occupied'],sample['extra']) == (row['order'],row['window'],row['repaint_B'],row['first_error'])
    assert sample['captions']==[f"图 {n} · {2 if n=='A' else 4} 行" for n in row['order']]
    grid = {'A':[2,2], 'B':[0]*4 if row['repaint_B'] else [1,0,1,2]}
    expected_labels=[f"图 {n}，每行空位数依次为 "+'、'.join(map(str,grid[n])) for n in (first,second)]
    assert sample['alt']==expected_labels
    assert sample['openSeats']==[sum(grid[n]) for n in (first,second)]
    text = ['窗口够用' if row['fits'] else '窗口不足',f"输入 28，预留 4，合计 32。当前窗口 {row['window']}。"]
    if row['fits']:
        turns=row['turns']
        text.extend([f"第一轮回答 {turns['first_reply']}，参考值 {turns['reference'][0]}。",
                     f"第二轮用自己的历史得到 {turns['second_from_own']}，用参考历史得到 {turns['second_from_reference']}。",
                     f"A 分图平均 {row['A_masked']}，混合两图平均 {row['A_unmasked']}。"])
    assert sample['readout']==text, (row,sample['readout'],text)
(HERE/'controls.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
print('Verified all 24 seat-map states from the local site.')
