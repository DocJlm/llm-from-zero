"""Visit each article-level details with >=10 direct paragraphs in the normal preview."""
from importlib import import_module
import json
from pathlib import Path
import sys
from urllib.request import urlopen
from lxml import html
from part17_reader_zip import HERE, read, digest, write

SCRIPT = Path(__file__).with_suffix('.js')
OUT = SCRIPT.with_suffix('.json')


def run(cli, work, port):
    root = f'http://127.0.0.1:{port}/llm-from-zero/zh-cn'
    folder = work/'normal'/'zh-cn'
    plan, pages = [], {}
    for p in sorted(folder.rglob('*.html')):
        slug = p.relative_to(folder).as_posix()[:-5]
        tree = html.fromstring(p.read_bytes().decode('utf8'))
        for index, box in enumerate(tree.xpath('//main//h1/../details')):
            n = len(box.xpath('./p'))
            if n >= 10:
                plan.append([slug, index, n])
                if slug not in pages:
                    with urlopen(root+'/'+slug, timeout=40) as resp:
                        assert resp.read() == p.read_bytes()
                    pages[slug] = digest(p)
    assert len(plan) == 61 and len(pages) == 25
    cases, errors = [], []
    for start in range(0, len(plan), 16):
        cfg = dict(root=root, plan=plan[start:start+16])
        js = work/f'long-{start}.js'
        js.write_text(SCRIPT.read_text('utf8').replace('__CONFIG__', json.dumps(cfg)), encoding='utf8')
        data = import_module('kimi-sparse').exercise(cli, js)
        write(js.with_suffix('.json'), data)
        cases.extend(data['cases'])
        errors.extend(data['errors'])
        print(start, len(cases), len(errors), sum(not c['ok'] for c in cases), flush=True)
    assert [[r['slug'], r['index'], r['n']] for r in cases] == plan
    result = dict(checker=digest(SCRIPT), driver=digest(Path(__file__)),
                  commit=read(HERE/'answer-return-build.json')['commit'], port=port, width=390,
                  pages=pages, errors=errors, cases=cases, max_delta=max(c['delta'] for c in cases))
    write(OUT, result)
    assert not errors and all(r['ok'] for r in cases), [r for r in cases if not r['ok']][:3]
    print(len(cases), len(pages), result['max_delta'])


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    run(sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]))
