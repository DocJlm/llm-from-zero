"""Compare the version labels in model lessons to a dated arXiv metadata snapshot.

Use the 14 original PDFs as <id>v<version>.pdf. No network, inference, or
reading credit. Numeric checks concern selected passages only.
"""
from collections import defaultdict
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import unicodedata


SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
PIN='0c3f713b8b94502ca9ab081d367c033104253bfc'
PAGES={'2602.11298':(3,4),'2603.25551':(6,),'2607.25857':(9,10),
       '2303.08774':(1,2,3),'2601.03267':(5,),'2306.04751':(4,),'2311.10702':(1,)}


def checksum(data):
    return sha256(data).hexdigest()


def compare_index(snapshot):
    catalog=subprocess.check_output(['git','show',PIN+':docs/.vitepress/theme/data/catalog.json'],cwd=ROOT)
    articles=[m for m in json.loads(catalog) if m['kind']=='model']
    assert len(articles)==103
    sources=[s['url'] for m in articles for s in m['sources']]
    assert len(sources)==455 and len(set(sources))==440
    references=defaultdict(list)
    for article in articles:
        for i,s in enumerate(article['sources'],1):
            if 'arxiv.org/' not in s['url']:
                continue
            m=re.fullmatch(r'https://arxiv.org/(?:html|pdf|abs)/(\d+\.\d+)(v\d+)',s['url'])
            assert m,s
            references[m[1]].append([article['id'],i,m[2]])
    versions={key:v for key,v,date in snapshot}
    assert len(versions)==len(snapshot)==len(references)==116 and versions.keys()==references.keys()
    pairs={}
    dated={}
    for k,rows in references.items():
        current=versions[k]
        assert all(int(n[1:])<=int(current[1:]) for _,_,n in rows)
        if any(v!=current for _,_,v in rows):
            (pairs if any(v==current for _,_,v in rows) else dated)[k]=rows
    assert len(pairs)==4 and set(dated)==set(PAGES)
    assert sum(len(a) for a in references.values())==126
    return dict(pin=PIN,catalog=checksum(catalog),lessons=len(articles),positions=len(sources),
                distinctURLs=len(set(sources)),arxivPositions=126,ids=len(versions),
                alreadyPaired=pairs,earlierOnly=dated)


def inspect(path,stem):
    target=path/(stem+'.pdf')
    pdf=target.read_bytes()
    assert pdf.startswith(b'%PDF-')
    data=subprocess.check_output(['pdftotext','-layout','-enc','UTF-8',str(target),'-'])
    assert stem.encode() in data
    pieces=data.replace(b'\r\n',b'\n').split(b'\f')
    if not pieces[-1].strip():pieces.pop()
    targets=PAGES[stem.split('v')[0]]
    text={i:' '.join(unicodedata.normalize('NFKC',pieces[i-1].decode('utf8','replace')).split()) for i in targets}
    pages={str(i):dict(sha256=checksum(t.encode()),replacementChars=t.count('\ufffd')) for i,t in text.items()}
    return dict(bytes=len(pdf),sha256=checksum(pdf),pageCount=len(pieces),selected=pages),text


def verify(k,a,b):
    if k=='2603.25551':
        for side,sign in ((a,'−'),(b,'+')):
            line=side[6]
            assert 'Gaussian noise (x0)' in line and '∆t = 1/8' in line and 'α = 1.2' in line
            assert f'xt{sign}∆t = xt {sign} vt · ∆t (5)' in line
        assert a[6].replace('xt−∆t = xt − vt','xt+∆t = xt + vt')==b[6]
    elif k=='2602.11298':
        assert a[3]==b[3] and a[4].replace('decection','detection')==b[4]
        assert '750' in b[4] and '8192' in b[4] and '12.5' in b[3]
    elif k=='2607.25857':
        assert a==b and 'Ministral-3B-Base' in b[9] and 'Pixtral' in b[9]
    elif k=='2601.03267':
        assert a==b
        for src,dst in [('GPT-4o','main'),('GPT-4o-mini','main-mini'),('OpenAI o3','thinking'),
                        ('OpenAI o4-mini','thinking-mini'),('GPT-4.1-nano','thinking-nano'),
                        ('OpenAI o3 Pro','thinking-pro')]:
            assert src+' gpt-5-'+dst in b[5]
    elif k=='2303.08774':
        for side in (a,b):
            assert 'image and text' in side[1] and 'RLHF' in side[2]
            assert 'model size' in side[2] and 'hardware' in side[2] and 'training compute' in side[2]
        assert a[3]==b[3]
    elif k=='2306.04751':
        for side in (a,b):
            assert 'Human data mixture' in side[4] and 'Human+GPT data mixture' in side[4]
            assert 'GPT4-Alpaca' in side[4] and 'Code-Alpaca' in side[4] and 'ShareGPT' in side[4]
        assert 'TÜLU-1.1' not in a[4] and 'TÜLU-1.1' in b[4]
    elif k=='2311.10702':
        assert 'LLAMA-2' in b[1] and 'TÜLU 2+DPO' in b[1]
        assert a[1].replace('2311.10702v1','2311.10702v2').replace('17 Nov 2023','20 Nov 2023')==b[1]
    else:
        raise AssertionError(k)


def example():
    x,step=Fraction(1,5),Fraction(1,8)
    alpha=Fraction(6,5)
    conditioned,empty=Fraction(-1,2),Fraction(-1,4)
    v=alpha*conditioned+(1-alpha)*empty
    assert v==Fraction(-11,20) and step*v==Fraction(-11,160)
    assert x+step*v==Fraction(21,160) and x-step*v==Fraction(43,160)
    assert x+step*v-step*v==x
    return dict(x=str(x),delta=str(step),guided=str(v),forward=str(x+step*v),
                reversedSignAtSameStart=str(x-step*v),modelCalls=0)


def check(path,snapshot):
    coverage=compare_index(snapshot)
    inventory={}
    heads={key:v for key,v,date in snapshot}
    for key,cites in sorted(coverage['earlierOnly'].items()):
        lesson,pos,early=cites[0]
        ids=[key+early,key+heads[key]]
        texts=[]
        for stem in ids:
            inventory[stem],t=inspect(path,stem)
            texts.append(t)
        verify(key,*texts)
    return dict(coverage=coverage,files=inventory,example=example(),
                extraction=subprocess.run(['pdftotext','-v'],capture_output=True).stderr.decode().splitlines()[0],
                scope='version headers and selected pages only; no additional full reading claimed')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    record=json.loads(SELF.with_suffix('.json').read_bytes())
    assert record['script']==checksum(SELF.read_bytes())
    snapshot=record['arxiv']
    assert compare_index(snapshot)==record['evidence']['coverage'] and example()==record['evidence']['example']
    if len(sys.argv)==2:
        assert check(Path(sys.argv[1]),snapshot)==record['evidence']
    print('metadata and calculation checked',len(snapshot),'checked PDFs',14 if len(sys.argv)==2 else 0)
