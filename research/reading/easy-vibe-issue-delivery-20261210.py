"""Compare the course's dependency table with a frozen GitHub snapshot and source tests."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from itertools import permutations
import json
from pathlib import Path
import re
import subprocess
import sys
from easy_vibe_backend_map import INDEX, MANIFEST, ROOT

passages = import_module('easy-vibe-stage3-controls-20261210')
FILE = Path(__file__)
REV = 'd1c83bee5bddcea08f2194304413fac6b2b81f1a'
CHECKOUT = ROOT/'.references/relationship-compass-macos-d1c83be'
API = ROOT/'.references/relationship-evidence-20261210'
TESTS = 'Tests/RelationshipCompassTests/RelationshipStoreTests.swift'
STORE = 'Sources/RelationshipCompass/RelationshipStore.swift'
SPEC = 'specs/relationship-compass-mvp.md'


def dependencies(lines):
    edges = {}
    for line in lines:
        if line.startswith('|') and re.search(r'\bP[012]\b',line):
            number = re.search(r'/issues/([2-6])\)',line)
            if number:
                # Both layouts put dependencies after the deliverable. Chinese adds a status column.
                cells = line.strip('|').split('|')
                assert len(cells) in (4,5)
                deps = [int(s) for s in re.findall(r'#(\d+)',cells[3])]
                num = int(number[1])
                assert num not in edges
                edges[num] = deps
    assert len(edges)==5
    return edges


def reading():
    ledger = FILE.with_suffix('.jsonl')
    notes = [json.loads(s) for s in ledger.read_text('utf8').splitlines()]
    assert len(notes)==len({r['path'] for r in notes})==8
    details = {}
    for r in notes:
        assert r['repository']==MANIFEST['repository'] and r['commit']==MANIFEST['commit']
        assert r['status']=='duplicate' and r['type']=='abridged_translation'
        assert INDEX[r['path']]['blob_sha']==r['blob_sha'] and r['bytes']==INDEX[r['path']]['bytes']
        target=passages.checked_text(r['path'])
        cn=passages.checked_text(r['canonical_path'])
        assert INDEX[r['canonical_path']]['blob_sha']==r['canonical_blob_sha'] and len(cn)==781
        assert passages.selected_digest(target,r['reviewed_nonempty'])==r['selected_sha256']
        assert passages.selected_digest(cn,r['canonical_selected'])==r['canonical_selected_sha256']
        assert set(r['observation_lines'])<=set(r['reviewed_nonempty']) and r['observation']
        reference,offset=r['canonical_reading'].rsplit('#L',1)
        source=json.loads((ROOT/reference).read_text('utf-8-sig').splitlines()[int(offset)-1])
        assert source['path']==r['canonical_path'] and source['status']=='full_text_read'
        assert dependencies(target)==dependencies(cn)
        lang=r['path'].split('/')[1]
        if lang=='en':
            assert r['reviewed_nonempty']==[i for i,s in enumerate(target,1) if s.strip()]
            assert [i for a,b in r['covered_ranges'] for i in range(a,b+1)]==list(range(1,len(target)+1))
        else:
            assert len(r['reviewed_nonempty'])==14
        details[lang]=dict(lines=len(target),read_nonempty=len(r['reviewed_nonempty']))
    return details,dependencies(cn)


def git(*args):
    return subprocess.check_output(['git','-C',str(CHECKOUT),*args])


def inspect_case(edges):
    history=git('rev-list','--reverse',REV).decode().splitlines()
    paths=[SPEC,STORE,TESTS,'Package.swift','scripts/package-app.sh','Sources/RelationshipCompass/RelationshipCompassApp.swift']
    raw={p:git('show',REV+':'+p).decode() for p in paths}
    declarations=[{'line':n,'test':match[1]} for n,line in enumerate(raw[TESTS].splitlines(),1)
                  if (match:=re.search(r'@Test\("([^"]+)"\)',line))]
    assert len(declarations)==13
    stories=re.findall(r'^\d+\. As a ',raw[SPEC],re.M)
    assert len(stories)==24 and len(history)==9
    observations = {}
    evidence_hashes = {}
    def api(name):
        data=(API/(name+'.json')).read_bytes()
        evidence_hashes[name]=sha256(data).hexdigest()
        return json.loads(data)
    for i in range(1,7):
        issue=api('issue-'+str(i))
        comments=api('comments-'+str(i))
        assert issue['number']==i and issue['state']=='closed' and len(comments)==1
        comment=comments[0]
        short=re.findall(r'\b[0-9a-f]{7}\b',comment['body'])
        assert all(any(commit.startswith(s) for commit in history) for s in short)
        parents=[r['number'] for r in api('depends-'+str(i))] if i!=1 else []
        if i!=1:
            assert parents==edges[i]
        observations[str(i)]=dict(closed_at=issue['closed_at'],labels=sorted(r['name'] for r in issue['labels']),
                                  title=issue['title'],blocked_by=parents,comment=comment['html_url'],commits=short)
    orders=[order for order in permutations(edges) if all(order.index(parent)<order.index(i)
            for i,parents in edges.items() for parent in parents)]
    assert len(orders)==3
    return dict(case_commit=REV,history=history,file_blobs={p:git('rev-parse',REV+':'+p).decode().strip() for p in paths},
                issue_snapshot=observations,valid_orders=orders,stories=len(stories),test_declarations=declarations,
                check_runs=api('checks')['total_count'],repo_license_field=api('repository')['license'],
                response_sha256=evidence_hashes)


if __name__=='__main__':
    assert __debug__
    details,edges=reading()
    result=dict(ledger_sha256=sha256(FILE.with_suffix('.jsonl').read_bytes()).hexdigest(),editions=details,
                **inspect_case(edges),scope='固定源码及 2026-12-10 的 Issue、评论和原生依赖快照。测试结果系作者报告。只从源码核查声明、断言和读写分支。')
    content=(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode()
    out=FILE.with_suffix('.json')
    if sys.argv[1:]==['--write']:
        out.write_bytes(content)
    else:
        assert not sys.argv[1:] and out.read_bytes()==content
    print(len(details),len(result['test_declarations']),result['valid_orders'],result['check_runs'])
