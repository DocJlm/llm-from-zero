"""Cross-check the visible titles, file-group identity and source labels separately."""
import ast
import hashlib
from io import BytesIO
import json
import re
from types import SimpleNamespace
from xml.etree import ElementTree as ET

from systems_media_evidence import ROOT, digest
from systems_mixed_batch import MixedBatch

REPO = 'datawhalechina/handy-ollama'
PRIOR = '44910245cc466877de0e3c709b05570c2825f4704a640e50b8d866b2d081342e'


def header(i, raw):
    root = ET.fromstring(raw)
    assert i == 1117 and root.tag == '{http://www.w3.org/2000/svg}svg'
    assert root.get('width') == '756' and root.get('height') == '302'
    return dict(format='SVG', size=[756,302])


def titles():
    version = '2106.11169v4'
    raw = (ROOT/'.references'/'handy-ollama-rag-20261214'/(version+'.html')).read_bytes()
    assert digest(raw) == '7f82c799d7f5689b350b7fc335d3ca813a826186e726d2543fc7790d235b7a50'
    title, = re.findall(r'<meta name="citation_title" content="([^"]+)"', raw.decode())
    assert f'<title>[{version}] {title}</title>'.encode() in raw
    visible = {1109:'A Neuromorphic Computing Approach for EMG Signal Processing and Classification',
               1110:'Event-Driven Spiking Neural Networks for Surface Electromyography Signal Processing'}
    clean = lambda t: re.sub(r'[^a-z0-9]', '', t.lower())
    assert len({clean(t) for t in [title,*visible.values()]}) == 3
    return dict(metadata='https://arxiv.org/abs/'+version, sha256=digest(raw), title=title,
                manual_transcriptions=visible, pdf_verified=False)


def standalone(src, name, start, end):
    tree = ast.parse('\n'.join(src.splitlines()[start-1:end]))
    fn, = tree.body
    assert isinstance(fn,ast.FunctionDef) and fn.name==name
    scope = {'hashlib':hashlib}
    exec(compile(tree,name,'exec'),scope)
    return scope[name]


def files(src):
    assert 'current_files_hash = get_files_hash(uploaded_files)' in src
    key = standalone(src,'get_files_hash',29,34)
    samples = [[('a',b'AB'),('b',b'C')], [('a',b'A'),('b',b'BC')],
               [('x',b'AB'),('y',b'C')], [('b',b'C'),('a',b'AB')]]
    def compare(pair):
        streams = []
        for name, data in pair:
            stream = BytesIO(data)
            stream.name = name
            streams.append(stream)
        before = [stream.tell() for stream in streams]
        old = key(streams)
        after = [stream.tell() for stream in streams]
        again = key(streams)
        def manifest():
            return [(s.name,len(s.getvalue()),digest(s.getvalue())) for s in streams]
        new = digest(json.dumps(manifest(),separators=(',',':')).encode())
        assert before == [0,0] and after == [len(data) for _,data in pair]
        return dict(entries=manifest(), before=before, after=after, first=old, repeated=again, structured=new)
    cases = list(map(compare,samples))
    assert len({v['first'] for v in cases[:3]}) == 1
    assert cases[0]['first'] != cases[3]['first']
    assert all(v['repeated']==hashlib.md5(b'').hexdigest() for v in cases)
    assert len({v['structured'] for v in cases}) == 4
    return cases


def context(src):
    flatten = standalone(src,'format_docs',119,120)
    def doc(name,page):
        return SimpleNamespace(page_content='周四开放',metadata={'source':name,'page':page})
    a,b = doc('东馆',3),doc('西馆',5)
    def labelled(docs):
        return [dict(text=d.page_content,**d.metadata) for d in docs]
    assert flatten([a])==flatten([b])
    assert flatten([a,b])==flatten([b,a])=='周四开放\n\n周四开放'
    assert labelled([a,b])!=labelled([b,a])
    return dict(flat=flatten([a,b]), with_refs=labelled([a,b]))


if __name__=='__main__':
    batch = MixedBatch(__file__,'handy-ollama-stream-20261214',PRIOR,
                       [*range(1105,1117),*range(1118,1134),1139],[1117,1134],'svg',REPO)
    assert 'Vision' in batch.document(r'docs/C7/2\. .*\.md').splitlines()[53]
    data = dict(titles=titles(), cases=files(batch.document(r'notebook/C7/LlamaIndex_RAG/app\.py')),
                context=context(batch.document(r'docs/C7/7\. .*\.md')), model_calls=0)
    batch.finish_mixed(header,data,30)
