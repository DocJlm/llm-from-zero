"""Verify local paths, SVG contents and query selection in the introductory exercise."""
import os
import posixpath
import re
from importlib.metadata import version
from pathlib import Path
import sys

import systems_detached_media as cache
import systems_media_evidence as media
from systems_mixed_batch import MixedBatch

PRIOR = '8a7a6c6a854820b38848b0188623a797e5f4e74eaf78c7e75ff8c47295102780'
REPO = 'datawhalechina/all-in-rag'
CODE = '21837b5ba855a95dbce28acb8c4ccda2d6e5b1d9cb2d4a30bb0e930e418a70d7'
os.environ.update(LANGCHAIN_TRACING_V2='false',LANGSMITH_TRACING='false',HF_HUB_OFFLINE='1')
isolated = cache.cache_root()/'rag-038-20261214'
if isolated.is_dir():
    sys.path.insert(0,str(isolated))

import xml.etree.ElementTree as et
import base64
from io import BytesIO
from PIL import Image


def embedded(raw):
    for n,it in enumerate(et.fromstring(raw).iter('{http://www.w3.org/2000/svg}image')):
        src = it.get('{http://www.w3.org/1999/xlink}href') or it.get('href')
        typ,content = src.split(',',1)
        data = base64.b64decode(''.join(content.split()),validate=True)
        with Image.open(BytesIO(data)) as im:
            yield n,it,typ,im,data


def svg(i,raw):
    tree = et.fromstring(raw)
    layers = []
    for j,node,typ,im,data in embedded(raw):
        assert typ in ('data:image/png;base64','data:image/gif;base64')
        delays = []
        for k in range(im.n_frames):
            im.seek(k)
            im.load()
            delays.append(im.info.get('duration',0))
        layers.append(dict(index=j,format=im.format,sha256=media.digest(data),
                           frames=len(delays),ms=sum(delays),size=list(im.size)))
    labels = list(tree.iter('{http://www.w3.org/2000/svg}foreignObject'))
    assert (len(labels),len(layers))=={2165:(17,21),2167:(7,8),2185:(0,1)}[i]
    gifs = [(l['index'],l['frames']) for l in layers if l['format']=='GIF']
    assert gifs==([(9,120),(19,50),(20,130)] if i==2165 else [])
    return dict(viewBox=tree.get('viewBox'),foreign_objects=len(labels),layers=layers)


def paths(b):
    doc = 'docs/en/chapter1/02_preparation.md'
    en = b.document(re.escape(doc))
    cn = b.document(r'docs/chapter1/02_preparation\.md')
    assert '创建新分支' in cn and 'Create New Fork' in en
    available = media.tree(REPO)[1]
    targets = []
    for line,text in enumerate(en.splitlines(),1):
        for link in re.findall(r'!\[.*?\]\(([^)]+)\)',text):
            resolved = posixpath.normpath(posixpath.join(posixpath.dirname(doc),link))
            assert resolved not in available
            candidate = None
            if link.startswith('../images/') and link.endswith('.webp'):
                candidate = posixpath.join(posixpath.dirname(doc),'images',posixpath.basename(link))
                assert candidate in available
                other = candidate.replace('docs/en/','docs/')
                assert available[candidate]['blob_sha']==available[other]['blob_sha']
            targets.append(dict(line=line,attempted=resolved,directory_hint=link.endswith('/'),same_name=candidate))
    assert len(targets)==25 and sum(t['directory_hint'] for t in targets)==10
    assert sum(t['same_name'] is not None for t in targets)==14
    earlier = []
    for i in [2165,2166,2167]:
        old = b.corpus.media[i-61]
        media.original(old)
        assert old['blob_sha']==b.corpus.media[i]['blob_sha']
        first = media.rows(media.D/old['ledger'])[old['ledger_line']-1]
        assert first['path']==old['path'] and first['status']==old['reading_status']
        earlier.append(dict(earlier=i-61,current=i,prior=first['status'],ledger=old['ledger']))
    twins = []
    for i in [2131,2132,2133]:
        images = [media.picture(media.verified(b.corpus.media[k])) for k in (i,i+51)]
        assert images[0]['size']==images[1]['size'] and images[0]['sha256']!=images[1]['sha256']
        twins.append([i,i+51])
    return dict(unresolved=targets,prior_rows=earlier,uv_reencoded_pairs=twins)


def exercise(b):
    from langchain_core.documents import Document
    from langchain_core.embeddings import Embeddings
    from langchain_core.vectorstores import InMemoryVectorStore
    from langchain_core.messages import AIMessage
    from langchain_core.prompts import ChatPromptTemplate
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    code = b.document(r'code/C1/01_langchain_example\.py')
    assert media.digest(code.encode())==CODE
    alt = b.document(r'code/C1/02_llamaIndex_example\.py')
    lesson = b.document(r'docs/chapter1/03_get_start_rag\.md')
    assert 'content' in lesson.splitlines()[247] and 'LlamaIndex' in lesson.splitlines()[249]
    assert 'SimpleDirectoryReader' in alt and 'index.as_query_engine()' in alt
    path = 'data/C1/markdown/easy-rl-chapter1.md'
    assert all('../../'+path in src for src in [code,alt])
    chapter = b.document(re.escape(path))
    lines = chapter.splitlines()
    picked = [66,68,70,72]
    texts = [lines[i-1] for i in picked]
    assert all(label in t for label,t in zip(['羚羊','股票','雅达利','Pong'],texts))
    original = code.splitlines()
    def portion(lo,hi,env):
        exec(compile('\n'.join(original[lo-1:hi]),'C1-checked-lines','exec'),env)

    # In-memory rows; the upstream network calls and Unstructured reader are not invoked.
    class Axes(Embeddings):
        def __init__(self,promote):
            self.promote = promote

        def embed_documents(self,items):
            assert items==texts
            return [[1.,0.],[.8,.6],[.6,.8],[0.,1.]]

        def embed_query(self,q):
            assert q==original[67].split('"')[1]
            return [0.,1.] if self.promote else [1.,0.]

    cases = []
    for swap,expected in [(False,[66,68,70]),(True,[72,70,68])]:
        env = dict(embeddings=Axes(swap),InMemoryVectorStore=InMemoryVectorStore,
                   ChatPromptTemplate=ChatPromptTemplate,RecursiveCharacterTextSplitter=RecursiveCharacterTextSplitter,
                   docs=[Document(page_content=t,metadata={'source_line':i}) for i,t in zip(picked,texts)])
        portion(21,22,env)
        portion(32,33,env)
        portion(36,46,env)
        portion(68,72,env)
        found = [d.metadata['source_line'] for d in env['retrieved_docs']]
        assert found==expected
        context = '\n\n'.join(lines[n-1] for n in found)
        assert env['docs_content']==context
        formatted = env['prompt'].format(question=env['question'],context=context)
        assert formatted.count(context)==1 and env['question'] in formatted
        cases.append(dict(selected=found,context_sha256=media.digest(context.encode()),
                          prompt_sha256=media.digest(formatted.encode())))
    examples = ['试答',[{'type':'text','text':'试答'}],'']
    for value in examples:
        answer = AIMessage(content=value,response_metadata={'case':'local'})
        assert answer.content==value and answer.response_metadata=={'case':'local'}
    return dict(lines=picked,cases=cases,content_types=['str','list','empty_string'],
                models_loaded=False,packages={n:version(n) for n in ['numpy','langchain-core','langchain-text-splitters']})


def main():
    all_rows = [2103,*range(2107,2136),*range(2164,2194)]
    vector = [2165,2167,2185,2186,2190]
    b = MixedBatch(__file__,'all-in-rag-food-20261214',PRIOR,set(all_rows)-set(vector),vector,'svg',REPO)
    result = paths(b)
    result['retrieval'] = exercise(b)
    result['detached_helper'] = media.digest(Path(cache.__file__).read_bytes())
    fc = media.read(b.previous)['text_probe']
    assert sum(fc['categories'].values())==323 and fc['chunks']==1764
    result['log_counts_from_previous'] = [323,1764]
    b.finish_mixed(svg,result,expected_unique=41)


if __name__=='__main__':
    with cache.detached():
        main()
