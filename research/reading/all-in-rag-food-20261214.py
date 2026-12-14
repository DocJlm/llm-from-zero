"""Audit recipe image references and replay only the pinned text loader and splitter."""
from collections import Counter, defaultdict
from hashlib import md5
from importlib.metadata import version
from io import BytesIO
import json
import posixpath
import re
from urllib.parse import unquote

import os,sys
from pathlib import Path
isolated = Path(os.environ.get('LOCALAPPDATA',Path.home()/'.cache'))/'llm-from-zero'/'rag-038-20261214'
if isolated.is_dir():
    sys.path.insert(0,str(isolated))
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1')

from PIL import Image
from markdown_it import MarkdownIt
import systems_detached_media as cache
import systems_media_evidence as media

NAME = Path(__file__).stem
PRIOR = media.MAN/'all-in-rag-omni-20261214.json'
CHECK = '6676b814099eef8f99fa6db588fec361f65288327dfde43d2fd425daf4d8863a'
REPO = 'datawhalechina/all-in-rag'
ORIGIN = 'Anduin2017/HowToCook'
COMMIT = '58c1b9af7900a9489c340bca39ef94a9a62314b1'
DATA = 'data/C8/cook/'
BASE = cache.cache_root()/'.references'/NAME
PIN = '511db2f6784515019a8bdba590cc637e0275aabbb0675bb2c18733085fd46fb9'
PAT = rb'version https://git-lfs.github.com/spec/v1\noid sha256:([0-9a-f]{64})\nsize (\d+)\n'
MD = MarkdownIt('commonmark')


def images(docs, targets):
    links = defaultdict(list)
    external = []
    for path, source in docs.items():
        for block in MD.parse(source):
            for token in block.children or []:
                if token.type != 'image':
                    continue
                src = token.attrGet('src')
                if src.startswith(('https://','http://')):
                    external.append(media.digest(src.encode()))
                    continue
                name = unquote(src.split('#')[0].split('?')[0])
                resolved = posixpath.normpath(posixpath.join(posixpath.dirname(path),name))
                links[targets[resolved]].append(dict(source=path,lines=[block.map[0]+1,block.map[1]]))
    return links, sorted(external)


def asset(row):
    raw = media.verified(row)
    match = re.fullmatch(PAT,raw)
    record = dict(git=row['blob_sha'],git_bytes=len(raw),git_sha256=media.digest(raw))
    if match:
        oid = match[1].decode()
        data = (BASE/oid).read_bytes()
        assert len(data)==int(match[2]) and media.digest(data)==oid
        record.update(origin_path=row['path'].removeprefix(DATA),lfs=True)
    else:
        data = raw
        record.update(lfs=False)
    with Image.open(BytesIO(data)) as im:
        im.load()
        record.update(size=list(im.size),format=im.format,bytes=len(data),sha256=media.digest(data))
        if getattr(im,'n_frames',1)>1:
            assert im.format=='MPO' and im.n_frames==2
            offset = data.index(b'MPF\x00')+4+im._getmp()[0xb002][1]['DataOffset']
            record['secondary_offset'] = offset
            if offset >= len(data):
                record['secondary'] = 'outside_file'
            else:
                assert data[offset:offset+3]==b'\xff\xd8\xff'
                im.seek(1)
                im.load()
                assert im.mode=='L' and im.size==(384,512)
                record['secondary'] = 'grayscale_384x512'
    return data,record


def visual_pair(a,b):
    # A local signal for two hand-picked pairs only. No general similarity cutoff.
    def grid(raw):
        with Image.open(BytesIO(raw)) as image:
            return image.convert('RGB').resize((60,40),Image.Resampling.BOX).tobytes()
    x,y = grid(a),grid(b)
    return dict(absolute_channel_sum=sum(abs(i-j) for i,j in zip(x,y)),channels=len(x))


def reviewed_inputs(c,docs):
    by_path = {c.media[i]['path']:i for i in range(1775,2103)}
    refs,external = images(docs,by_path)
    assert (len(refs),sum(map(len,refs.values())),len(external))==(323,326,4)
    old = {i for i in by_path.values() if c.media[i].get('source_references')}
    assert old <= set(refs) and set(refs)-old=={1834,1835,1954,1955}
    for i in old:
        assert {x['source'] for x in refs[i]} == {v['path'] for v in c.media[i]['source_references']}
    absent = sorted(set(by_path.values())-set(refs))
    assert absent==[1786,1787,1788,1964,2030]
    groups = {}
    pairs = {}
    for path,i in by_path.items():
        row = c.media[i]
        assert row['repository']==REPO and path.startswith(DATA+'dishes/')
        media.original(row)
        oid = row['blob_sha']
        if oid not in groups:
            data,meta = asset(row)
            groups[oid] = dict(row=i,locations=[],**meta)
            if i in (1911,1914,1998,2000):
                pairs[i] = data
        else:
            assert row['bytes']==groups[oid]['git_bytes']
        groups[oid]['locations'].append(dict(row=i,refs=refs.get(i,[])))
    rows = list(groups.values())
    aliases = [[l['row'] for l in x['locations']] for x in rows if len(x['locations'])>1]
    assert aliases==[[2025,2055],[2029,2030]]
    assert len(rows)==len({r['sha256'] for r in rows})==326
    assert [r['row'] for r in rows if not r['lfs']]==[2080,2094]
    assert sum(x['bytes'] for x in rows if x['lfs'])==99828717
    assert [r['row'] for r in rows if r.get('secondary')=='outside_file']==[1857,1858,1859]
    assert [r['row'] for r in rows if r.get('secondary')=='grayscale_384x512']==[1845,1846]
    assert all(len(refs[k])==2 for k in [1790,1879,2029])
    return dict(assets=rows,unlinked=absent,external_src_hashes=external,
                linked_parents=len({v['source'] for entries in refs.values() for v in entries}),
                new_links=sorted(set(refs)-old),samples=[dict(rows=[a,b],**visual_pair(pairs[a],pairs[b]))
                                                       for a,b in [(1911,1914),(1998,2000)]])


def text_probe(c,docs):
    def get(path):
        return c.document(REPO,path).decode('utf-8-sig')
    text = get('docs/chapter8/02_data_preparation.md')
    assert 'parent_id = str(uuid.uuid4())' in text and 'HowToCook' in text
    assert '../../data/C8/cook' in get('code/C8/config.py')
    assert 'langchain-text-splitters==0.3.8' in get('code/C8/requirements.txt')
    assert get('code/C8/main.py').count('self.data_module.get_parent_documents(')==2
    code = c.document(REPO,'code/C8/rag_modules/data_preparation.py')
    assert media.digest(code)==PIN
    env = dict(__name__='data_preparation')
    exec(compile(code,'data_preparation.py','exec'),env)
    root = media.ROOT/'.references'/REPO/DATA
    inputs = {(DATA+p.relative_to(root).as_posix()) for p in root.rglob('*.md')}
    assert inputs==set(docs) and len(inputs)==323
    loader = env['DataPreparationModule'](str(root))
    parents = loader.load_documents()
    def key(doc):
        return doc.metadata['parent_id']
    expected = {md5(path.removeprefix(DATA).encode()).hexdigest():path for path in docs}
    assert len(parents)==len(expected)==len(set(map(key,parents)))==323
    for parent in parents:
        path = expected[key(parent)]
        assert parent.page_content==docs[path].replace('\r\n','\n')
        assert Path(parent.metadata['source'])==root/path.removeprefix(DATA)
    def split():
        chunks = loader.chunk_documents()
        assert {key(ch) for ch in chunks}==set(expected)
        ids = {ch.metadata['chunk_id'] for ch in chunks}
        assert len(ids)==len(chunks)
        for ch in chunks:
            assert ch.metadata['doc_type']=='child'
            assert loader.parent_child_map[ch.metadata['chunk_id']]==key(ch)
        signature = sorted((key(ch),ch.metadata['chunk_index'],media.digest(ch.page_content.encode()))
                           for ch in chunks)
        return chunks,ids,media.digest(json.dumps(signature).encode())
    first,ids1,h1 = split()
    loader.load_documents()
    second,ids2,h2 = split()
    assert not ids1.intersection(ids2) and h1==h2
    assert len(loader.parent_child_map)==2*len(first)
    assert len(first)==1764 and sum('![' in ch.page_content for ch in first)==199
    def chosen(name):
        return [ch for ch in first if ch.metadata['dish_name']==name]
    a,b = chosen('日式咖喱饭'),chosen('示例菜')
    assert key(a[0])!=key(b[0])
    counts = []
    for chunks,order in [([a[0],b[0]],'ab'),([b[0],a[0]],'ba'),([a[0],b[0],b[0]],'ba'),
                         ([b[0],a[0],a[1]],'ab'),([a[0],a[0]],'a')]:
        ranked = loader.get_parent_documents(chunks)
        labels = {key(a[0]):'a',key(b[0]):'b'}
        actual = ''.join(labels[key(x)] for x in ranked)
        assert actual==order
        counts.append(dict(input=[labels[key(x)]+str(x.metadata['chunk_index']) for x in chunks],output=actual))
    return dict(categories=dict(sorted(Counter(p.metadata['category'] for p in parents).items())),
                chunks=len(first),image_syntax=sum('![' in ch.page_content for ch in first),
                stable_parent_position_text=h1,second_map_size=len(loader.parent_child_map),
                shared_child_ids=len(ids1 & ids2),cases=counts,example_sizes=[len(a),len(b)])


def main():
    c = media.Corpus()
    assert media.digest(PRIOR.read_bytes())==CHECK
    old = media.read(PRIOR)['progress']
    files = list(old['notes'])
    assert media.progress(files,c.media)==old
    ledger = NAME+'.jsonl'
    assert [r['row'] for r in media.rows(media.D/ledger)]==list(range(1775,2103))
    assert 'by-nc-sa/4.0/' in c.document(REPO,'README.md').decode('utf-8-sig')
    upstream = {name:media.digest((BASE/('howto-'+name)).read_bytes()) for name in ('LICENSE','README.md')}
    assert upstream=={'LICENSE':'6b0382b16279f26ff69014300541967a356a666eb0b91b422f6862f6b7dad17e',
                      'README.md':'ac44988a4baaa8df1b5f0543a96b29f66537b7042813c12b5b89177bf1e34173'}
    docs = {path:c.document(repo,path).decode('utf8') for (repo,path),r in c.documents.items()
            if repo==REPO and path.startswith(DATA) and path.endswith('.md')}
    assert len(docs)==323 and all(c.documents[REPO,path]['reading_status']=='non_tutorial' for path in docs)
    evidence = reviewed_inputs(c,docs)
    replay = text_probe(c,docs)
    after = media.progress(files+[ledger],c.media)
    assert (after['paths'],after['outside'],after['by_repository'][REPO])==(1809,297,60)
    assert not after['remaining_aliases']
    packages = {name:version(name) for name in ['langchain-text-splitters','langchain-core','pillow','markdown-it-py']}
    assert list(packages.values())==['0.3.8','0.3.68','11.3.0','4.0.0']
    result = dict(previous=dict(file=PRIOR.name,sha256=CHECK),inputs={REPO:media.tree(REPO)[0]},
                  object_source=dict(repository=ORIGIN,commit=COMMIT,checksums=upstream),
                  sources=list(c.used.values()),evidence=evidence,text_probe=replay,packages=packages,
                  script=media.digest(Path(__file__).read_bytes()),table=media.digest(media.TABLE.read_bytes()),
                  helpers={Path(m.__file__).name:media.digest(Path(m.__file__).read_bytes()) for m in [media,cache]},
                  progress=after)
    (media.MAN/(NAME+'.json')).write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print(NAME,after['paths'],after['outside'],evidence['linked_parents'],evidence['samples'],replay)


if __name__=='__main__':
    with cache.detached():
        main()
