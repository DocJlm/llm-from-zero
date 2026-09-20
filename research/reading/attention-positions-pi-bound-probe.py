"""A reproducible counterexample to the exact PI v2 Appendix A bound."""
import argparse
import json
import math


def calculate():
    d,c=2,10000.0
    actual=1-math.cos(.5)  # h0=exp(-i/2), a(s)=cos(s-1/2), endpoints0,1.
    printed=d/(32*math.log(c))
    valid=.5*.5*.5*sum(c**(-4*j/d) for j in range(d//2))
    assert actual>printed and actual<=valid
    x=-4/128
    assert c**x>1+x*math.log(c)
    return dict(source='2306.15595v2 Appendix A p15; original unchanged',
                d=d,c=c,coefficient='h0=exp(-i/2)',function='cos(s-1/2)',
                endpoints=[0,1],point=.5,actual_interpolation_error=actual,
                printed_bound=printed,correct_second_derivative_bound=valid,
                convexity=dict(x=x,left=c**x,right=1+x*math.log(c)),
                scope='Counterexample to printed universal constant/proof, not a claim that reported PI task results are false.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output')
    a=p.parse_args()
    result=calculate()
    if a.output:
        with open(a.output,'x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
    print(json.dumps(result,ensure_ascii=False,indent=2))
