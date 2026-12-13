"""Run with a dedicated local Vite preview of attention-preview.mjs and the Playwright CLI."""
from importlib import import_module
from pathlib import Path
import json
import re
import subprocess
import sys
import hashlib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REV = '0355489fdf78bbb67967f7a94a19630906e81055'
SLUG = 'zh-cn/papers/attention-all-you-need'
SEARCHES = [
  [
    "图 1 里的三种读法",
    "three-reads"
  ],
  [
    "图 2 最上面的线性层做了什么",
    "output-projection"
  ],
  [
    "表 3 怎样让一个头和八个头公平比较",
    "head-budget"
  ],
  [
    "哪一个能解释参数差",
    "ffn-width"
  ],
  [
    "为什么差了 1.5 分",
    "which-split"
  ],
  [
    "为什么头数还会影响运行时间",
    "cost-and-checks"
  ]
]
ROUTES = [
    ('zh-cn/course/06-transformer/multi-head', '#head-budget'),
    ('zh-cn/course/06-transformer/decoder-block', '#three-reads'),
    ('zh-cn/models/gpt-early', '#three-reads'),
    ('zh-cn/papers/', ''),
]


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def verify(work, kind, port, cli):
    assert kind in ('normal', 'pages')
    build = json.loads((work / (kind + '.json')).read_bytes())
    assert build['revision'] == REV and build['driver'] == digest(HERE/'attention-preview.mjs')
    assert not any(build[k] for k in ('completeSite', 'deployable', 'uploaded'))
    for name, sha in build['hashes'].items():
        assert digest(work / kind / name) == sha
    text = (ROOT / 'docs' / (SLUG+'.md')).read_text('utf8')
    snippet, = re.findall(r'~~~python\n(.*?)\n~~~', text, re.S)
    assert hashlib.sha256(snippet.encode()).hexdigest() == 'ae0dfe38885f09726ad0a14db34100e15339d41cbde552aea4de403746b0ee1c'
    assert subprocess.check_output([sys.executable, '-B', '-c', snippet]).strip() == b'12582912'
    cpu = json.loads(subprocess.check_output([sys.executable, '-B', str(HERE/'attention-budget.py')]))
    config = dict(base=f'http://127.0.0.1:{int(port)}/llm-from-zero/', kind=kind, work=work.as_posix(),
                  searches=SEARCHES, routes=ROUTES, cases=cpu['cases'], snippet=snippet)
    js = HERE/'attention-ui.js'
    runner = work / (kind+'-check.js')
    runner.write_text(js.read_text('utf8').replace('__CONFIG__', json.dumps(config)), 'utf8')
    results = import_module('kimi-sparse').exercise(cli, runner)
    assert results['kind'] == kind and not results['errors'], results
    assert [case['width'] for case in results['observations']] == [320,1280]
    for case in results['observations']:
        width = case['width']
        assert case['picks'] == len(cpu['cases']) == 11
        assert len(case['ranks']) == len(SEARCHES)
        assert len(case['routes']) == len(ROUTES)
        assert digest(work/f'{kind}-{width}.zip') == cpu['labZip']
        case['screens'] = {s:digest(work/f'{kind}-{width}-{s}.png') for s in ('key', 'hidden')}
    report = dict(commit=REV, cpu=cpu, script=digest(js), driver=build['driver'], outputs=build['hashes'],
                  externalMarkdown=len(build['referred']), browser=results, completeSite=False, uploaded=False)
    dest = HERE/f'attention-{kind}.json'
    dest.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf8', newline='\n')
    print(results)


if __name__ == '__main__':
    verify(Path(sys.argv[1]).resolve(), *sys.argv[2:])
