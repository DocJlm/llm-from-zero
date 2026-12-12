"""Trace real article links, code targets and authored disclosures in both local builds."""
from collections import Counter
from html import unescape
from importlib import import_module
from pathlib import Path
import re
import subprocess
import sys

from part17_reader_zip import ROOT, HERE, digest, read, write

routes = import_module('context-routes')
entries = import_module('exercise-entries')
catalog = entries.CATALOG


def audit(stage):
    head = read(HERE/'answer-return-build.json')['commit']

    def git(*args):
        return subprocess.check_output(['git', *args], cwd=ROOT)

    assert git('show', head+':docs/.vitepress/theme/data/catalog.json') == catalog.read_bytes()
    names = {}
    for line in git('ls-tree', '-z', '-r', '-t', head, '--', 'labs').split(b'\0'):
        if line:
            meta, path = line.decode('utf8').split('\t', 1)
            names[path] = meta.split()
    paths = read(HERE/'answer-return-routes.json')
    assert not paths['missing'] and all(len(route) == 2 for route in paths['paths'].values())
    data = read(catalog)
    prior = None
    for folder in [stage.parent/'normal', stage/'pages']:
        assert routes.check(folder) == paths
        groups = entries.audit(folder)
        assert not groups['without_panels'] and not groups['literal_backticks']
        if prior is not None:
            assert groups == prior
        prior = groups
    code = []
    for p in data:
        name = p.get('code')
        if not name:
            assert p['kind'] != 'lab' and not p.get('codeLink')
            continue
        mode, kind, oid = names[name]
        assert (mode, kind) in [('040000','tree'), ('100644','blob'), ('100755','blob')]
        link = 'https://github.com/DocJlm/llm-from-zero/'+kind+'/main/'+name
        assert p['codeLink'] == link
        for folder in [stage.parent/'normal', stage/'pages']:
            page = (folder/'zh-cn'/(p['slug']+'.html')).read_text('utf8')
            assert link in {unescape(s) for s in re.findall(r'<a\b[^>]*?\bhref="([^"]+)"',page)}, p['slug']
        code.append([p['id'], p['kind'], name, kind, oid])
    by_kind = Counter(r[1] for r in code)
    assert by_kind['lab'] == sum(p['kind'] == 'lab' for p in data)
    result = dict(commit=head, catalog=digest(catalog), labs=git('rev-parse',head+':labs').decode().strip(),
                  checker=digest(Path(__file__)), paths=digest(HERE/'answer-return-routes.json'),
                  helpers={p.name:digest(p) for p in map(Path,[routes.__file__,entries.__file__])},
                  entries=prior, placements=dict(by_kind), distinct_targets=len(set(r[2] for r in code)), checks=code)
    write(HERE/'answer-return-code.json', result)
    print(result['placements'], len(code), result['distinct_targets'], prior['categories'])


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    audit(Path(sys.argv[1]))
