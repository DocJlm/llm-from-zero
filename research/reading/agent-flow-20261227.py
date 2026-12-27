"""Recheck the two frozen workflow documents. No imports into a workflow engine."""
from collections import Counter
from hashlib import sha1, sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import json
import sys

import yaml

HERE = Path(__file__).resolve()
MANIFESTS = HERE.parents[1] / 'manifests'


def refs(tree):
    if isinstance(tree, dict):
        if 'ref_node' in tree:
            yield tree['ref_node'], tree['path']
        for value in tree.values():
            yield from refs(value)
    elif isinstance(tree, list):
        for child in tree:
            yield from refs(child)


def values(entries):
    result = {entry['name']: entry['input']['value'] for entry in entries}
    assert len(result) == len(entries)
    return result


def run(data):
    row = json.loads(HERE.with_suffix('.jsonl').read_bytes())
    old = json.loads((HERE.parent / 'datawhale-supplements-20261227.jsonl').read_bytes().splitlines()[5])
    manifest = json.loads((MANIFESTS / 'datawhalechina--hello-agents.json').read_bytes())
    assert old['status'] == 'partial' and row['status'] == 'full_text_read'
    assert all(old[k] == row[k] for k in ('repository', 'commit', 'path', 'blob_sha', 'bytes', 'sha256'))
    assert all(row[k] == manifest[k] for k in ('repository', 'commit'))
    source, = [f for f in manifest['files'] if f['path'] == row['path']]
    assert len(data) == source['bytes'] == row['bytes']
    assert sha1(f'blob {len(data)}\0'.encode() + data).hexdigest() == row['blob_sha'] == source['blob_sha']
    assert sha256(data).hexdigest() == row['sha256']
    with ZipFile(BytesIO(data)) as z:
        assert len(z.infolist()) == 2
        raw = [z.read(k) for k in z.infolist()]
        members = {k.filename: dict(sha256=sha256(v).hexdigest(), lines=len(v.decode().splitlines()))
                   for k, v in zip(z.infolist(), raw)}
    assert [v['lines'] for v in members.values()] == [11, 1471]
    meta, flow = map(yaml.safe_load, raw)
    assert meta['main']['name'] == flow['name'] and not meta['sub']
    nodes = flow['nodes']
    start, end, model, papers, projects, *feeds = nodes
    tools = [papers, projects, *feeds]
    assert len(feeds) == 4 and len({n['id'] for n in nodes}) == 9
    edges = {(start['id'], n['id']) for n in tools} | {(n['id'], model['id']) for n in tools}
    edges.add((model['id'], end['id']))
    assert len(flow['edges']) == 13 and edges == {(e['source_node'], e['target_node']) for e in flow['edges']}
    assert 'USER_INPUT' in start['parameters']['node_outputs']
    args = [values(n['parameters']['node_inputs']) for n in tools]
    assert args[:2] == [dict(count=5, search_query='AI', sort_by=2), dict(q='AI', per_page=10, sort='updated')]
    assert all(set(a) == {'rss_url'} and isinstance(a['rss_url'], str) for a in args[2:])
    assert len({a['rss_url'] for a in args[2:]}) == 4
    expected = [(n['id'], 'articles') for n in feeds] + [(n['id'], 'items') for n in (papers, projects)]
    assert Counter(refs(model)) == Counter(expected)
    assert Counter(refs(flow)) == Counter(expected + [(model['id'], 'output')])
    assert list(refs(end)) == [(model['id'], 'output')]
    shape = import_module('datawhale-supplements-20261227').shape
    index = {n['id']: n['parameters']['node_outputs'] for n in tools}
    bindings = {}
    for entry in model['parameters']['node_inputs']:
        val = entry['input']['value']
        declared = index[val['ref_node']][val['path']]
        assert shape(entry['input']) == shape(declared)
        props = declared['items']['properties']
        bindings[entry['name']] = dict(source=val['ref_node'], path=val['path'], fields=len(props))
        if entry['name'] == 'GitHub':
            assert [len(props[name]['properties']) for name in ('license', 'owner')] == [5, 18]
    assert sorted(b['fields'] for b in bindings.values()) == [3, 3, 3, 3, 7, 80]
    options = values(model['parameters']['llmParam'])
    assert options['spCurrentTime'] is False and options['enableChatHistory'] is False
    assert options['chatHistoryRound'] == '3'
    missing = {k: sorted(set(index[n['id']]) - {'items'}) for k, n in (('arxiv', papers), ('GitHub', projects))}
    return dict(archive_sha256=row['sha256'], members=members, edges=len(edges),
                start_edges=sum(s == start['id'] for s, t in edges),
                explicit_refs=sum(1 for _ in refs(flow)),
                refs_to_start=sum(s == start['id'] for s, path in refs(flow)),
                model_inputs=bindings, outputs_not_bound=missing, plugin_runs=0, model_runs=0)


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Use python without -O and supply the fixed archive path or - for stdin')
    actual = run(sys.stdin.buffer.read() if sys.argv[1] == '-' else Path(sys.argv[1]).read_bytes())
    assert actual == json.loads((MANIFESTS / (HERE.stem + '.json')).read_bytes())
    print(json.dumps(actual, ensure_ascii=False, indent=2))
