"""Check the frozen retrieval loop on synthetic directions, plus media identity."""
from itertools import permutations
from pathlib import Path
import json
import re
import subprocess

import numpy as np

import systems_av_evidence as av
import systems_detached_media as cache
import systems_media_evidence as media
from systems_mixed_batch import MixedBatch

PRIOR = '9f5aea75309d07da9d25c76b3d23c7a64594f87bf124e97c19c14668a2458dd7'
REPO = 'datawhalechina/all-in-rag'
BASE = 'Extra-chapter/multimodal-embedding-omni-practice/'
BLOCK = '351f8db398c936a0cc586a718addd4e0bcda2e33bd3007685ed456aa8902ac37'


def replay(source, article):
    assert 'np.vstack([docs[0], docs[1], docs[2], docs[3], img1, img2, audio, video, pdf])' in source
    assert 'vectors = np.vstack([qv, corpus, fusion])' in source
    assert article.count('best_corpus_idx=3, score=0.7372') == 2
    printed = {int(k):float(score) for k,score in
               re.findall(r'^\s+(\d+)\s+\w+\s+(-?\d+\.\d{4})\s+',article,re.M)}
    assert set(printed) == set(range(1,11))
    order = sorted(range(1,10),key=printed.get,reverse=True)
    assert order == [3,2,6,4,5,7,8,9,1] and max(printed,key=printed.get) == 10

    # Only the reviewed, pinned NumPy comparison after all model calls.
    block = '\n'.join(source.splitlines()[79:97])
    assert media.digest(block.encode()) == BLOCK
    assert block.count('base[0]') == 2
    basis = np.eye(3)
    corpus = np.vstack([basis,-basis,[-1,-1,0],[-1,0,-1],[0,-1,-1]])
    trials = []
    for triple in permutations(range(3)):
        rounds = {f'R{k}':np.vstack([(k+1)*basis[ix],corpus,basis[ix]])
                  for k,ix in enumerate(triple,1)}
        observed = []
        for code in [block,block.replace('base[0]','other[0]')]:
            output = []
            env = dict(np=np,corpus=corpus,all_rounds=rounds,print=output.append)
            exec(compile(code,'fixed-comparison','exec'),env)
            observed.append([int(s.split('=')[1][0]) for s in output if s.startswith('best_')])
            assert np.allclose(env['aligned'],[0]+[1]*9+[0],rtol=0,atol=1e-15)
        expected = [int(np.argmax((row[0]/np.linalg.norm(row[0])) @
                        (corpus/np.linalg.norm(corpus,axis=1,keepdims=True)).T))+1
                    for row in rounds.values()]
        assert expected == [i+1 for i in triple]
        assert observed == [[expected[0]]*2,expected[1:]]
        trials.append(dict(by_query=expected,original_output=observed[0],current_query=observed[1]))
    return dict(block=BLOCK,reported_r1_order=order,synthetic_permutations=trials,
                dimensions=3,candidates=len(corpus),model_run=False)


def inspect(row, i):
    r = av.inspect_av(row)
    if i == 1754:
        assert r['video']['frames'] == 300 and 'audio' not in r
        r.update(thumbnail_frames=[0,299],stride=1,full_size=[0,155,299])
        return r
    assert i == 1753 and 'video' not in r
    raw = subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror',
        '-protocol_whitelist','file,pipe','-i',str(media.local(row)),'-map','0:a:0',
        '-ac','1','-ar','16000','-f','s16le','pipe:1'])
    assert media.digest(raw)==r['audio']['sha256']
    samples = np.frombuffer(raw,dtype='<i2').astype(float)/32768
    peaks = []
    for a in range(0,len(samples),32000):
        span = samples[a:a+32000]
        amp = np.abs(np.fft.rfft(span*np.hanning(len(span))))
        peaks.append(round(float(np.argmax(amp))*16000/len(span),2))
    assert len(peaks)==13 and peaks[0]==peaks[4]==263 and peaks[2]==peaks[6]==174.5
    r.update(window_samples=32000,hann_peak_hz=peaks,listening=False)
    return r


def main():
    b = MixedBatch(__file__,'llm-universe-easyrl-20261214',PRIOR,range(1766,1775),[1753,1754],'av',REPO)
    source = b.document(re.escape(BASE+'code/08_jina_embedding_omni.py'))
    evidence = replay(source,b.document(re.escape(BASE+'readme.md')))
    items = json.loads(b.document(r'data/C4/metadata/dragon\.json'))
    code = b.document(r'code/C3/work_multimodal_dragon_search\.py')
    whale = b.document(r'code/C3/01_bge_visualized\.py')
    assert all(whale.count(Path(b.corpus.media[i]['path']).name)==2 for i in [1773,1774])
    assert 'query_text = "悬崖上的巨龙"' in code and '"query.png"' in code
    assert [d['path'] for d in items]==['../../'+b.corpus.media[i]['path'] for i in range(1766,1772)]
    assert all(d['path'].split('/')[-1]!='query.png' for d in items)
    assert 'img.title, img.description' in code and 'img.location, img.environment' in code
    fields = ['title','description','location','environment']
    evidence['cliff_counts'] = [sum(d[f].count('悬崖') for f in fields) for d in items]
    assert evidence['cliff_counts']==[3,0,0,0,0,0]
    evidence['helpers'] = {Path(m.__file__).name:media.digest(Path(m.__file__).read_bytes()) for m in [cache,av]}
    b.finish_mixed(lambda i,raw:inspect(b.corpus.media[i],i),evidence,expected_unique=11)


if __name__=='__main__':
    with cache.detached():
        main()
