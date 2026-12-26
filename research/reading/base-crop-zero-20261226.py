"""Review edge geometry on the frozen PDF, then recompute ZeRO Table 1. No training or downloads."""
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

import pymupdf

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
SRC=ROOT/'.references/datawhalechina/base-llm'
BASE='base-llm测试版.pdf'
LESSON='docs/chapter13/02_deepspeed.md'
PAPER=ROOT/'.references/training-systems-sharding/zero-1910.02054v3.pdf'
RECORD=ROOT/'research/manifests'/(SELF.stem+'.json')
FIGURES={88,129,130,216,575}
MATH={32,51,52,180,342,400,411,413}
D=Decimal


def digest(f):
    return sha256(f.read_bytes()).hexdigest()


def frozen():
    m=json.loads((RECORD.parent/'datawhalechina--base-llm.json').read_bytes())
    assert m['commit']=='b46efecd456cde9b3b0a572d289996dd106a1425'
    by_name={p['path']:p for p in m['files']}
    sources={}
    for name in (BASE,LESSON):
        raw=(SRC/name).read_bytes()
        assert by_name[name]['bytes']==len(raw)
        assert sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==by_name[name]['blob_sha']
        sources[name]=digest(SRC/name)
    assert digest(PAPER)=='c531734c7d9ee647fda9b4f0e1a6abd6d58ad34e862bc945451b09032be3167e'
    return dict(revision=m['commit'],sources=sources,paper_sha256=digest(PAPER))


def rounded(box):
    return tuple(round(v) for v in box)


def edges(doc):
    # A drawing command may be clipped intentionally. A box crossing an edge is only a lead.
    by_page={}
    for n,page in enumerate(doc,1):
        r=page.rect
        by_page[n]=[(k,rounded(b)) for k,b,*_ in page.get_bboxlog()
                    if max(-b[0],-b[1],b[2]-r.width,b[3]-r.height)>1]
    common=set.intersection(*(set(a) for a in by_page.values()))
    assert len(common)==14 and {k for k,b in common}=={'fill-image'}
    assert all(set(a)&common==common and all(a.count(k)==1 for k in common) for a in by_page.values())
    extra={i:[p for p in a if p not in common] for i,a in by_page.items()}
    flagged={i for i,a in extra.items() if a}
    assert flagged==MATH|FIGURES
    details=[]
    for n in sorted(flagged):
        page=doc[n-1]
        rows=extra[n]
        counts=Counter(k for k,b in rows)
        if n in MATH:
            assert counts['ignore-text']==counts['fill-path'] and len(counts)==2
        else:
            assert all(k.endswith('-path') and b[2]>page.rect.width and b[0]>0 for k,b in rows)
        first=None
        clips={}
        for row in page.get_drawings(extended=True):
            level=row['level']
            clips={k:v for k,v in clips.items() if k<level}
            if row['type']=='clip':
                clips[level]=row['scissor']
                continue
            a=row.get('rect')
            if a is None or max(-a.x0,-a.y0,a.x1-page.rect.width,a.y1-page.rect.height)<=1:
                continue
            first=dict(geometry=rounded(a),clips=[rounded(clips[i]) for i in sorted(clips)])
            break
        assert first and first['clips']
        tr=page.get_texttrace()
        right={str(k):round(max(t['bbox'][2] for t in tr if t['type']==k),2) for k in {t['type'] for t in tr}}
        assert right['0']<page.rect.width and set(right)<={'0','3'}
        details.append(dict(page=n,counts=counts,first=first,rightmostByType=right))
    return dict(pages=len(doc),sharedImageBoxes=sorted(b for k,b in common),
                extra=sum(map(len,extra.values())),details=details)


def paper_values(pdf):
    # Layout extraction can mix lines across columns. Use word coordinates on page 11.
    lines=defaultdict(list)
    for x,y,x2,y2,text,*_ in pdf[10].get_text('words'):
        if 120<y<192 and re.fullmatch(r'\d+(?:\.\d+)?',text):
            lines[round(y)].append((x,text))
    table={}
    for y,line in sorted(lines.items()):
        dp,*nums=[text for x,text in sorted(line)]
        assert len(nums)==9 and int(dp) not in table
        table[int(dp)]=nums
    assert list(table)==[1,4,16,64,256,1024]
    assert table[64][-1]=='250' and table[1024][-1]=='15.6'
    return table


def handout_values(pdf):
    md=(SRC/LESSON).read_text('utf8').splitlines()
    assert 'DP=64' in md[157] and '16GB' in md[157] and '实测' in md[159] and '15.6 GB' in md[194]
    table={}
    for row in re.findall(r'<tr>(.*?)</tr>','\n'.join(md[160:191]),re.S):
        cells=[re.sub('<[^>]+>','',s).strip() for s in re.findall(r'<td[^>]*>(.*?)</td>',row)]
        if cells and cells[0]!='DP (GPUs)':
            assert len(cells)==4
            table[int(cells[0])]=[t.strip() for c in cells[1:] for t in c.split('/')]
    assert list(table)==[1,64,1024]
    page=pdf[412].get_text()
    for dp,row in table.items():
        assert len(row)==9
        assert str(dp)+'\n'+'\n'.join(' / '.join(row[j:j+3]) for j in (0,3,6)) in page
    return table


def check_cells(table):
    summary=Counter()
    examples=[]
    data=[]
    for dp,nums in table.items():
        for j,s in enumerate(nums):
            p=[D('7.5'),D(128),D(1000)][j//3]
            z=j%3
            # GB, with p in billions of parameters
            x=p*([4,2,0][z]+D([12,14,16][z])/dp)
            unit=D(1000 if s.endswith('TB') else 1)
            printed=D(s.removesuffix('TB'))
            nearest=(x/unit).quantize(printed,rounding=ROUND_HALF_UP)
            kind='exact' if printed*unit==x else 'rounded' if nearest==printed else 'other'
            summary[kind]+=1
            if kind=='other':
                assert 0<x-printed*unit<1 and unit==1
                examples.append([dp,str(p),z+1,str(x),s])
            data.append([dp,str(p),z+1,str(x)])
    return dict(comparisons=summary,other=examples,formulaDigest=sha256(json.dumps(data).encode()).hexdigest())


def render():
    views={}
    (ROOT/'tmp/pdfs').mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=ROOT/'tmp/pdfs') as tmp:
        for name,groups in [(SRC/BASE,[({342,400,411,413},770),({32,51,52,180},763),({88,129,130},824),
                                      ({216,575},845)]),(PAPER,[({11},1189),({17},982)])]:
            for pages,scale in groups:
                for n in sorted(pages):
                    stem=Path(tmp)/'page'
                    subprocess.run(['pdftoppm','-f',str(n),'-l',str(n),'-singlefile','-scale-to',str(scale),
                                    '-png',name,stem],check=True,capture_output=True)
                    views[name.name+'#'+str(n)]=[scale,digest(stem.with_suffix('.png'))]
    assert len(views)==15
    return views


def main():
    report=frozen()
    with pymupdf.open(SRC/BASE) as book,pymupdf.open(PAPER) as paper:
        assert len(book)==600 and len(paper)==24
        report['library']=pymupdf.__version__
        report['edgeInspection']=edges(book)
        report['zero']=check_cells(paper_values(paper))
        report['chapter']=check_cells(handout_values(book))
    report['renders']=render()
    report['program']=digest(SELF)
    encoded=(json.dumps(report,indent=2,ensure_ascii=False)+'\n').encode()
    if RECORD.exists():
        assert RECORD.read_bytes()==encoded
    else:
        RECORD.write_bytes(encoded)
    print(report['edgeInspection']['extra'],report['zero'],report['chapter'])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    main()
