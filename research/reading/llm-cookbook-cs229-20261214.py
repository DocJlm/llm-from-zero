"""Compare the lecture sources and observe duplicate neighbours in frozen tables."""
from collections import Counter
from io import BytesIO
import pickletools
import re
import struct
import json
import subprocess
import sys
from pathlib import Path

import systems_detached_media as cache
import systems_media_evidence as media

PRIOR = media.MAN/'all-in-rag-start-20261214.json'
CHECK = 'e005939575dfd891455113db42387d7ba4c4041e90a15b255b298e0682d230ec'
REPO = 'datawhalechina/llm-cookbook'
FOLDER = 'content/必修四-LangChain Chat with Your Data/'
ASR = '77b12a0cd6636d3c6b96c6b2691d26153202b4305e26b014d438248e2c8ca18a'
ROOT = media.ROOT
BASE = cache.cache_root()/'.references'/'llm-cookbook-cs229-20261214'
STEP = 300*16000*2


def get_audio():
    with cache.detached():
        row = media.rows(media.TABLE)[1569]
        assert len(media.verified(row))==73096548
        source = media.local(row)
    return subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror',
                '-protocol_whitelist','file,pipe','-i',str(source),'-map','0:a:0',
                '-ac','1','-ar','16000','-f','s16le','pipe:1'])


def transcribe():
    import numpy as np
    sys.path.insert(0,str(ROOT/'labs'/'114-multimodal-evidence'))
    import whisper_adapter_v1 as adapter
    engine = adapter.WhisperAdapter(ROOT/'.references'/'multimodal-audio'/'whisper'/'code',
                                     dict(adapter.DEFAULTS,language='en'))
    weight = ROOT/'.references'/'part16-audio'/'tiny.pt'
    BASE.mkdir(parents=True,exist_ok=True)
    pcm = get_audio()
    print(len(pcm)//2,media.digest(pcm),flush=True)
    for n,start in enumerate(range(0,len(pcm),STEP)):
        chunk = pcm[start:start+STEP]
        target = BASE/(str(n).zfill(2)+'-'+media.digest(chunk)+'.json')
        if not target.exists():
            x = np.frombuffer(chunk,dtype='<i2').astype(np.float32)/32768.0
            data,report = engine.transcribe(x,weight)
            assert report['asr_execution']=='returned'
            with target.open('xb') as file:
                file.write(data)
        data = target.read_bytes()
        print(n,len(json.loads(data)['segments']),media.digest(data)[:12],flush=True)


def audio(pcm):
    info = []
    segments = []
    for n,start in enumerate(range(0,len(pcm),STEP)):
        chunk = pcm[start:start+STEP]
        name = str(n).zfill(2)+'-'+media.digest(chunk)+'.json'
        raw = (BASE/name).read_bytes()
        doc = json.loads(raw)
        parts = doc['segments']
        assert doc['language']=='en' and parts[0]['start']==0
        assert all(a['end']==b['start'] for a,b in zip(parts,parts[1:]))
        assert abs(parts[-1]['end']-len(chunk)/32000)<0.02
        segments.extend(parts)
        info.append(dict(start_sample=start//2,samples=len(chunk)//2,segments=len(parts),
                         audio_sha256=media.digest(chunk),text_file_sha256=media.digest(raw)))
    assert len(segments)==151 and len(info)==16
    assert media.digest(''.join(p['text_file_sha256'] for p in info).encode())==ASR
    assert 'CSV29' in segments[0]['text'] and 'CSG29' in segments[50]['text']
    assert all(x in segments[24]['text'] for x in ['MATLAB','octave','Python'])
    assert 'Python instead of MATLAB' in segments[50]['text']
    lab = ROOT/'labs'/'114-multimodal-evidence'
    lock = media.read(lab/'whisper-model-lock-v1.json')
    return dict(blocks=info,check=ASR,language='en',model=lock['model'],weights=lock['weights'],
                source=lock['commit'],adapter=media.digest((lab/'whisper_adapter_v1.py').read_bytes()),
                inspected_seconds=[0,30,60,300,720,750,1500,1800,2400,2460,2610,2820,2940,3240,
                                   3300,3480,3720,3900,4050,4200,4350,4470,4500],listened=False)


def fingerprint(keys):
    return media.digest(json.dumps(keys,ensure_ascii=False,separators=(',',':')).encode())


def notebooks(c,files):
    assert b'by-nc-sa/4.0/' in c.document(REPO,'README.md')
    books = {}
    matches = {}
    for path in sorted(files):
        if not path.endswith('.ipynb'):
            continue
        cells = json.loads(c.document(REPO,path))['cells']
        part = int(Path(path).name[0])
        books[part] = cells
        sources = [''.join(cell['source']) for cell in cells]
        matches[part] = [i for i,s in enumerate(sources) if 'machinelearning-lecture01' in s.lower()]
        assert not any(re.search(r'youtube|whisper|m4a',s,re.I) for s in sources)
    assert matches=={2:[3,6],3:[],4:[9,68],5:[63,92],6:[],7:[30]}
    assert 'PyPDFLoader' in ''.join(books[2][6]['source'])
    split = ''.join(books[4][13]['source'])
    assert re.search(r'chunk_size\s*=\s*1500',split) and re.search(r'chunk_overlap\s*=\s*150',split)
    groups = {}
    for k,cell,n in [('cs229_lectures',9,209),('matplotlib',11,27)]:
        ordered = re.findall(r'PyPDFLoader\("([^"]+)"\)',''.join(books[4][cell]['source']))
        assert len(ordered)==4 and len(set(ordered))==3 and ordered[0]==ordered[1]
        assert int(books[4][cell+6]['outputs'][0]['data']['text/plain'][0])==n
        groups[k] = ordered
    return dict(cells=matches,load_sequence=groups)


def neighbours(t):
    import numpy as np
    vectors = np.asarray(t['embedding'],dtype='<f8')
    docs = t['document']
    keys = [(v['source'],v['page'],s) for v,s in zip(map(json.loads,t['metadata']),docs)]
    assert vectors.shape==(len(keys),1536) and np.isfinite(vectors).all()
    assert len(set(t['uuid']))==len(set(t['id']))==len(keys)
    norms = np.linalg.norm(vectors,axis=1,keepdims=True)
    assert norms.min()>0
    unit = vectors/norms
    scores = unit @ unit.T
    np.fill_diagonal(scores,-np.inf)
    order = np.argsort(-scores,axis=1,kind='stable')
    hits = sum(keys[k]==keys[row[0]] for k,row in enumerate(order))
    coverage = Counter(len({keys[i] for i in row[:3]}) for row in order)
    distinct = len(set(keys))
    vecs = len({v.tobytes() for v in vectors})
    assert distinct==len(set(docs)) and max(Counter(keys).values())==2
    assert (len(keys),distinct,hits,coverage) in [(209,152,114,{2:114,3:95}),(27,24,6,{2:14,3:13})]
    return keys,dict(rows=len(keys),unique_keys=distinct,unique_vectors=vecs,
                     unique_key_counts_in_top3=dict(sorted(coverage.items())),top1_same_key=hits,
                     by_source=dict(sorted(Counter(k[0] for k in keys).items())),keys_sha256=fingerprint(keys),
                     vectors_f64_sha256=media.digest(vectors.tobytes()))


def archived(files):
    import pyarrow.parquet as pq
    indexes = []
    bundles = {}
    for path,r in sorted(files.items()):
        if not path.endswith(('.parquet','.bin','.pkl')):
            continue
        raw = media.verified(r)
        record = dict(path=path,git=r['blob_sha'],bytes=len(raw),sha256=media.digest(raw))
        indexes.append(record)
        group = Path(path).parent.name
        if path.endswith('.parquet'):
            t = pq.read_table(BytesIO(raw),use_threads=False)
            record.update(rows=t.num_rows,columns=t.column_names)
            bundles.setdefault(group,{})[Path(path).stem]=t.to_pydict()
        elif path.endswith('.pkl'):
            # Disassemble only, never deserialize or invoke an index loader.
            op = list(pickletools.genops(raw))
            assert op[-1][0].name=='STOP' and op[-1][2]+1==len(raw)
            record['opcodes'] = dict(sorted(Counter(x.name for x,_,_ in op).items()))
            if Path(path).name.startswith('index_metadata_'):
                nums = [v for x,v,_ in op if x.name.startswith('BININT')]
                assert nums[0]==1536 and nums[1]==nums[2] and nums[1] in [3,27,209]
                record['numeric_fields'] = nums
        else:
            fields = list(struct.unpack('<6Q',raw[:48]))
            assert fields[2] in [3,27,209]
            record['first_six_le_u64'] = fields
    assert Counter(Path(i['path']).suffix for i in indexes)=={'.parquet':6,'.bin':7,'.pkl':21}
    results = {}
    keys = {}
    for group,part in bundles.items():
        assert set(part)=={'chroma-collections','chroma-embeddings'}
        embeddings = part['chroma-embeddings']
        assert len(part['chroma-collections']['uuid'])==1
        assert set(part['chroma-collections']['uuid'])==set(embeddings['collection_uuid'])
        keys[group],results[group] = neighbours(embeddings)
    assert keys['chroma']==keys['cs229_lectures']
    assert [results[k]['unique_vectors'] for k in ['chroma','cs229_lectures','matplotlib']]==[162,165,24]
    return indexes,results,keys


def compare(c,paths,archived_keys):
    import pypdf
    from langchain_core.documents import Document
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    splitter = RecursiveCharacterTextSplitter(chunk_size=1500,chunk_overlap=150)
    reports = {}
    for group,order in paths.items():
        pages = []
        for name in order:
            pdf = pypdf.PdfReader(BytesIO(c.document(REPO,FOLDER+name)))
            sources = [page.extract_text() for page in pdf.pages]
            if name.endswith('Lecture01.pdf'):
                assert len(sources)==22 and pdf.metadata['/CreationDate'].startswith('D:20080711')
                assert 'CS229' in sources[0] and all(t in sources[8] for t in ('MATLAB','Octave'))
                assert '69 minutes' in sources[-1]
            pages.extend(Document(page_content=t,metadata={'source':name,'page':i})
                         for i,t in enumerate(sources))
        blocks = splitter.split_documents(pages)
        fresh = [(b.metadata['source'],b.metadata['page'],b.page_content) for b in blocks]
        old = archived_keys[group]
        def squash(keys):
            return {(a,b,re.sub(r'\s+','',s)) for a,b,s in keys}
        def lengths(keys,k):
            return [len(t) for path,n,t in keys if (path,n)==k]
        before = Counter(k[:2] for k in old)
        after = Counter(k[:2] for k in fresh)
        assert before.keys()==after.keys()
        diffs = [dict(file=k[0],page0=k[1],old_lengths=lengths(old,k),new_lengths=lengths(fresh,k))
                 for k in sorted(before) if before[k]!=after[k]]
        exact = len(set(old)&set(fresh))
        compact = len(squash(old)&squash(fresh))
        if group=='cs229_lectures':
            assert (len(pages),len(fresh),len(set(fresh)),exact,compact)==(78,208,151,2,110)
            assert diffs==[dict(file=order[2],page0=15,old_lengths=[1414,1412,175],new_lengths=[1487,1402])]
        else:
            assert (len(pages),len(fresh),len(set(fresh)),exact,compact)==(24,27,24,2,24)
            assert not diffs
        reports[group] = dict(page_instances=len(pages),source_pages=len(after),blocks=len(fresh),
                              unique_blocks=len(set(fresh)),overlap=exact,ignore_whitespace=compact,
                              page_count_deltas=diffs,keys_sha256=fingerprint(fresh))
    return reports


def main():
    from importlib.metadata import version
    import systems_av_evidence as av
    isolated = cache.cache_root()/'rag-038-20261214'
    if isolated.is_dir():
        sys.path.insert(0,str(isolated))
    c = media.Corpus()
    assert media.digest(PRIOR.read_bytes())==CHECK
    before = media.read(PRIOR)['progress']
    prev = list(before['notes'])
    assert media.progress(prev,c.media)==before
    ledger = Path(__file__).stem+'.jsonl'
    note, = media.rows(media.D/ledger)
    assert note['row']==1570
    row = c.media[1570]
    assert row['repository']==REPO and not row.get('source_references')
    files = {path:r for (repo,path),r in c.documents.items() if repo==REPO and path.startswith(FOLDER)}
    with cache.detached():
        signal = av.inspect_av(row)
        assert signal['audio']['samples']==72316598
        notes = notebooks(c,files)
        indexes,statistics,keys = archived(files)
        comparison = compare(c,notes['load_sequence'],keys)
    pcm = get_audio()
    assert media.digest(pcm)==signal['audio']['sha256']
    asr = audio(pcm)
    after = media.progress(prev+[ledger],c.media)
    assert (after['paths'],after['outside'])==(1870,236)
    assert after['by_repository']=={'datawhalechina/hello-agents':236}
    packages = {p:version(p) for p in ['pypdf','pyarrow','numpy','langchain-core','langchain-text-splitters']}
    data = dict(previous=dict(file=PRIOR.name,sha256=CHECK),inputs={REPO:media.tree(REPO)[0]},
                signal=signal,asr=asr,pdf_visual_pages=[1,9,22],chapters=notes,index_files=indexes,
                search=statistics,split_comparison=comparison,sources=list(c.used.values()),packages=packages,
                helpers={Path(m.__file__).name:media.digest(Path(m.__file__).read_bytes()) for m in [av,media,cache]},
                script=media.digest(Path(__file__).read_bytes()),progress=after)
    target = media.MAN/(Path(__file__).stem+'.json')
    target.write_bytes((json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode())
    print(ledger,after['paths'],after['outside'],len(indexes),packages)


if __name__=='__main__':
    if sys.argv[1:]==['--transcribe']:
        transcribe()
    else:
        main()
