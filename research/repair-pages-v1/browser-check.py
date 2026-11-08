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
result = subprocess.run(['node', cli, '-s=repairpages', 'run-code', code], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
log = result.stdout.decode('utf8', errors='replace')
(ROOT/'.references/repair-pages-v1'/(label+'-cli.log')).write_bytes(log.encode())
if result.returncode or '### Error' in log or '### Result\n' not in log:
    print(log[:3000])
    raise SystemExit(result.returncode or 1)
data, _ = json.JSONDecoder().raw_decode(log.split('### Result\n',1)[1].lstrip())
if label == 'controls':
    lab = ROOT/'labs/165-repair-submissions'
    reference = json.loads((lab/'reference.json').read_bytes())
    rows = {r['issue']: r for r in reference['rows']}
    assert len(data['cases']) == len(rows)*len(reference['counts']) == 24
    assert len({(x['issue'],x['rule']) for x in data['cases']}) == 24
    for item in data['cases']:
        row = rows[item['issue']]
        rule = item['rule']
        observed = [1] if rule=='first_resolved' else ([1,2,3] if rule=='any_of_three' else row['consumed'])
        assert '本规则查看第 '+'、'.join(map(str,observed))+' 次。' in item['text']
        assert f"六题中有 {reference['counts'][rule]} 题计为成功" in item['text']
        if rule in ('first_resolved','delivered_resolved'):
            submit = row['submitted'] if rule=='delivered_resolved' else (1 if row['attempts'][0]['nonempty'] else None)
            expect = '没有非空补丁可交' if submit is None else f"交付第 {submit} 份，"+('全部测试通过' if row[rule] else '有测试未通过')
        else:
            passes = [str(x['number']) for x in row['attempts'] if x['number'] in observed and x['resolved']]
            expect = '通过全部测试的候选编号：'+'、'.join(passes) if passes else '所比较的候选均未修好'
        assert item['headline'] == expect, (item,expect)
    assert len(data['attempts'])==18 and len({(x['issue'],x['number']) for x in data['attempts']})==18
    actions={'finish':'宣布结束','edit':'继续编辑','inspect':'检查文件'}
    for view in data['attempts']:
        row = rows[view['issue']]['attempts'][view['number']-1]
        assert view['summary']==f"第 {row['number']} 次 · {actions[row['action']]} · "+('有改动' if row['nonempty'] else '空补丁')
        assert view['diff'] == row['diff'].rstrip()
        assert len(view['tests'])==len(row['tests'])==4
        for ui,test in zip(view['tests'],row['tests']):
            assert ui['values']==[test['inputs'],test['actual'],test['expected']]
            assert ('原有用例' if test['suite']=='visible' else '边界用例') in ui['label']
            assert ('通过' if test['pass'] else '失败') in ui['label']
(HERE/(label+'.json')).write_bytes((json.dumps(data, ensure_ascii=False, indent=2)+'\n').encode())
print({k:len(v) if isinstance(v,list) else v for k,v in data.items()})
