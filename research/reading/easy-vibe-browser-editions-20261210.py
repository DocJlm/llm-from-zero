"""Validate the two complete alternate readings and their localized passage mappings."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import sys

from easy_vibe_backend_map import INDEX, MANIFEST, ROOT

FILE = Path(__file__)
passages = import_module('easy-vibe-stage3-controls-20261210')
structure = import_module('easy-vibe-spec-variants-20261210').structure


def shape(lines):
    syntax = structure(lines)
    return [level for _, level in syntax['headings']], [lang for _, _, lang in syntax['fences']]


def verify():
    ledger = FILE.with_suffix('.jsonl')
    entries = [json.loads(line) for line in ledger.read_text('utf8').splitlines()]
    assert len(entries) == len({r['path'] for r in entries}) == 18
    states = Counter(r['status'] for r in entries)
    assert states == {'full_text_read':2, 'duplicate':16}
    topics = {}
    for row in entries:
        p = row['path']
        assert row['commit'] == MANIFEST['commit'] and row['repository'] == MANIFEST['repository']
        assert (row['bytes'],row['blob_sha']) == (INDEX[p]['bytes'],INDEX[p]['blob_sha'])
        texts = passages.checked_text(p)
        heads, fences = shape(texts)
        topic = p.split('/')[-2]
        ref, line = row['canonical_reading'].rsplit('#L',1)
        prev = json.loads((ROOT/ref).read_text('utf-8-sig').splitlines()[int(line)-1])
        assert prev['status']=='full_text_read' and prev['commit']==row['commit']
        if row['status'] == 'full_text_read':
            assert '/en/' in p and prev['path']==p.replace('/en/', '/zh-cn/', 1)
            assert [n for a,b in row['covered_ranges'] for n in range(a,b+1)] == list(range(1,len(texts)+1))
            assert row['technical_caveats'] and row['knowledge_points'] and row['writing_observations']
            topics[topic] = dict(english=p, english_lines=len(texts), heading_count=len(heads),
                                 fence_count=len(fences), translations={})
            continue
        canonical = row['canonical_path']
        assert canonical == prev['path'] == topics[topic]['english']
        assert row['canonical_blob_sha'] == INDEX[canonical]['blob_sha']
        baseline = passages.checked_text(canonical)
        assert shape(baseline) == (heads, fences)
        nums = row['reviewed_nonempty']
        assert passages.selected_digest(texts,nums)==row['selected_sha256']
        assert passages.selected_digest(baseline,row['canonical_selected'])==row['canonical_selected_sha256']
        lang = p.split('/')[1]
        assert p.replace('/'+lang+'/', '/en/',1)==canonical and row['observation']
        topics[topic]['translations'][lang] = dict(physical=len(texts), selected=len(nums))
    for topic in topics.values():
        assert set(topic['translations'])=={'ar-sa','de-de','es-es','fr-fr','ja-jp','ko-kr','vi-vn','zh-tw'}
    assert sorted(t['english_lines'] for t in topics.values())==[503,681]
    manifest = json.loads((ROOT/'research/manifests/browser-editions-20261210.json').read_bytes())
    for item in manifest['files']:
        data = (ROOT/manifest['cache']/(item['key']+'.html')).read_bytes()
        assert len(data)==item['bytes'] and sha256(data).hexdigest()==item['sha256']
    evidence = {}
    for kind in ('message','offline'):
        report = FILE.with_name('cross-platform-'+kind+'-20261210.json')
        capture = json.loads(report.read_bytes())
        for name,expected in capture['scripts'].items():
            assert sha256(report.with_name(name).read_bytes()).hexdigest()==expected
        evidence[kind] = sha256(report.read_bytes()).hexdigest()
    return dict(upstream=MANIFEST['commit'], notes=sha256(ledger.read_bytes()).hexdigest(),
                counts=states, topics=topics, evidence=evidence)


if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([], ['--write'])
    checked = verify()
    out = FILE.with_suffix('.json')
    if sys.argv[1:]:
        out.write_bytes((json.dumps(checked,ensure_ascii=False,indent=2)+'\n').encode())
    else:
        assert json.loads(out.read_bytes()) == checked
    print(checked['counts'], {k:v['english_lines'] for k,v in checked['topics'].items()})
