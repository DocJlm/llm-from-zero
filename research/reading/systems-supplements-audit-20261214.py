"""Independently reconcile the original 6,060 paths and twelve supplemental ledgers.

No upstream code runs. No contents of environment samples, backups, user databases or
desktop metadata are read here. Read-only notebook structure checks do not grant reading credit.
"""
import ast
from collections import Counter,defaultdict
from functools import lru_cache
import json
from pathlib import Path

import systems_detached_media as cache
import systems_media_evidence as media
from systems_attachment_evidence import FIRST,PIN,digest_file

D,MAN = media.D,media.MAN
LAST = MAN/'systems-interface-sources-20261214.json'
LAST_SHA = 'b7087b5e510d594a78817a2aaf5d7069924768694214bd651c9b7a5907a734c2'


def meta_group(name):
    if name in ('.env.example','env.example','.env example'):
        return 'environment_example'
    if name in ('.env','.env.local','.env copy'):
        return 'environment_local_or_copy'
    if name in ('channels.yaml.example','themes.yaml.example'):
        return 'other_template'
    if name.endswith('.bak'):
        return 'backup'
    if name=='memory.db':
        return 'memory_database'
    if name=='.DS_Store':
        return 'desktop_metadata'
    raise AssertionError('Unclassified file')


def reconcile(rows,todo):
    path,pin = LAST,LAST_SHA
    chain = []
    while path!=FIRST:
        assert digest_file(path)==pin and len(chain)<12
        report = media.read(path)
        assert digest_file(D/(path.stem+'.py'))==report['script']
        for name,expected in report['helper'].items():
            assert digest_file(D/name)==expected
        if 'parser' in report['evidence']:
            assert digest_file(D/(path.stem+'.mjs'))==report['evidence']['parser']
        chain.append((path,report))
        prior = report['previous']
        path,pin = MAN/prior['file'],prior['sha256']
    assert pin==PIN and digest_file(path)==PIN and len(chain)==12
    seen = set()
    logs,results,unique = {},[],set()
    with cache.detached():
        for path,r in reversed(chain):
            name = path.stem+'.jsonl'
            logs[name]=digest_file(D/name)
            assert logs==r['supplements']
            chunk = media.rows(D/name)
            refs = {s['row']:s for s in r['checked']}
            assert len(refs)==len(r['checked'])
            delta = set(refs)&todo
            assert len(chunk)==len(delta) and not delta&seen
            assert [s['row'] for s in chunk]==sorted(delta)
            for x in chunk:
                i = x['row']
                src = rows[i]
                evidence = refs[i]
                assert x['path']==src['path']==evidence['path']
                assert x['note'].strip() and x['scope'].strip()
                assert evidence['git']==src['blob_sha'] and evidence['repository']==src['repository']
                raw = media.verified(src)
                assert media.digest(raw)==evidence['sha256'] and len(raw)==evidence['bytes']
                unique.add(src['blob_sha'])
            seen.update(delta)
            assert sorted(todo-seen)==r['pending']
            results.append(dict(file=name,rows=len(delta),pending=len(todo-seen),digest=logs[name]))
    assert len(seen)==305 and len(todo-seen)==67
    remaining = defaultdict(list)
    for i in sorted(todo-seen):
        src = rows[i]
        media.original(src)
        remaining[meta_group(Path(src['path']).name)].append(i)
    assert {k:len(v) for k,v in remaining.items()}==dict(environment_example=48,
        environment_local_or_copy=6,other_template=2,backup=7,memory_database=3,desktop_metadata=1)
    return dict(stages=results,positions=len(seen),objects=len(unique),metadata_only=remaining,
                metadata_contents_read=False,credit_added=0)


@lru_cache(None)
def old_log(name):
    return media.rows(D/name)


def notebook(i,data):
    text = data.decode('utf-8-sig')
    try:
        book = json.loads(text)
    except json.JSONDecodeError as err:
        if i==5095:
            ast.parse(text)
            assert len(data)==159 and len(text.splitlines())==6
            return 'python_text',[]
        assert i==4614 and err.lineno==237 and err.msg=='Extra data'
        obj,end = json.JSONDecoder().raw_decode(text.lstrip())
        rest = text.lstrip()[end:].strip()
        assert rest.startswith(',') and len(obj['cells'])==7
        more = json.loads('['+rest[1:]+']')
        assert len(more)==18
        cells = obj['cells']+more
        assert Counter(c['cell_type'] for c in cells)==dict(code=12,markdown=13)
        assert sum(len(''.join(c['source'])) for c in cells)==30244
        assert not any(c.get('outputs') for c in cells)
        return 'leading_object_and_extra_cells',cells
    return 'json_with_cells',book['cells']


def text_checks(rows):
    digest = {}
    counts = Counter()
    status = Counter()
    kinds = Counter()
    exceptions = {}
    sample = {}
    for i,r in rows.items():
        suffix = Path(r['path']).suffix.lower()
        state = r['reading_status']
        if suffix=='.md' and state=='non_tutorial':
            kinds[r['record_kind']]+=1
        if not ((suffix=='.md' and state=='full_text_read') or suffix=='.ipynb'):
            continue
        old = old_log(r['ledger'])[r['ledger_line']-1]
        assert all(old[k]==r[k] for k in ['repository','path','commit']) and old['status']==state
        data = media.verified(r)
        digest[i]=media.digest(data)
        status[suffix+'_'+state]+=1
        if suffix=='.md':
            assert data.decode('utf-8-sig').strip()
            continue
        shape,cells = notebook(i,data)
        if shape!='json_with_cells':
            exceptions[i]=dict(shape=shape,ledger=r['ledger'],line=r['ledger_line'])
        if i in [727,729,792,794,823,825]:
            sample[i]=cells
        counts[shape]+=1
        if state=='full_text_read':
            for c in cells:
                assert isinstance(c['source'],(str,list))
                counts['cells_'+c['cell_type']]+=1
    assert status=={'.md_full_text_read':667,'.ipynb_full_text_read':199,'.ipynb_duplicate':3}
    assert counts['json_with_cells']==200 and set(exceptions)=={4614,5095}
    assert digest[727]==digest[729] and sample[727]==sample[729]
    reuse = D/'systems-gemma4-reuse-audit.json'
    comparison = media.read(reuse)['comparisons']
    checks = {}
    for (left,right),entry in zip([(792,823),(794,825)],comparison,strict=True):
        assert [digest[left],digest[right]]==[entry['left_sha256'],entry['right_sha256']]
        items = list(zip(sample[left],sample[right],entry['cells'],strict=True))
        unmatched = Counter()
        for j,(a,b,log) in enumerate(items):
            assert log['cell']==j
            for field in ('source','outputs'):
                same = a.get(field,[])==b.get(field,[])
                assert same==log[field+'_exact'],(j,field)
                if not same:
                    unmatched[field]+=1
        checks[right]=dict(compared_to=left,count=len(items),changed=unmatched)
    return dict(files=len(digest),source_sha256=media.digest(json.dumps(digest,sort_keys=True).encode()),
                statuses=status,format_and_cell_counts=counts,exceptions=exceptions,identical=[727,729],
                version_diffs=checks,prior_reuse=digest_file(reuse),non_tutorial_markdown_by_original_role=kinds,
                reexecuted=False,reading_credit_added=0)


def run():
    assert digest_file(FIRST)==PIN
    first = media.read(FIRST)
    assert digest_file(media.COVERAGE)==first['coverage_sha256']
    assert digest_file(media.TABLE)==first['media_sha256']
    rows = dict(enumerate(media.rows(media.COVERAGE),1))
    assert len(rows)==6060
    seen = {}
    for i,row in rows.items():
        media.original(row)
        seen[row['repository'],row['path']]=i
    assert len(seen)==6060
    pictures = {seen[r['repository'],r['path']] for r in media.rows(media.TABLE)}
    gaps = {i for i,r in rows.items() if r['reading_status']=='unrecorded'}
    todo = gaps-pictures
    assert len(gaps&pictures)==2106 and len(todo)==372
    assert todo=={i for group in first['nonmedia_original_gaps'].values() for i in group['rows_in_coverage']}
    assert len(first['prior_partial'])==12
    result = dict(script=digest_file(__file__),last=LAST_SHA,first=PIN,
                  base=Counter(x['reading_status'] for x in rows.values()),original_media_gaps=2106,
                  files=reconcile(rows,todo),texts=text_checks(rows))
    path = MAN/(Path(__file__).stem+'.json')
    path.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print(digest_file(path),result['files']['objects'],result['texts']['format_and_cell_counts'],
          result['texts']['version_diffs'])


if __name__=='__main__':
    run()
