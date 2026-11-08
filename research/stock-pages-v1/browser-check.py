"""Exercise local production pages in an existing isolated Playwright CLI session."""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
label, cli = sys.argv[1:]
assert label in ('browser', 'controls')
code = (HERE / ('check-' + label + '.js')).read_text('utf8')
result = subprocess.run(['node', cli, '-s=stockpages', 'run-code', code], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
log = result.stdout.decode('utf8', errors='replace')
(ROOT/'.references/stock-pages-v1'/(label+'-cli.log')).write_bytes(log.encode())
if result.returncode or '### Error' in log or '### Result\n' not in log:
    print(log[:3000])
    raise SystemExit(result.returncode or 1)
data, _ = json.JSONDecoder().raw_decode(log.split('### Result\n',1)[1].lstrip())
if label == 'controls':
    source = json.loads((ROOT / 'docs/.vitepress/theme/data/stock-infilling.json').read_bytes())
    expected = {(r['model'], r['format'], r['event']): r for r in source['sample']}
    assert len(data['cases']) == len(expected) == 48
    for ui in data['cases']:
        train, order, action = ui['train'], ui['order'], ui['action']
        row = expected.pop((train, order, action))
        card = source['cards'][action]
        group = next(r for r in source['test'][train] if r['format'] == order)
        assert ui['source'] == card['prefix'] + '？' + card['suffix']
        assert ui['history'] == card['histories'][order][-2:]
        assert ui['symbols'] == [row['first'], row['target']]
        output = ui['output']
        assert f"{group['first_symbol_correct']} 份首符号正确" in output
        if order == 'ar':
            assert '普通续写只核首个预测' in output
        else:
            assert ('已生成结束符' if row['ended'] else '四步内未生成结束符') in output
            assert ('检查全部通过' if row['behavior'] else '检查未全部通过') in output
            assert json.dumps(''.join(row['span']), ensure_ascii=False) in output
            assert f"{group['behavior_and_ended']} 份按时结束且行为正确" in output
    assert not expected
(HERE/(label+'.json')).write_bytes((json.dumps(data, ensure_ascii=False, indent=2)+'\n').encode())
print({k:len(v) if isinstance(v,list) else v for k,v in data.items()})
