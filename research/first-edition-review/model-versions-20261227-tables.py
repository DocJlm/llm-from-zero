"""Compare selected published numbers at specific PDF revisions. Write no PDF or extracted text."""
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from urllib.request import Request, urlopen
import json
import re
import sys
import time

SELF = Path(__file__).resolve()
PAIRS = [('2605.06548', 1, 3), ('2511.10647', 1, 2), ('2607.25857', 2, 3)]


def table(text):
    data = {}
    names = ['DUSt3R','Fast3R','MapAnything','Pi3','VGGT','DA3-Giant','DA3-Large','DA3-Base','DA3-Small']
    for name in names:
        found = re.findall(r'\b'+name+r'\s+\d[.]\d+B\s+((?:[\d.]+\s+){10})', text)
        assert len(found) == 1, (name,len(found))
        data[name] = list(map(Fraction, found[0].split()))
    return data


def wins(a, b):
    counts = [0, 0]
    for i, values in enumerate(zip(*a.values(), strict=True)):
        # DTU reconstruction reports Chamfer distance. Both pose conditions are lower-is-better.
        sign = -1 if i in [14,15] else 1
        column = [v*sign for v in values]
        reference = max(column[:5])
        counts[0] += column[5] > reference
        counts[1] += max(column[5:]) > reference
    def gain(positions):
        scores = [(a['DA3-Giant'][j]-a['VGGT'][j])/a['VGGT'][j]*(-1 if j==14 else 1)
                  for j in positions]
        return round(100*float(sum(scores)/len(scores)),1)
    assert counts == b
    assert (gain(range(0,10,2)),gain(range(10,20,2))) == (44.3,25.1)
    return dict(giant=counts[0],family=counts[1],auc3=gain(range(0,10,2)),withoutPose=gain(range(10,20,2)))


def compare(log, pages):
    flat = {k:[' '.join(s.replace('\u00ad','').split()) for s in texts] for k,texts in pages.items()}
    summary = {}
    for n, v, w in PAIRS:
        a,b = [flat[f'{n}v{j}'] for j in (v,w)]
        assert [len(a),len(b)] == [log[f'{n}v{j}']['pages'] for j in (v,w)]
        summary[n]=[i for i,(x,y) in enumerate(zip(a,b),1) if x==y]
    old, new = [], []
    for tag, output in [('2511.10647v1',old),('2511.10647v2',new)]:
        a,b = [table(flat[tag][page-1]) for page in (14,15)]
        output.append({k: a[k]+b[k] for k in a})
    original, revised = old[0], new[0]
    changes = [(k,i+1,float(x),float(y)) for k in original
               for i,(x,y) in enumerate(zip(original[k],revised[k],strict=True)) if x!=y]
    assert changes == [('DUSt3R',6,74.3,71.6), ('Fast3R',6,79.1,83.0), ('Pi3',6,94.9,94.8), ('VGGT',6,99.8,85.3)]
    cola=flat['2605.06548v3']
    assert 'H.6 Fixed vs.' in flat['2605.06548v1'][75] and 'H.7 Fixed vs.' in cola[78]
    assert 'H.6 Additional Evaluations' in cola[75]
    cells=re.findall(r'\b([\d.]+B) (C[12]) (\d+\.\d+) (\d+\.\d+) (\d+\.\d+)',cola[76])
    assert [(r[0],r[1]) for r in cells]==[(size,c) for size in ['1B','1.8B','7B'] for c in ('C1','C2')]
    gap = [str(Decimal(s[-1])-max(map(Decimal,s[2:4]))) for s in cells]
    assert gap==['2.3','2.4','3.3','4.1','3.4','4.3']
    return dict(files=log,equalTextPages=summary,da3=dict(changes=changes,v1=wins(original,[17,18]),
                v2=wins(revised,[18,19])),colaMargins=gap)


def review():
    import fitz
    files, text = {}, {}
    for n,v,w in PAIRS:
        for j in (v,w):
            if files:
                time.sleep(3.6)
            key = f'{n}v{j}'
            url = 'https://arxiv.org/pdf/'+key
            req = Request(url, headers={'User-Agent':'llm-from-zero/1.0 (revision review)'})
            with urlopen(req,timeout=75) as r:
                data = r.read(64_000_001)
                assert r.status == 200 and len(data)<=64_000_000 and data.startswith(b'%PDF')
            with fitz.open(stream=data,filetype='pdf') as doc:
                files[key] = dict(request=url,bytes=len(data),sha256=sha256(data).hexdigest(),pages=len(doc))
                text[key] = [s.get_text('text',sort=True) for s in doc]
    return compare(files,text)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    assert sys.argv[1:]==['--verify-online']
    assert review() == json.loads(SELF.with_suffix('.json').read_bytes())
    print('versions verified')
