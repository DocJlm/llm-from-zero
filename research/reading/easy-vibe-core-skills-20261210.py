"""Verify localized passage identities and the scope of the Markdown structure comparison."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import json
import sys

from easy_vibe_backend_map import INDEX, MANIFEST, ROOT

passages = import_module('easy-vibe-stage3-controls-20261210')
structure = import_module('easy-vibe-spec-variants-20261210').structure
FILE = Path(__file__)
EXPECTED_TOPICS = {'agent-teams','basics','mobile-development','skills','superpowers','workflow'}


def layout(lines):
    info = structure(lines)
    return [level for _,level in info['headings']], [lang for _,_,lang in info['fences']]


def verify():
    ledger = FILE.with_suffix('.jsonl')
    notes = [json.loads(line) for line in ledger.read_text('utf8').splitlines()]
    assert len(notes)==len({r['path'] for r in notes})==54
    topics = {}
    for r in notes:
        assert r['repository']==MANIFEST['repository'] and r['commit']==MANIFEST['commit']
        assert r['status']=='duplicate' and r['type']=='localized_translation'
        assert r['bytes']==INDEX[r['path']]['bytes'] and r['blob_sha']==INDEX[r['path']]['blob_sha']
        assert INDEX[r['canonical_path']]['blob_sha']==r['canonical_blob_sha']
        cn=passages.checked_text(r['canonical_path'])
        translated=passages.checked_text(r['path'])
        assert passages.selected_digest(cn,r['canonical_selected'])==r['canonical_selected_sha256']
        assert passages.selected_digest(translated,r['reviewed_nonempty'])==r['selected_sha256']
        assert set(r['observation_lines'])<=set(r['reviewed_nonempty']) and r['observation']
        note,line=r['canonical_reading'].rsplit('#L',1)
        earlier=json.loads((ROOT/note).read_text('utf-8-sig').splitlines()[int(line)-1])
        assert earlier['path']==r['canonical_path'] and earlier['commit']==r['commit'] and earlier['status']=='full_text_read'
        lang = r['path'].split('/')[1]
        topic = r['path'].split('/')[-2]
        assert r['path'].replace('/'+lang+'/', '/zh-cn/',1)==r['canonical_path']
        heads,fences = layout(cn)
        other,labels = layout(translated)
        changes = Counter((a,b) for a,b in zip(fences,labels,strict=True) if a!=b)
        assert set(changes)<= {('','text')}
        if heads!=other:
            assert len(heads)-len(other)==1
            if (topic,lang)==('agent-teams','vi-vn'):
                assert cn[2516].startswith('### ') and translated[2522].startswith('**')
                exceptional = (2517,2523)
            else:
                assert (topic,lang)==('skills','ja-jp')
                assert cn[488].startswith('### ') and translated[488].startswith('|')
                exceptional = (489,489)
            assert exceptional[0] in r['canonical_selected'] and exceptional[1] in r['reviewed_nonempty']
            headings=structure(cn)['headings']
            assert [level for n,level in headings if n!=exceptional[0]]==other
        entry=topics.setdefault(topic,dict(canonical=r['canonical_path'],canonical_lines=len(cn),
                                         canonical_headings=len(heads),editions={}))
        entry['editions'][lang]=dict(lines=len(translated),selected=len(r['reviewed_nonempty']),headings=len(other),
                                     fences=len(fences),plain_to_text=changes['','text'])
    assert set(topics)==EXPECTED_TOPICS and all(len(v['editions'])==9 for v in topics.values())
    probe=FILE.with_name('easy-vibe-workflow-storage-20261210.json')
    storage=json.loads(probe.read_bytes())
    assert storage['js_sha256']==sha256(probe.with_suffix('.js').read_bytes()).hexdigest()
    assert storage['driver_sha256']==sha256(probe.with_suffix('.py').read_bytes()).hexdigest()
    assert storage['events']['after_reload']['page']=='7' and storage['events']['new_tab']['page'] is None
    assert storage['events']['parent_after_edit']['edition']==storage['events']['child_after_edit']['edition']=='second'
    return dict(upstream=MANIFEST['commit'],notes_sha256=sha256(ledger.read_bytes()).hexdigest(),
                storage_sha256=sha256(probe.read_bytes()).hexdigest(),topics=topics,
                scope='逐页所读行及观察见台账。标题与围栏数及标签变化来自固定快照的机器比较。')


if __name__=='__main__':
    assert __debug__
    report=verify()
    out=FILE.with_suffix('.json')
    if sys.argv[1:]==['--write']:
        out.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    else:
        assert not sys.argv[1:] and json.loads(out.read_bytes())==report
    print({t:sum(r['selected'] for r in v['editions'].values()) for t,v in report['topics'].items()})
