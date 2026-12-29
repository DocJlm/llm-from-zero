"""Compare three frozen chapter 4 notebook sections. No notebook evaluation."""
import ast
from argparse import ArgumentParser
from hashlib import sha256,sha1
import json
import math
from pathlib import Path
import re
from urllib.request import urlopen

HERE=Path(__file__).resolve()
ROOT=HERE.parents[2]
MAN=ROOT/'research/manifests'
REPO='datawhalechina/llms-from-scratch-cn'
PIN='0c6bdb805bfc7b5bd5f23b641daf81d126e16c25'
HF='753d61104116eefc8ffc977327b441ee0c8d599f'
OUT=MAN/(HERE.stem+'.json')
CODE='Codes/ch04/01_main-chapter-code/'
TRANS='Translated_Book/ch04/'
FIGURES=['iterative-gen','generate-text','iterative-generate']
HF_DIGESTS={'utils.py':'55fd5c50aa785e226afa03e4507b8d27c0328714c0bd048bc60af9e8813a1173',
            'logits_process.py':'6481506629ff6f021157e893fc64c4e7b5b06a72072771809d679387cb54a4b1'}


def sha(data):
    return sha256(data).hexdigest()


def get(url):
    with urlopen(url,timeout=30) as response:
        assert response.status==200
        return response.read(1_000_000)


def source(cell):
    return ''.join(cell['source'])


def code(cell):
    assert cell['cell_type']=='code'
    return ast.dump(ast.parse(source(cell)))


def inventory(fetch):
    frozen=json.loads((MAN/'datawhalechina--llms-from-scratch-cn.json').read_bytes())
    assert frozen['commit']==PIN and frozen['repository']==REPO
    listed={x['path']:x for x in frozen['files']}
    prior=json.loads((MAN/'datawhale-notebooks-20261227.json').read_bytes())['sources'][REPO]
    assert prior['commit']==PIN
    table={x['path']:x for x in prior['files']}
    inputs={}
    def verify(key,raw):
        meta=listed[key]
        blob=sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
        assert meta['bytes']==len(raw) and meta['blob_sha']==blob
        inputs[key]=dict(bytes=len(raw),git=blob,sha256=sha(raw))
    def read_book(key):
        raw=(ROOT/'.references'/REPO/key).read_bytes()
        verify(key,raw)
        assert table[key]['sha256']==sha(raw)
        inputs[key]['prior']=table[key]['notes']
        return json.loads(raw)['cells']
    zh=read_book(TRANS+'4.7 生成文本.ipynb')
    en=read_book(TRANS+'4.6 编码GPT模型.ipynb')[16:30]
    main=read_book(CODE+'ch04.ipynb')
    assert len(zh)==len(en)==14 and len(main)==92
    pairs=[(5,83),(8,87),(9,88),(11,90)]
    assert [i for i,c in enumerate(zh) if c['cell_type']=='code']==[i for i,_ in pairs]
    for i,cell in enumerate(zh):
        assert cell['cell_type']==en[i]['cell_type']
        if cell['cell_type']=='code':
            assert cell['source']==en[i]['source']
    for i,j in pairs:
        assert zh[i]['outputs']==en[i]['outputs']==main[j]['outputs']
        assert code(zh[i])==code(main[j]).replace("'ctx_len'","'context_length'")
    assert 'ctx_len' in source(main[88]) and 'context_length' in source(zh[9])
    assert '4.4812' in source(main[86]) and '0.0012' in str(main[86]['outputs'])
    cfg=ast.literal_eval(ast.parse(source(main[8])).body[0].value)
    assert cfg['vocab_size']==50257 and cfg['ctx_len']==1024
    assert 'get_encoding("gpt2")' in source(main[13])
    assert 'torch.softmax(logits' in source(main[83]) and 'torch.argmax(probas' in source(main[83])
    assert 'torch.cat(' in source(main[83]) and 'break' not in source(main[83])
    out=''.join(main[88]['outputs'][0]['text'])
    sequence=[int(x) for x in re.findall(r'\d+',out.split('Output length:')[0])]
    assert len(sequence)==10 and sequence[:4]==[15496,11,314,716] and sequence[4]==27018
    for f,(i,j) in enumerate([(2,80),(4,82),(6,84)]):
        name='figures/'+FIGURES[f]+'.webp'
        assert name in source(main[j])
        for item in [zh[i],en[i]]:
            assert f'ch04_compressed/{16+f}.webp' in source(item)
        if fetch:
            key=CODE+name
            verify(key,get(f'https://raw.githubusercontent.com/{REPO}/{PIN}/{key}'))
    if fetch:
        for key,expected in HF_DIGESTS.items():
            raw=get(f'https://raw.githubusercontent.com/huggingface/transformers/{HF}/src/transformers/generation/{key}')
            assert sha(raw)==expected
            lines=raw.decode().splitlines()
            probes=({2688:'def _sample(',2802:'dtype=torch.float32',2805:'next_token_scores = logits_processor',
                     2829:'softmax(next_token_scores',2833:'argmax(next_token_scores',2844:'stopping_criteria('}
                    if key=='utils.py' else {293:'scores / self.temperature',521:'cumulative_probs <=',579:'scores < torch.topk'})
            for lineno,word in probes.items():
                assert word in lines[lineno-1]
    else:
        for name in FIGURES:
            key=CODE+'figures/'+name+'.webp'
            item=json.loads(OUT.read_bytes())['inputs'][key]
            assert item['git']==listed[key]['blob_sha'] and item['bytes']==listed[key]['bytes']
            inputs[key]=item
    # Values transcribed from the figure. Allow half a last decimal place in either direction.
    low,high=-.4929,2.4812
    ratio_low=(2000-5)/(10+5)  # In units of 0.00001.
    ratio_high=math.exp(high-low+.0001)
    assert ratio_high<20<ratio_low==133
    return dict(program=sha(HERE.read_bytes()),commit=PIN,inputs=inputs,cellPairs=[[i,i+16,j] for i,j in pairs],
                firstNew=sequence[4],additionalTokens=len(sequence)-4,columns=cfg['vocab_size'],last=cfg['vocab_size']-1,
                displayedLast=50257,illustratedFirst=257,ratioFromLogitsUpperBound=round(ratio_high,6),
                ratioFromProbabilitiesLowerBound=round(ratio_low,6),transformers=HF,files=HF_DIGESTS,
                countChange=0,ranUpstream=False)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    cli=ArgumentParser()
    cli.add_argument('--fetch',action='store_true')
    cli.add_argument('--record',action='store_true')
    args=cli.parse_args()
    data=inventory(args.fetch)
    if args.record:
        assert args.fetch and not OUT.exists()
        OUT.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
    assert data==json.loads(OUT.read_bytes())
    print('sources',len(data['inputs']),'cells',data['cellPairs'],'ratios',data['ratioFromLogitsUpperBound'],
          data['ratioFromProbabilitiesLowerBound'],'fetched figures and Transformers',args.fetch)
