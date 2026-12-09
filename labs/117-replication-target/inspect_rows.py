"""Independently check Lab117's three inputs through A then B. Standard library only."""
import argparse
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json
from math import isfinite
from pathlib import Path
import struct

BASE=Path(__file__).resolve().parent


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def check(ok,why):
    if not ok:
        raise ValueError(why)


def mv(matrix, x):
    return [sum(F(w)*v for w,v in zip(row,x,strict=True)) for row in matrix]


def exact(fixture, x, zero):
    path=mv(fixture['A'],x)
    increment=[F(0),F(0)] if zero else mv(fixture['B'],path)
    base=[v+F(b) for v,b in zip(mv(fixture['W'],x),fixture['bias'],strict=True)]
    scales={'declared':F(3,2),'missing':F(1),'double':F(3)}
    targets={name:[str(y+s*z) for y,z in zip(base,increment,strict=True)] for name,s in scales.items()}
    return dict(Ax=list(map(str,path)),BAx=list(map(str,increment)),base=list(map(str,base)),**targets)


def cast(x, dtype):
    value=float(F(x))
    return value if dtype=='float64' else struct.unpack('<f',struct.pack('<f',value))[0]


def within(actual, ref, tolerance):
    check(len(actual)==len(ref) and all(isfinite(x) for x in actual), 'shape or value')
    return [abs(x-y)<=tolerance['atol']+tolerance['rtol']*abs(y) for x,y in zip(actual,ref)]


def inspect(report, fixture_path):
    fixture=json.loads(fixture_path.read_bytes())
    protocol=json.loads((BASE/'protocol-v1.json').read_bytes())
    for field,path in [('fixture',fixture_path),('protocol',BASE/'protocol-v1.json')]:
        check(digest(path)==report['sources'][field]['sha256'],field+' identity')
    check(report['sources']['upstream']['sha256']==protocol['source']['sha256'],'unrecognized source')
    check(report['execution_status']=='completed' and report['runtime']['device']=='cpu'
          and report['runtime']['torch']==protocol['runtime']['torch'],'runtime')
    check((fixture['rank'],fixture['alpha'],fixture['dropout'])==(2,3,0),'fixture')
    expected=list(product(['float64','float32'],[False,True],[False,True],[False]))+[('float64',False,True,True)]
    cases=[]
    for case,params in zip(report['cases'],expected,strict=True):
        dtype,fan,merge,zero=params
        check(tuple(case[k] for k in ('dtype','fan_in_fan_out','merge_weights','zero_b_control'))==params,'case')
        check(case['requires_grad']==dict(weight=False,bias=True,lora_A=True,lora_B=True),'trainability')
        tol=protocol['comparison'][dtype]
        rows=[exact(fixture,list(map(F,x)),zero) for x in fixture['X']]
        check(len(rows)==3 and case['exact_reference']['outputs']==[r['declared'] for r in rows], 'exact output')
        control={c['reference_variant']:c for c in case['sensitivity_controls']}
        check(set(control)=={'missing','double'}, 'control names')
        rounded={name:[[cast(x,dtype) for x in r[name]] for r in rows] for name in ('declared','missing','double')}
        for k,c in control.items():
            check(c['rounded_wrong_reference']==rounded[k], 'wrong reference drift')
        states=[]
        for op,state in zip(protocol['operations'],case['states'],strict=True):
            is_eval=op.startswith('eval')
            merged=merge and is_eval
            check(state['operation']==op and state['merged']==merged and state['training']==(not is_eval),'mode')
            check(state['mode_method_return']==('not_called' if op=='initial_forward' else 'None'),'method return')
            check(state['stored_weight_shape']==([3,2] if fan else [2,3]),'storage')
            check(state['rounded_reference']==rounded['declared'],'rounded target')
            check(len(state['output'])==3 and len(state['logical_weight'])==2,'row count')
            # Probing each basis vector recovers a column of the adapter's logical weight.
            columns=[exact(fixture,[int(j==i) for j in range(3)],zero)['BAx'] for i in range(3)]
            for j,actual in enumerate(state['logical_weight']):
                w=[cast(F(v)+(F(3,2)*F(columns[k][j]) if merged else 0),dtype) for k,v in enumerate(fixture['W'][j])]
                check(all(within(actual,w,tol)),'logical weight')
            hits={}
            for name,reference in rounded.items():
                flags=[within(actual,ref,tol) for actual,ref in zip(state['output'],reference,strict=True)]
                hits[name]=[not all(row) for row in flags]
                if name=='declared':
                    check(not any(hits[name]) and state['torch_assert_close_passed'],'output mismatch')
                elif op=='initial_forward':
                    check(control[name]['comparison']['coordinate_pass']==flags and
                          control[name]['sensitive_for_this_fixture']==any(hits[name]),'control mismatch')
            states.append(dict(operation=op,flags=hits))
        cases.append(dict(dtype=dtype,fan=fan,merge=merge,zero_B=zero,states=states))
    return dict(fixture_sha256=digest(fixture_path),actual_model_training=False,
                exact_nonzero_B=[exact(fixture,list(map(F,x)),False) for x in fixture['X']],cases=cases)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--report',type=Path,required=True)
    p.add_argument('--fixture',type=Path,default=BASE/'probe-null-direction.json')
    a=p.parse_args()
    result=inspect(json.loads(a.report.read_bytes()),a.fixture)
    for row in result['exact_nonzero_B']:
        print(json.dumps(row))
    for case in result['cases']:
        print(case['dtype'],'fan',case['fan'],'merge',case['merge'],'zero_B',case['zero_B'])
        for state in case['states']:
            print(state['operation'], *(k+'='+''.join('1' if h else '0' for h in v)
                                        for k,v in state['flags'].items()))


if __name__=='__main__':
    main()
