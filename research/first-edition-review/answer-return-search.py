"""Open the three tested course and lab sections from the local search box via Enter."""
from importlib import import_module
import json
from pathlib import Path
import sys
from part17_reader_zip import HERE, read, write, digest


def visit(cli, work, mode, port):
    cfg = read(HERE/'answer-return-search-cases.json')['targets'][-3:]
    prefix = '/llm-from-zero/zh-cn/'
    folder = work/('search-'+mode)
    folder.mkdir(exist_ok=True)
    addr = f'http://127.0.0.1:{port}'+prefix
    checks = [[r['query'], r['target'].removeprefix(prefix)] for r in cfg]
    options = dict(root=addr, checks=checks, work=folder.as_posix())
    template = HERE/'han-titles.js'
    script = folder/'read.js'
    script.write_text(template.read_text('utf8').replace('__CONFIG__',json.dumps(options)),encoding='utf8')
    data = import_module('kimi-sparse').exercise(cli,script)
    assert not data['errors'] and len(data['cases']) == 9
    assert all(c['visible'] and c['focused'] and c['page'] == c['width'] for c in data['cases']), data['cases']
    shots = {str(w):digest(folder/f'search-{w}.png') for w in (320,390,1280)}
    data.update(screens=shots,port=port,checker=digest(template),driver=digest(Path(__file__)),
                commit=read(HERE/'answer-return-build.json')['commit'])
    write(HERE/f'answer-return-dialog-{mode}.json',data)
    print(mode, len(data['cases']), shots,flush=True)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    for mode, port in zip(['normal','pages'], sys.argv[3:], strict=True):
        visit(sys.argv[1], Path(sys.argv[2]), mode, int(port))
