"""Search a local production subset with the competing score and two dotted names."""
from importlib import import_module
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REV = '961e589a230b11c8aa5c14732e3e8509c1065132'
CASES = [
    ('为什么差了 1.5 分', 'papers/attention-all-you-need', 'which-split'),
    ('为什么差了 0.1 分', 'papers/gpt62-system-cards', '重算出来为什么差了-0-1-分'),
    ('两份 1.5B 的差额', 'models/deepseek-r1', 'one-extra-matrix'),
    ('差一道题，为什么报告仍显示 0.8？', 'labs/practice-audit', 'one-short')
]


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def run(work, kind, port, cli):
    assert kind in ('normal', 'pages')
    info = json.loads((work / (kind+'.json')).read_bytes())
    assert info['revision'] == REV and info['driver'] == sha(HERE/'attention-preview.mjs')
    assert not any(info[k] for k in ('completeSite', 'deployable', 'uploaded'))
    assert sum(path.endswith('.html') for path in info['hashes']) == 8
    for path, value in info['hashes'].items():
        assert sha(work/kind/path) == value
    params = dict(kind=kind,base=f'http://127.0.0.1:{int(port)}/llm-from-zero/zh-cn/',cases=CASES)
    script = HERE/'attention-decimal.js'
    runner = work / (kind+'-decimals.js')
    runner.write_text(script.read_text('utf8').replace('__CONFIG__',json.dumps(params)),encoding='utf8')
    result = import_module('kimi-sparse').exercise(cli, runner)
    assert result['kind'] == kind and not result['errors'], result
    assert len(result['observations']) == 2 * len(CASES)
    print(result)
    return dict(build=info,script=sha(script),results=result)


if __name__ == '__main__':
    report = run(Path(sys.argv[1]).resolve(),*sys.argv[2:])
    dest = HERE/('attention-decimal-'+sys.argv[2]+'.json')
    dest.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
