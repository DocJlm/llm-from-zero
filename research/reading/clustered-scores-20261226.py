"""Repeat-count demonstration. No model access. Use --paper for a local source check."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from math import sqrt
from pathlib import Path
import json
import re
import subprocess
import sys

SELF=Path(__file__).resolve()
SOURCE='https://assets.claude.com/7996e9381a207d0a7254bfc3aa6d8a39cb4f5fa9.pdf'
PIN='50da45ba20630f31cea1fb4860826e09deb7573fe7503f0b6537f0a16b38ec49'
# Manual transcription of two numerical rows, in tenths of a percentage point.
MODELS=('Opus 5.6','Sonnet 5.6','Opus 5.5','Sonnet 5.5','Fable 5.2',
        'GPT-6.3 Astra','GPT-6.2 Sol','Gemini 4 Neon','Gemini Helium')
CLAUDE=((730,679,692,688,680,673,615,652,600),
        (793,749,587,599,746,789,680,705,610))
OTHER=('GPT-6.3 Astra','Opus 5.5','Fable 5.2','Gemini 4 Neon')
OPENAI=((673,658,658,612),(789,633,746,705))


def stats(outcomes,trials):
    n=len(outcomes)
    if n<2 or type(trials)!=int or trials<=0 or any(
            type(a)!=int or not 0<=a<=trials for a in outcomes):
        raise ValueError('至少两题，每题需要相同次数的二值结果')
    rates=[Fraction(a,trials) for a in outcomes]
    mean=sum(rates)/n
    var_of_mean=sum((value-mean)**2 for value in rates)/(n*(n-1))
    naive=mean*(1-mean)/(n*trials)
    return dict(tasks=n,trials_per_task=trials,total=n*trials,successes=sum(outcomes),
                percent=round(100*float(mean),1),distribution=dict(sorted(Counter(outcomes).items())),
                task_se_points=round(100*sqrt(var_of_mean),4),
                independent_binomial_se_points=round(100*sqrt(naive),4))


def example():
    easy=stats([7]*5+[8]*65,10)
    grouped=stats([0]*14+[5]+[10]*55,10)
    for field in ('total','successes','percent','independent_binomial_se_points'):
        assert easy[field]==grouped[field]
    assert easy['successes']==555 and easy['percent']==79.3
    assert easy['task_se_points']<easy['independent_binomial_se_points']<grouped['task_se_points']
    feasible=[k for k in range(701) if 1585*700<=2000*k<1587*700]
    assert feasible==[555]
    for sign in ['flat','concentrated']:
        print('均匀分布' if sign=='flat' else '集中分布',
              json.dumps(easy if sign=='flat' else grouped,ensure_ascii=False))
    return dict(equal_count_binary_example_only=True,balanced=easy,concentrated=grouped,
                counts_rounding_to_79_3=feasible)


def differences():
    changes=[]
    for name,row,other in zip(('Terminal-Bench 4.1','Terminal-Bench-Science 0.1'),CLAUDE,OPENAI,strict=True):
        one=dict(zip(MODELS,row,strict=True))
        two=dict(zip(OTHER,other,strict=True))
        focus='GPT-6.3 Astra'
        assert one[focus]==two[focus]
        delta={k:[(t[focus]-t[k])/10 for t in [two,one]] for k in OTHER[1:]}
        changes.append(dict(test=name,points_openai_then_anthropic=delta,
                            signs_changed=[k for k,(a,b) in delta.items() if a*b<0]))
    assert changes[0]['signs_changed']==['Opus 5.5','Fable 5.2']
    assert not changes[1]['signs_changed']
    return changes


def check_pdf(pdf):
    assert sha256(pdf.read_bytes()).hexdigest()==PIN
    def page(n):
        cmd=['pdftotext','-f',str(n),'-l',str(n),'-enc','UTF-8','-layout',str(pdf),'-']
        return subprocess.check_output(cmd).decode().replace('\u200b','')
    table=page(218)
    rows=[]
    for line in table.splitlines():
        if line.lstrip().startswith('Terminal-Bench'):
            vals=tuple(int(n.replace('.','')) for n in re.findall(r'(?<![\d.])\d{2}\.\d(?![\d.])',line))
            rows.append(vals)
    assert tuple(rows)==CLAUDE
    detail=' '.join(' '.join(page(n).split()) for n in (224,225,226))
    block=detail.split('8.5 Terminal-Bench 4.1',1)[1].split('8.7 CursorBench',1)[0]
    a,b=block.split('8.6 Terminal-Bench-Science 0.1')
    for section,values in ((a,['66 tasks','660 trials','independent','1.7','1.8','67.3%','Max effort']),
                           (b,['70 tasks','700 trials','clustered by task','4.0','4.4','78.9%','Max effort'])):
        assert all(v in section for v in values)
    return dict(url=SOURCE,sha256=PIN,pages=[218,224,225,226],checked_numbers=18,
                headings_by_visual_review=list(MODELS),rows_tenths=CLAUDE)


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] and (len(sys.argv)!=3 or sys.argv[1]!='--paper'):
        raise SystemExit('Use no arguments for examples or --paper PATH for the fixed PDF')
    result=example()
    if len(sys.argv)==3:
        checked=check_pdf(Path(sys.argv[2]))
        payload=dict(program=sha256(SELF.read_bytes()).hexdigest(),example=result,anthropic=checked,
                     openai_manual_columns=list(OTHER),openai_manual_tenths=OPENAI,
                     reported_differences=differences(),model_requests=0)
        target=SELF.parents[1]/'manifests'/SELF.with_suffix('.json').name
        text=(json.dumps(payload,indent=2,ensure_ascii=False)+'\n').encode()
        if target.exists():
            assert target.read_bytes()==text
        else:
            with target.open('xb') as dest:
                dest.write(text)
        print(payload['reported_differences'])
