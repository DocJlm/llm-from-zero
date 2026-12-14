"""Recompute arithmetic from screenshots, compare archived responses, and close only one pending cohort."""
from collections import Counter
from decimal import Decimal, ROUND_DOWN
import json
import re

from systems_image_batch import ImageBatch, SELF
from systems_media_evidence import digest, rows, D

PRIOR='8d3ebbaa93f4d2489a048afafcbd5cc6dffb515409c57ee066d96a3ad479187e'
IDS=[*range(967,991),993,994,998,999]


def arithmetic(batch):
    for family in ['gemma4','qwen3.5']:
        prefix='models_amd/'+re.escape(family)+r'/\d-'
        for name in ['lm-studio','vllm','ollama','llamacpp']:
            page=batch.document(prefix+name+'-rocm7-deploy.md')
            assert not re.search(r'!\[|<img|images/',page,re.I)
            if name=='llamacpp':
                assert '.usage.completion_tokens / (.timings.predicted_ms / 1000)' in page
            if name=='ollama':
                assert '.eval_count, .eval_duration' in page and 'duration=$1/1e9' in page
            if name=='vllm' and family=='qwen3.5':
                assert 'scale=2; $tokens / $duration' in page
                assert page.index('start=$(date')<page.index('response=$(curl')<page.index('end=$(date')
    # Manual readings of the five time displays. No request was sent by this check.
    trials=[]
    for row,elapsed,rate in [
        (969,'16.866972899','30.35'), (970,'15.875964223','32.25'),
        (971,'17.185501537','29.79'), (972,'15.919466305','32.16'), (973,'15.621701663','32.77')]:
        speed=Decimal(512)/Decimal(elapsed)
        assert speed.quantize(Decimal('.01'),rounding=ROUND_DOWN)==Decimal(rate)
        trials.append(dict(row=row,completion=512,seconds=elapsed,shown=rate,quotient=str(speed)))
    ns=dict(total=8143598687,load=69034470,prompt=28892651,eval=7999162966)
    speeds={k:format(300*10**9/ns[k],'.2f') for k in ['eval','total']}
    assert speeds=={'eval':'37.50','total':'36.84'}
    return dict(client=trials,ollama=dict(row=978,ns=ns,completion=300,prompt=17,per_second=speeds),
                missing_source_link=list(range(967,990)))


def json_examples(text):
    output={}
    for match in re.finditer(r'^```json\s*\n([\s\S]*?)^```',text,re.M):
        line=text.count('\n',0,match.start())+1
        content=match[1]
        output[line]=(content,json.loads(content))
    return output


def ascend(batch):
    a,b,c,d=[batch.document(r'models_ascend/'+suffix) for suffix in
             [r'qwen3\.5/3\.6/01-.*\.md',r'qwen3/02-.*\.md',r'qwen3/01-.*\.md',r'qwen3/03-.*\.md']]
    a1,b1,mind,sg=map(json_examples,[a,b,c,d])
    assert set(a1)==set(b1)=={235,283,358} and set(mind)=={124,152} and set(sg)=={128,157}
    old,new='Qwen3-8B','Qwen3.6-35B-A3B'
    reused=[]
    for line in (235,283,358):
        before,x=b1[line]
        after,y=a1[line]
        assert before!=after and before==after.replace(new,old)
        keys=[k for k in x if x[k]!=y[k]]
        assert keys==(['data'] if line==235 else ['model'])
        reused.append(dict(line=line,changed=keys,first=digest(before.encode()),second=digest(after.encode())))
    same=a.splitlines()[426]
    assert same==b.splitlines()[426] and "model='Qwen3-8B'" in same
    counts=[]
    for line,z in [(283,a1),(358,a1),(152,mind),(157,sg)]:
        item=z[line][1]
        usage=item['usage']
        p,g,t=[usage[k] for k in ('prompt_tokens','completion_tokens','total_tokens')]
        assert p+g==t
        counts.append(dict(line=line,model=item['model'],prompt=p,completion=g,total=t))
    run=mind[152][1]
    sizes=[len(x) for x in [run['usage']['queue_wait_time'],run['decode_time_arr']]]
    assert sizes==[373,372] and all(type(i) is int for i in run['decode_time_arr'])
    assert '--port 30000' in d.splitlines()[109] and ':30000/v1/' in d.splitlines()[146]
    assert ':3000/v1' in d.splitlines()[195]
    return dict(normalized_pairs=reused,verbatim=dict(line=427,model=old,sha256=digest(same.encode())),
                tokens=counts,mindie_lengths=dict(queue_wait=sizes[0],decode=sizes[1]),
                sglang_ports=dict(command=30000,curl=30000,python=3000))


def pending_cohort(batch):
    files=[*batch.ledgers,batch.ledger]
    table=batch.corpus.media
    ids=[r['row'] for file in files for r in rows(D/file) if table[r['row']]['repository']==SELF]
    expected={i for i,r in table.items() if r['repository']==SELF and r['reading_status']=='unrecorded'}
    assert len(ids)==len(expected)==807 and set(ids)==expected
    status=Counter(r['reading_status'] for r in table.values() if r['repository']==SELF)
    partial=[i for i,r in table.items() if r['repository']==SELF and r['reading_status']=='partial']
    assert partial==[151,152,398]
    paths={table[i]['path'] for i in expected}
    other=[p for (repo,p),r in batch.corpus.documents.items() if repo==SELF and r['reading_status']=='unrecorded'
           and p not in paths]
    assert len(other)==16
    return dict(original=status,covered_paths=len(ids),distinct_blobs=len({table[i]['blob_sha'] for i in ids}),
                partial_unchanged=partial,outside_media=other,changed_original_status=False)


if __name__=='__main__':
    batch=ImageBatch(__file__,'self-phi4-20261214',PRIOR,IDS)
    report=dict(amd=arithmetic(batch),ascend=ascend(batch),cohort=pending_cohort(batch),
                external_services_called=False)
    batch.finish(report,expected_unique=26)
