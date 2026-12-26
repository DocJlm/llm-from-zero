"""Reconcile fixed course rows, announcement links and reading notes without visiting a recording."""
from collections import Counter
from hashlib import sha1, sha256
from itertools import permutations
from pathlib import Path
import json
import os
import re

from bs4 import BeautifulSoup

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MAN = HERE.parent/'manifests'
REPO = 'datawhalechina/learn-python-the-smart-way-v2'
PIN = '9c683d7209e03a55fe6fba55a713c4cbfbd855f3'
SOURCE = ROOT/'.references'/REPO
PATH = 'docs/Schedule/schedule.md'
CACHE = Path(os.environ['LOCALAPPDATA'])/'llm-from-zero/.references/p2s-20261226'
NOTES = 'zps1011/zps1011_learning_notes'
DISCUSSION = ROOT/'.references/p2s-discussion-20261211'


def read(p):
    return json.loads(p.read_bytes())


def digest(data):
    return sha256(data).hexdigest()


def check(raw, meta):
    assert len(raw)==meta['bytes'] and digest(raw)==meta['sha256']
    expected = meta.get('blob_sha', meta.get('sha'))
    if expected:
        assert sha1(b'blob %d\0'%len(raw)+raw).hexdigest()==expected
    return raw.decode('utf-8')


def videos(text):
    # Compare identifiers only, never include a viewer's sharing parameters.
    return re.findall(r'https://www\.bilibili\.com/video/(BV[A-Za-z0-9]{10})(?![A-Za-z0-9])', text)


def homework(text):
    return re.findall(r'https://hydro\.ac/d/datawhale_p2s/homework/([0-9a-f]{24})(?![0-9a-f])', text)


def parse(text):
    rows = {}
    for number, line in enumerate(text.splitlines(),1):
        ids = homework(line)
        if not ids:
            continue
        item, = ids
        chapter = int(re.search(r'Chap\s*(\d+)',line)[1])
        assert chapter not in rows
        links = videos(line)
        assert len(links)<=1
        rows[chapter] = dict(line=number, assignment=item, recording=links[0] if links else None)
    assert list(rows) in ([], list(range(1,7)))
    return rows


def revisions():
    ledger = read(MAN/'datawhalechina--learn-python-the-smart-way-v2.json')
    assert ledger['commit']==PIN
    entry, = [x for x in ledger['files'] if x['path']==PATH]
    original = (SOURCE/PATH).read_bytes()
    fixed = parse(original.decode())
    assert len({row['assignment'] for row in fixed.values()})==len(fixed)==6
    assert len(original)==entry['bytes'] and sha1(b'blob %d\0'%len(original)+original).hexdigest()==entry['blob_sha']
    assert b'Attribution-NonCommercial-ShareAlike 4.0' in (SOURCE/'LICENSE').read_bytes()
    history = read(CACHE/'sched-log.json')
    assert len(history)==len({c['sha'] for c in history})==29
    archive, active, talks, updates = [], [], [], []
    last = {}
    for c in reversed(history):
        rev = c['sha']
        meta = read(CACHE/(rev+'.meta'))
        assert meta['path']==PATH
        raw = (CACHE/(rev+'.md')).read_bytes()
        text = check(raw,meta)
        rows = parse(text)
        assert len(homework(text))==len(rows)
        archive.append(dict(commit=rev,utc=c['commit']['committer']['date'],blob=meta['sha'],
                            sha256=meta['sha256'],bytes=len(raw),chapters=len(rows)))
        if rows:
            active.append(rev)
            for n,item in rows.items():
                assert item['assignment']==fixed[n]['assignment']
                if item['recording']!=last.get(n):
                    updates.append(dict(commit=rev,chapter=n,line=item['line'],
                                        before=last.get(n),after=item['recording']))
                    last[n]=item['recording']
        for i,line in enumerate(text.splitlines(),1):
            if '133146469' in line:
                assert '调试' in line
                value,=videos(line)
                talks.append(dict(commit=rev,line=i,recording=value))
    assert raw==original and active==[e['commit'] for e in archive[5:]]
    assert [r['chapter'] for r in updates]==[1,2,3,4,5,6,5,6]
    assert updates[2]['after']==updates[1]['after'] and updates[2]['commit'].startswith('8d33c1fbe')
    assert updates[-1]['commit']==updates[-2]['commit'] and updates[-1]['commit'].startswith('db1f21f55')
    assert [t['recording'] for t in talks]==['BV1qF411S7QD']+['BV1jk4y1c78E']*5
    return fixed, dict(revisions=archive,with_six_rows=len(active),recording_changes=updates,
                       same_article_id=talks,article_id='133146469')


def sources(fixed):
    prior = read(MAN/'p2s-announcement-20261211.json')['correspondence']
    official = {}
    for label in ('announcement','schedule'):
        raw=(DISCUSSION/(label+'.html')).read_bytes()
        check(raw,prior[label])
        soup=BeautifulSoup(raw,'html.parser',from_encoding='utf8')
        mapped={}
        for element in soup.select('.comment-body' if label=='announcement' else 'tr'):
            links=' '.join(a['href'] for a in element.select('a[href]'))
            if not homework(links):
                continue
            assignment,=homework(links)
            if label=='announcement':
                # A separate paragraph in the first notice links to platform instructions.
                paragraph,=[p for p in element.select('p') if p.get_text(strip=True).startswith('课程直播录像')]
                video,=videos(' '.join(a['href'] for a in paragraph.select('a[href]')))
                assert len(videos(links))==(2 if assignment==fixed[1]['assignment'] else 1)
            else:
                video,=videos(links)
            assert assignment not in mapped
            row = dict(recording=video)
            if label=='announcement':
                row.update(comment=element.find_parent(id=re.compile('^discussioncomment-'))['id'],
                           temporary='暂时上传个人号录像' in element.get_text())
            mapped[assignment]=row
        assert set(mapped)=={item['assignment'] for item in fixed.values()}
        official[label]=mapped
    witness = read(MAN/'p2s-assignment-witnesses-20261212.json')
    note_repo=witness['github'][NOTES]
    assert note_repo['commit']=='7fe9786ffe294f5a9b6e316bd221e30715250d6a'
    for n, row in fixed.items():
        aid = row['assignment']
        assert row['recording']==official['schedule'][aid]['recording']
        row['announcement']=official['announcement'][aid]
        note,=[f for f in note_repo['files'] if f['local']==f'Task{n+1:02}.md']
        text=check((ROOT/witness['snapshot_root']/note['local']).read_bytes(),note)
        assert not homework(text)
        match,=[(i,v) for i,line in enumerate(text.splitlines(),1)
                if re.search(fr'Chap\s*{n}(?!\d)',line) for v in videos(line)]
        row['note']=dict(file=note['path'],line=match[0],recording=match[1],sha256=note['sha256'])
    assert [k for k,v in fixed.items() if v['recording']!=v['announcement']['recording']]==[3,5,6]
    assert [k for k,v in fixed.items() if v['recording']!=v['note']['recording']]==[3,4]
    assert all(r['announcement']['temporary']==(k>=4) for k,r in fixed.items())
    return dict(note_commit=note_repo['commit'],announcement=prior['announcement']['sha256'],
                rendered_schedule=prior['schedule']['sha256'])


def replay(fixed):
    labels = [(r['recording'],n) for n,r in fixed.items()]
    paired = {(n,video) for n,r in fixed.items() for video in (
        r['recording'],r['announcement']['recording'],r['note']['recording'])}
    assert len(paired)==10 and len({v for _,v in paired})==9
    lost=Counter()
    for order in permutations(labels):
        single = {}
        groups = {}
        for key,n in order:
            single[key]=n
            if key not in groups:
                groups[key]=[]
            groups[key].append(n)
        assert len(single)==len(groups)==5
        missing,=set(fixed)-set(single.values())
        lost[missing]+=1
        assert sorted((video,n) for video,ns in groups.items() for n in ns)==sorted(labels)
    assert lost=={2:360,3:360}
    return dict(positions=len(fixed)*3,chapter_video_pairs=len(paired),distinct_video_ids=9,
                orders=sum(lost.values()),missing_with_assignment=lost,lossless_groupings=sum(lost.values()))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    fixed,history=revisions()
    prior=sources(fixed)
    proof=dict(script=digest(Path(__file__).read_bytes()),repository=REPO,commit=PIN,
               path=PATH,history=history,source_files=prior,rows=fixed,comparison=replay(fixed),
               recorded_access=dict(homework_403=6,article_521=1,video_page_412=14,
                                    video_played=False,homework_text_retrieved=False))
    (MAN/Path(__file__).with_suffix('.json').name).write_bytes(
        (json.dumps(proof,ensure_ascii=False,indent=2)+'\n').encode())
    print(proof['comparison'])
