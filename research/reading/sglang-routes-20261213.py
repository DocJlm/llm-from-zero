"""Unify the pinned Zero to SGLang reading rows; do not execute the upstream site."""
from collections import Counter
from pathlib import Path
from itertools import permutations,groupby
import json
import re
import math
from hashlib import sha1,sha256
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MAN = HERE.parent/'manifests'
META = MAN/'datawhalechina--zero-to-sglang.json'
NAME = 'sglang-routes-20261213'
CACHE = ROOT/'.references'/NAME
REPORT = CACHE/'take-a'
REPO = 'datawhalechina/zero-to-sglang'
REV = 'd8f92c94c82e143606df316b85484370abe7502e'
UP = ROOT/'.references'/REPO
config = 'docs/.vitepress/config.mts'


def read(path):
    return json.loads(path.read_bytes())


def sha(raw):
    return sha256(raw).hexdigest()


def source(path):
    local = UP/path
    return local if local.is_file() else CACHE/path


def lines(name):
    return [json.loads(l) for l in (HERE/name).read_text('utf-8-sig').splitlines() if l.strip()]


def inventory():
    m = read(META)
    assert m['tree_complete'] and m['commit']==REV and m['repository']==REPO
    items = {r['path']:r for r in m['files']}
    old = {r['path']:r for r in lines('systems-corpus-coverage-audit.jsonl') if r['repository']==REPO}
    assert items.keys()==old.keys() and len(items)==144
    logs = {r['ledger']:lines(r['ledger']) for r in old.values() if r['ledger']}
    results = []
    for path,entry in sorted(items.items()):
        data=source(path).read_bytes()
        assert entry['bytes']==len(data)
        assert entry['blob_sha']==sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        before=old[path]
        assert before['blob_sha']==entry['blob_sha'] and before['commit']==REV
        row=dict(path=path,sha256=sha(data),bytes=len(data),blob=entry['blob_sha'],original=before['reading_status'])
        if before['ledger']:
            log=before['ledger']
            note=logs[log][before['ledger_line']-1]
            assert note['path']==path and note['status']==entry['reading_state']==before['reading_status']
            assert note['commit']==REV and note['repository']==REPO
            assert entry['sha256']==sha(data)==before['sha256']
            assert note.get('sha256',sha(data))==sha(data)
            assert all(note.get(f) for f in ('read_scope','knowledge_points','writing_observations','technical_caveats'))
            row['evidence']=[log,before['ledger_line']]
            if log=='systems-triage.jsonl':
                assert note['observed_text']==data.decode('utf8')
                assert re.fullmatch(r'# [^\n]+\n\n(?:本章内容撰写中，敬请期待。|This chapter is being written\. Stay tuned\.)\n?',note['observed_text'])
                row['role']='upstream_placeholder'
            elif note['status']=='duplicate':
                match=note['duplicate_of']
                assert match in items and items[match]['reading_state'] in ['full_text_read','non_tutorial']
                same=source(match).read_bytes()==data
                assert same == (not path.endswith('.md'))
                row.update(role='identical_image' if same else 'translation',maps_to=match)
            elif path.endswith('.gif'):
                assert note['status']=='partial'
                row['role']='prior_frames_plus_playback'
            elif '/part' in path and path.endswith('.md'):
                assert path.startswith('course-material/ch/') and note['status']=='full_text_read'
                row['role']='chapter'
            else:
                row['role']='other_recorded'
        else:
            assert before['reading_status']=='unrecorded' and entry['reading_state']=='unread'
            if path in ('.gitignore', config):
                row.update(role='support_file',via='GitHub blob',lines=len(data.decode('utf8').splitlines()))
            else:
                assert path.endswith('/.gitkeep') and data==b''
                row.update(role='empty',via='empty blob identity')
        results.append(row)
    return results


def routes(rows):
    config_lines=source(config).read_text('utf8').splitlines()
    assert len(config_lines)==275
    def link(path):
        route=re.sub(r'^course-material/(ch|eng)/',r'/\1/',path)
        route=re.sub(r'^community/(ch|eng)/',r'/\1/community/',route)
        return route.removesuffix('.md').removesuffix('index') if route.endswith('/index.md') else route.removesuffix('.md')
    pages={link(r['path']):r for r in rows if r['path'].endswith('.md') and '/' in r['path']
           and not r['path'].endswith('/WRITING_TEMPLATE.md')}
    assert len(pages)==60
    nav = []
    for i,line in enumerate(config_lines,1):
        match=re.search(r"link: '(/(?:ch|eng)/[^']*)'",line)
        if match:
            route=match[1].removesuffix('.md')
            assert route in pages
            nav.append((i,route))
    absent=sorted(set(pages)-{url for _,url in nav})
    assert len(absent)==2
    for url in absent:
        note = pages[url]['path']
        assert '/community/notes/' in url
        index = '/'.join(note.split('/')[:2]+['index.md'])
        assert '(./'+'/'.join(note.split('/')[2:])+')' in source(index).read_text('utf8')
    for row in rows:
        if row['path'].endswith('.md') and '/part' in row['path']:
            assert link(row['path']) in {url for n,url in nav}
    exercises=[]
    for en in rows:
        if en['role']!='translation' or '/part' not in en['path'] or '/part0/' in en['path']:
            continue
        pair=[]
        for key in (en['maps_to'],en['path']):
            text=source(key).read_text('utf8').splitlines()
            start=max(i for i,t in enumerate(text) if t.startswith('### '))
            stop=next(i for i in range(start+1,len(text)) if text[i].startswith('## '))
            assert re.search('测试题|Exercises',text[start])
            field=[int(m[1]) for t in text[start:stop] if (m:=re.match(r'^(?:\*\*)?(\d+)\.',t))]
            assert field==list(range(1,len(field)+1))
            pair.append(dict(path=key,begin=start+1,end=stop,questions=len(field)))
        assert pair[0]['questions']==pair[1]['questions']
        exercises.append(pair)
    assert len(exercises)==7 and sum(p[0]['questions'] for p in exercises)==31
    return dict(pages=len(pages),link_literals=len(nav),unique_direct=len(pages)-len(absent),
                community_via_index=absent,chapter_questions=exercises)

def playback():
    report=read(REPORT/'report.json')
    assert report['source']==sha(META.read_bytes()) and report['commit']==REV
    for kind,ext in [('player','js'),('checker','py')]:
        assert report[kind]==sha((HERE/('sglang-playback-20261213.'+ext)).read_bytes())
    session=read(REPORT/'session.json')
    assert not session['errors']
    for row,run in zip(report['results'],session['runs'],strict=True):
        key=row['name']
        assert key==run['name'] and row['unique_rgb']==row['unique_matched'] and not row['unmatched_indices']
        assert row['samples']==len(run['sample'])
        file=REPORT/(key+'-sequence.json')
        assert sha(file.read_bytes())==row['sequence_sha256']
        seq=read(file)
        copies = REPORT/'unchanged-capture-map.json'
        same = read(copies) if copies.exists() else {}
        for fn,begin,stop in run['sample']:
            assert stop>=begin and Path(fn).name==fn
            stored=same.get(fn,fn)
            assert Path(stored).name==stored and (REPORT/stored).is_file()
        frames=[]
        with Image.open(UP/next(p['path'] for p in read(META)['files'] if p['path'].endswith('/'+key+'.gif'))) as im:
            for i in range(im.n_frames):
                im.seek(i)
                frames.append((im.info['duration'],sha(im.convert('RGB').tobytes())))
        assert row['frame_table']==sha(json.dumps(frames).encode())
        for frame,ms,fn in seq:
            with Image.open(REPORT/fn) as observed:
                assert sha(observed.convert('RGB').tobytes())==frames[frame][1]
        first=[v for v,_ in groupby([frames.index(item) for item in frames])]
        played=[s[0] for s in seq]
        starts=[j for j,i in enumerate(played) if i==0]
        assert len(starts)==row['rounds']+1 and len(first)==len(set(first))
        gaps=[]
        for a,b in zip(starts,starts[1:]):
            subset=played[a:b]
            absent=[v for v in first if v not in subset]
            assert subset==[v for v in first if v not in absent]
            gaps.append(absent)
        # Screenshot sampling may miss a short transition. Require at least two
        # complete cycles observed in order, in addition to coverage by pixel ID.
        row['cycle_gaps']=gaps
        row['verified_complete_loops']=gaps.count([])
        assert gaps.count([])>=2
        row['runs_per_cycle']=len(first)
        row['loop_start_samples_ms']=[t for i,t,name in seq if i==0]
    return report


def locations():
    gif=next(r['path'] for r in read(META)['files'] if r['path'].endswith('learning-sglang.gif'))
    tables=[]
    with Image.open(UP/gif) as im:
        for index in (0,30,60,102):
            im.seek(index)
            rgb=im.convert('RGB')
            palettes=[(253,253,252),(80,107,229),(138,71,232),(55,171,187),(66,193,103),
                      (212,135,46),(210,44,134),(48,141,123)]
            table=[]
            for j in range(120):
                pixel=rgb.getpixel((172+j%20*21,145+j//20*21))
                d,group=min((math.dist(pixel,color),i) for i,color in enumerate(palettes))
                assert d<12,(pixel,d)
                table.append(group)
            tables.append(table)
    changes=[]
    for earlier,later in zip(tables,tables[1:]):
        changes.append([i for i,(x,y) in enumerate(zip(earlier,later)) if x!=y])
    assert changes[0]==[13,35,60,82,104] and changes[2]==[1,17,29,44,45,61,77,114]
    for old,new,table,after,cells in zip([0,5,0],[6,0,7],tables,tables[1:],changes):
        assert all(table[i]==old and after[i]==new for i in cells)
    counts=[x.count(0) for x in tables]
    assert counts==[32,27,41,33]
    return dict(zero_based=True,frames=[0,30,60,102],idle=counts,changed=changes)


def weighted(stream):
    # One query, four positions. Merge partial denominators before dividing.
    hi=None
    total=weight=0
    for logit,value in stream:
        new=logit if hi is None else max(hi,logit)
        prior=0 if hi is None else math.exp(hi-new)
        add=math.exp(logit-new)
        total=total*prior+value*add
        weight=weight*prior+add
        hi=new
    return total/weight


def rings():
    orders=[[(i-step)%4 for step in range(4)] for i in range(4)]
    for t in range(4):
        assert {seq[t] for seq in orders}==set(range(4))
    errors=[]
    for idx in range(4):
        for masked in (False,True):
            cells=[(q*(idx+1)/4,v) for q,v in [(3,2),(-2,4),(5,7),(0,-1)]]
            allowed=range(idx+1 if masked else 4)
            z=sum(math.exp(cells[j][0]) for j in allowed)
            ref=sum(math.exp(cells[j][0])*cells[j][1] for j in allowed)/z
            for order in permutations(orders[idx]):
                value=weighted(cells[j] for j in order if j in allowed)
                errors.append(abs(ref-value))
    assert len(errors)==192 and max(errors)<1e-12
    return dict(local_first=orders,query_orders=len(errors),max_error=max(errors))


def main():
    assert __debug__
    records=inventory()
    result=dict(commit=REV,repository=REPO,file_sha256=sha(META.read_bytes()),
                checker=sha(Path(__file__).read_bytes()),counts=dict(Counter(r['role'] for r in records)),
                routes=routes(records),playback=playback(),slots=locations(),ring_checks=rings(),files=records)
    print(result['counts'],result['slots'],result['ring_checks'])
    print(result['routes']['link_literals'],result['routes']['unique_direct'])
    (MAN/(NAME+'.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')


if __name__=='__main__':
    main()
