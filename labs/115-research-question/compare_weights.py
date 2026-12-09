"""Two finite Lab115 exercises. All labels and token counts are authored, with no model calls."""
from fractions import Fraction
from hashlib import sha256
from math import comb
from pathlib import Path
import argparse
import json

from summarize_v1 import summarize

BASE = Path(__file__).resolve().parent
DEFAULT = ('11000000','00001110')


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def compare(a, b):
    for bits in (a,b):
        check(isinstance(bits,str) and len(bits)==8 and set(bits)<={'0','1'}, 'expected eight binary digits')
    data = json.loads((BASE/'author-cases-v1.json').read_bytes())
    labels = data['cases']
    check([(r['question_id'],r['parent_id']) for r in labels] ==
          [(f'Q{i+1}',g) for i,g in enumerate(['P1']*2+['P2']*2+['P3']*4)], 'unexpected layout')
    for i,row in enumerate(labels):
        for k,bits in [('A',a),('B',b)]:
            row[k] = dict(state='complete',success=bits[i]=='1')
    result = summarize(data)
    u = b[:4].count('1') - a[:4].count('1')
    v = b[4:].count('1') - a[4:].count('1')
    q = Fraction(u+v,8)
    p = Fraction(2*u+v,12)
    check(str(q)==result['question_weighted_difference'] and str(p)==result['equal_parent_difference'],
          'two counting paths disagree')
    return dict(A=a,B=b,states='all complete',differences=result['paired_differences'],
                by_parent=result['parent_differences'],u=u,v=v,question=str(q),parent=str(p),reversed=q*p<0)


def census():
    opposite = []
    one_tie = 0
    other = 0
    for u in range(-4,5):
        for v in range(-4,5):
            # u + 4 counts B successes and A failures over the first four pairs.
            n = comb(8,u+4)*comb(8,v+4)
            x,y = u+v,2*u+v
            if x*y<0:
                opposite.append(dict(u=u,v=v,tables=n))
            elif (x==0)!=(y==0):
                one_tie+=n
            else:
                other+=n
    total=sum(r['tables'] for r in opposite)
    check(total+one_tie+other==2**16,'incomplete partition')
    return dict(all_tables=2**16,opposite=total,opposite_groups=opposite,one_tie=one_tie,other=other)


def budget(reserved):
    card = json.loads((BASE/'study-question-v1.json').read_bytes())
    check(card['status']=='design_only' and not card['model_execution'] and card['actual_results'] is None,
          'unexpected design change')
    lengths = [150,160,122,90]
    check(type(reserved) is int and 0<=reserved<=512,'reserved must be an integer in [0,512]')
    records = {}
    for name, count in [('A',2),('B',4)]:
        settings=card['conditions'][name]
        check(settings==dict(context_token_budget=512,retrieval_candidates=count),'unexpected policy')
        left = settings['context_token_budget']-reserved
        kept = []
        for size in lengths[:count]:
            take = min(size,left)
            left -= take
            kept.append(take)
        records[name] = dict(kept=kept,unused=left,total=reserved+sum(kept))
    return dict(authored_lengths=lengths, reserved=reserved, policy='ranked prefixes, no skipping',
                tokenization_performed=False, packing=records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--a',metavar='BITS')
    parser.add_argument('--b',metavar='BITS')
    parser.add_argument('--census',action='store_true')
    parser.add_argument('--reserved',type=int,default=80)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    if (args.a is None)!=(args.b is None):
        parser.error('give --a and --b together')
    pair=DEFAULT if args.a is None else (args.a,args.b)
    report=dict(origin='authored exercises',model_execution=False,
                labels=compare(*pair), budget_example=budget(args.reserved))
    if args.census:
        report['census']=census()
    if args.output:
        names=['author-cases-v1.json','study-question-v1.json','summarize_v1.py',Path(__file__).name]
        report['inputs']={n:sha256((BASE/n).read_bytes()).hexdigest() for n in names}
        with args.output.open('x',encoding='utf8',newline='\n') as f:
            f.write(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':
    main()
