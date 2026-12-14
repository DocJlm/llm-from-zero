"""Reconcile existing derived evidence and distinguish empty markers from textual placeholders."""
from collections import Counter,defaultdict
from pathlib import Path
import pickletools
import re
from struct import unpack

MARKERS = [788,798,819,830,865,872,1381,1395,1440,1455,1692,1702,1803,2233,2235,2238,
           2395,2918,3008,4367,4371,4875,4905,5743,2028,4009,6001,4621,4622]
INDEX = [*range(2759,2775),*range(2834,2852)]
SCENE = [*range(5623,5650,2),*range(5651,5655),*range(5657,5668,2)]
CAPTIONS = [2375,2376,2378]

from systems_attachment_evidence import Attachments,cache,media

IDS = sorted(MARKERS+INDEX+SCENE+CAPTIONS)
PREVIOUS = media.MAN/"all-in-rag-step-order-20261214.json"
PIN = "c7a216e53dd8a2352f85c927b30f6f795b0629863b3d465072c99b9a26917331"


PRIOR = {
    'llm-cookbook-cs229':'60a5f7eb6652d36fad8d38d5b828c32d0cacb7856239b067f55367274f7ba3c6',
    'hello-agents-town':'c5c96c41c3083bdd13c95ea59c0028ffab6c3ffacbfb7d9ae0755643d7558fd4',
    'llm-universe-easyrl':'9f5aea75309d07da9d25c76b3d23c7a64594f87bf124e97c19c14668a2458dd7'}


def prior(key):
    p = media.MAN/(key+'-20261214.json')
    assert media.digest(p.read_bytes())==PRIOR[key]
    return media.read(p)


def verify(b,ids,recs,prefix=''):
    assert len(recs)==len(ids)
    expected = {prefix+r['path']:r for r in recs}
    assert set(expected)=={b.rows[i]['path'] for i in ids}
    for i in ids:
        data = b.raw(i)
        rec = expected[b.rows[i]['path']]
        assert b.used[i]['git']==(rec.get('git') or rec['blob'])
        assert media.digest(data)==rec['sha256']
        yield i,data,rec


def index(b):
    summaries = defaultdict(dict)
    footer = []
    for i,data,r in verify(b,INDEX,prior('llm-cookbook-cs229')['index_files']):
        assert len(data)==r['bytes']
        name = Path(r['path'])
        if name.suffix=='.parquet':
            assert data[:4]==data[-4:]==b'PAR1'
            assert 0<int.from_bytes(data[-8:-4],'little')<len(data)-8
            footer.append([r['rows'],len(r['columns'])])
            continue
        kind,group = name.stem.rsplit('_',1)
        if kind=='index':
            header = list(unpack('<6Q',data[:48]))
            assert header==r['first_six_le_u64']
            summaries[group][kind]=header[2]
        else:
            # Decode opcodes, never reconstruct a pickle object.
            stats = Counter(op.name for op,arg,pos in pickletools.genops(data))
            assert stats==r['opcodes'] and stats['STOP']==1
            summaries[group][kind]=sum(stats.values())
            if kind=='index_metadata':
                summaries[group]['meta']=r['numeric_fields']
    assert len(summaries)==7 and footer==[[1,3],[209,6],[1,3],[209,6],[1,3],[27,6]]
    for x in summaries.values():
        assert set(x)=={'index','id_to_uuid','uuid_to_id','index_metadata','meta'}
        assert x['meta']==[1536,x['index'],x['index']]
    return dict(sets=summaries,parquet_prior_rows_columns=footer)


def scene(b):
    old = prior('hello-agents-town')['evidence']['static_files']
    prefix = 'code/chapter15/Helloagents-AI-Town/helloagents-ai-town/'
    ids = set()
    importer = Counter()
    scenes = {}
    for i,data,r in verify(b,SCENE,old,prefix):
        s = data.decode('utf-8-sig')
        name = r['path']
        if name.endswith('.uid'):
            assert re.fullmatch('uid://[a-z0-9]+',s.strip()) and s.strip() not in ids
            ids.add(s.strip())
            assert any(row['repository']==b.rows[i]['repository'] and row['path']==prefix+name[:-4]
                       for row in b.rows.values())
        elif name.endswith('.import'):
            source, = re.findall('(?m)^source_file="res://([^"]+)"',s)
            assert source+'.import'==name
            tool, = re.findall('(?m)^importer="([^"]+)"',s)
            importer[tool]+=1
        else:
            assert name.endswith('.tscn')
            scenes[i]=[s.count('['+v+' ') for v in ('node','ext_resource','sub_resource')]
    assert importer==dict(oggvorbisstr=1,mp3=2,texture=11) and len(ids)==6
    assert list(scenes.values())==[[8,1,0],[25,9,55],[7,2,39],[6,4,42]]
    return dict(unique_script_ids=len(ids),importers=importer,scene_declarations=scenes)


def ms(s):
    nums = [int(n) for n in re.split('[:,.]',s)]
    if len(nums)==3:
        nums.insert(0,0)
    h,m,sec,milli = nums
    assert 0<=m<60 and 0<=sec<60 and 0<=milli<1000
    return ((h*60+m)*60+sec)*1000+milli


def captions(b):
    ref = prior('llm-universe-easyrl')['captions']
    files = [ref['files'][k] for k in ('srt','tsv','vtt')]
    tracks = []
    for i,data,r in verify(b,CAPTIONS,files):
        text = data.decode('utf-8-sig').replace('\r\n','\n').rstrip('\n')
        if i==2376:
            head,*rows = text.splitlines()
            assert head=='start\tend\ttext'
            tracks.append([(int(a),int(c),t) for a,c,t in (s.split('\t') for s in rows)])
        else:
            groups = text.split('\n\n')
            if i==2378:
                assert groups.pop(0)=='WEBVTT'
            track = []
            for n,block in enumerate(groups,1):
                lines = block.splitlines()
                if i==2375:
                    assert lines.pop(0)==str(n)
                time,words = lines
                begin,end = map(ms,time.split(' --> '))
                track.append((begin,end,words))
            tracks.append(track)
    a,c,d = tracks
    assert a==c==d and len(a)==ref['segments']==372
    assert a[0][0]==1000 and a[-1][1]==983000
    assert all(0<=x<y and s.strip() for x,y,s in a)
    assert all(y<=t for (_,y,_),(t,_,_) in zip(a,a[1:]))
    duration = sum(y-x for x,y,_ in a)
    assert duration==ref['covered_ms']
    return dict(segments=len(a),occupied_ms=duration,within_gaps_ms=a[-1][1]-a[0][0]-duration)


def check(b):
    vals = [b.raw(i) for i in MARKERS]
    assert vals==[b'']*24+[b'\n']*3+['# 回复草稿目录'.encode(),'# 处理报告目录'.encode()]
    return dict(prior=PRIOR,markers=dict(empty=24,newline=3,directory_description=2),
                index=index(b),scene=scene(b),captions=captions(b))


if __name__=='__main__':
    with cache.detached():
        batch = Attachments(__file__,IDS,PREVIOUS,PIN)
        batch.finish(check(batch))
