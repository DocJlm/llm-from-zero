"""Reconstruct plotted values from the two resource examples' tick locations and visible marks."""
from hashlib import sha256
from pathlib import Path
import csv
import json
import xml.etree.ElementTree as ET

HERE=Path(__file__).resolve()
ROOT=HERE.parents[2]
PUBLIC=ROOT/'docs/public'
POOL=PUBLIC/'labs/133-index-pool'
INPUTS=[PUBLIC/'images/training/first-lm-loss.svg',POOL/'gate-results.svg',
        ROOT/'labs/30-first-lm-training/outputs/formal-20260920/evaluation.csv',
        POOL/'training-summary-v1.json',ROOT/'docs/.vitepress/theme/data/indexpool-positions.json']


def ticks(ax, dim):
    found=[]
    for group in ax.findall('.//{*}g'):
        if group.get('id','').startswith(dim+'tick_'):
            point,=group.findall('.//{*}use')
            name=''.join(t.text for t in group.findall('.//{*}text'))
            found.append((name,float(point.get(dim))))
    assert len(found)>1
    return found


def axis(ax, dim):
    marks=[(float(value),px) for value,px in ticks(ax,dim)]
    low, start=marks[0]
    high, end=marks[-1]
    assert low<high and (start<end)==(dim=='x')
    def inverse(coord):
        return low+(coord-start)*(high-low)/(end-start)
    assert all(abs(inverse(px)-v)<1e-6 for v,px in marks)
    return inverse


def points(group):
    tokens=group.find('./{*}path').get('d').split()
    if tokens[-1]=='z':
        tokens.pop()
    assert tokens[::3]==['M']+['L']*(len(tokens)//3-1)
    return [(float(x),float(y)) for x,y in zip(tokens[1::3],tokens[2::3],strict=True)]


def lines(ax, series):
    x,y=axis(ax,'x'),axis(ax,'y')
    curves=[points(g) for g in ax.findall('./{*}g') if g.get('id','').startswith('line2d_')]
    residuals=[]
    for curve, refs in zip(curves,series,strict=True):
        for (px,py),(step,metric) in zip(curve,refs,strict=True):
            assert abs(x(px)-step)<1e-5 and abs(y(py)-metric)<1e-6
            residuals.append(abs(y(py)-metric))
    return dict(points=len(residuals),maxAbsError=max(residuals))


def bars(ax, reference):
    y=axis(ax,'y')
    centers=ticks(ax,'x')
    assert [label for label,_ in centers]==['原位置直接top8','均匀池','种子133','种子134','种子135']
    shapes=[points(group) for group in ax.findall('./{*}g') if group.get('id','').startswith('patch_')]
    bars=[p for p in shapes if len(p)==4][1:]  # first rectangle is the axes background
    heights=[]
    for rectangle, (_,center), value in zip(bars,centers,reference,strict=True):
        (x0,bottom),(x1,b1),(x2,top),(x3,t1)=rectangle
        assert bottom==b1 and top==t1 and x1==x2 and x0==x3
        assert abs((x0+x1)/2-center)<1e-5 and abs(y(bottom))<1e-6
        assert abs(y(top)-value)<1e-6
        heights.append(y(top))
    labels=[g.find('./{*}text').text for g in ax.findall('./{*}g')
            if g.get('id','').startswith('text_') and g.find('./{*}text') is not None]
    expected=[f'{v:.3f}' for v in reference]
    assert labels[:5]==expected,labels
    return dict(shown=expected,decoded=heights)


def inspect():
    training,gate,evaluation,reference,position=INPUTS
    with evaluation.open(encoding='utf8',newline='') as f:
        data=list(csv.DictReader(f))
    series=[]
    for split in ['train','validation']:
        curve=[]
        for row in data:
            if row['split']==split:
                value=float(row['nll_sum'])/int(row['targets'])
                assert abs(value-float(row['mean_nll']))<1e-12
                curve.append((int(row['step']),value))
        assert [k for k,v in curve]==list(range(0,201,20))
        series.append(curve)
    best=min(series[1],key=lambda t:t[1])
    assert best[0]==60
    checks=[f'{v:.3f}' for v in [best[1],series[0][-1][1],series[1][-1][1]]]
    ax=ET.parse(training).find('.//{*}g[@id="axes_1"]')
    assert checks==['5.027','0.190','5.651']
    assert all(any(word in t.text for t in ax.findall('.//{*}text')) for word in checks)
    loss=lines(ax,series)
    summary=json.loads(reference.read_bytes())
    d=json.loads(position.read_bytes())
    assert [r['seed'] for r in summary['runs']]==[133,134,135]
    validation=[[(v['step'],v['mean_KL']) for v in r['validation']] for r in summary['runs']]
    assert all(min(rows,key=lambda t:t[1])[0]==256 for rows in validation)
    svg=ET.parse(gate)
    left,mid,right=[svg.find('.//{*}g[@id="axes_%d"]'%i) for i in [1,2,3]]
    totals=[]
    for name in ['uniform','133','134','135']:
        hits=sum(p//4 in groups for top,groups in zip(d['teacher'],d['groups'][name],strict=True) for p in top)
        assert hits==d['hits'][name]
        totals.append(hits)
    assert totals==[1020,1020,1015,1020]
    order=[summary['direct_raw_top8_test'],summary['uniform_pool_test']]+[r['test'] for r in summary['runs']]
    recall=[v.get('mean_top8_recall',v.get('top8_recall')) for v in order]
    assert recall==[1.0]+[v/2560 for v in totals]
    return dict(inputs={p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest() for p in INPUTS},
                loss=loss,shownLoss=checks,validation=lines(left,validation),counts=totals,
                recall=bars(mid,recall),mass=bars(right,[v['mean_teacher_mass'] for v in order]))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    result=inspect()
    receipt=HERE.with_suffix('.json')
    if not receipt.exists():
        receipt.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    assert json.loads(receipt.read_bytes())==result
    print(result['loss'],result['validation'],result['recall']['shown'],result['mass']['shown'])
