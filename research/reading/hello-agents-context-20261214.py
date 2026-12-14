"""Measure a local serialized catalogue under explicit selection and pagination rules."""
from fractions import Fraction
import json
import os
from pathlib import Path
import tempfile

import tiktoken

import hello_agents_sources as refs
import systems_detached_media as cache
import systems_media_evidence as media
from systems_image_batch import ImageBatch


PRIOR = '15f0de58aac4780ce3ec0b4e79bcdf948cbfd84a912ecd8582874fa300156a8f'
VOCAB = '223921b76ee99bde995b7ff738513eef100fb51d18c93597a113bcffe865b2a7'


def measurements():
    root = Path(os.environ.get('TIKTOKEN_CACHE_DIR',Path(tempfile.gettempdir())/'data-gym-cache'))
    assert root.is_dir() and os.environ.get('TIKTOKEN_CACHE_DIR')!=''
    assert media.digest((root/'9b5ad71b2ce5302211f9c61530b329a4922fc6a4').read_bytes())==VOCAB
    os.environ['TIKTOKEN_CACHE_DIR'] = str(root)
    enc = tiktoken.get_encoding('cl100k_base')
    assert tiktoken.__version__=='0.12.0'

    def item(i):
        return dict(name=f'shelf_{i:03}',description=f'按书号查询第{i}号书架。缺书时返回空列表。',
                    inputSchema=dict(type='object',properties=dict(book=dict(type='string',description='书号')),
                                     required=['book'],additionalProperties=False))

    def count(rows):
        raw = json.dumps(dict(tools=rows),ensure_ascii=False,separators=(',',':'))
        ids = enc.encode_ordinary(raw)
        assert enc.decode(ids)==raw
        return dict(tokens=len(ids),serialized_sha256=media.digest(raw.encode()))

    result = []
    for n in (10,50,100):
        rows = [item(i+1) for i in range(n)]
        pages = [rows[i:i+10] for i in range(0,n,10)]
        assert [r for page in pages for r in page]==rows
        compact = [dict(name=r['name'],description=r['description']) for r in rows]
        full = count(rows)
        short = count(compact)
        pages_separate = sum(count(p)['tokens'] for p in pages)
        assert pages_separate>=full['tokens']
        crossed = None
        samples = []
        for k in range(1,n+1):
            selected = count(rows[:k])
            total = short['tokens']+selected['tokens']
            if crossed is None and total>=full['tokens']:
                crossed = k
            if k in {1,2,n//2,n}:
                samples.append(dict(k=k,definitions=selected,combined=total))
        assert 2<crossed<=n and samples[-1]['combined']>full['tokens']
        result.append(dict(n=n,full=full,compact=short,page_sum=pages_separate,
                           first_non_saving=crossed,samples=samples))
    return dict(vocab_sha256=VOCAB,encoding=enc.name,version=tiktoken.__version__,scenarios=result)


def main():
    b = ImageBatch(__file__,'hello-agents-travel-20261214',PRIOR,
                   [*range(2246,2259),*range(2285,2316)],repo=refs.REPO)
    assert [i for i in b.ids if not b.corpus.media[i].get('source_references')]==[2255]
    assert 'tools/list' in b.document(r'Extra-Chapter/Extra05-.+\.md')
    assert 'TOOL_OUTPUT_MAX_LINES = 2000' in b.document(r'Extra-Chapter/Extra09-.+\.md')
    assert 5000+3000+1000==9000
    assert 300+3000+500+800==4600
    assert sum([0.5,1.,2.5,1.])==5
    comparisons = [(30000,9000),(16000,4600),(16000,500)]
    saved = [Fraction((full-part)*100,full) for full,part in comparisons]
    assert saved==[70,Fraction(285,4),Fraction(775,8)]
    test = measurements()
    print([(s['n'],s['full']['tokens'],s['page_sum'],s['compact']['tokens'],s['samples'][1]['combined'],
            s['first_non_saving']) for s in test['scenarios']])
    b.finish(dict(local=test,illustrative=[dict(before=x,after=y,saved_percent=float(z))
                                        for (x,y),z in zip(comparisons,saved)],
                  helpers={m.__name__:refs.provenance(m) for m in [cache,refs]}),expected_unique=44)


if __name__=='__main__':
    with cache.detached(),refs.linked():
        main()
