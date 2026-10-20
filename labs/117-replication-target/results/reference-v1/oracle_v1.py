"""Exact scalar reference derived from the declared equations; no torch import."""
from fractions import Fraction
import math

def number(text):
    if not isinstance(text, str):
        raise ValueError('fixture_numbers_must_be_strings')
    return Fraction(text)

def matrix(rows, height, width):
    if not isinstance(rows, list) or len(rows) != height or any(not isinstance(row,list) or len(row)!=width for row in rows):
        raise ValueError('fixture_shape_mismatch')
    return [[number(x) for x in row] for row in rows]

def calculate(fixture, *, zero_b=False, scale_mode='declared'):
    if fixture.get('schema')!='lab117.fixture.v1' or fixture['rank']!=2 or fixture['alpha']!=3 or fixture['dropout']!=0:
        raise ValueError('unsupported_fixture_contract')
    x=matrix(fixture['X'],3,3);w=matrix(fixture['W'],2,3)
    a=matrix(fixture['A'],2,3);b=matrix(fixture['B'],2,2)
    if len(fixture['bias'])!=2:raise ValueError('bias_shape_mismatch')
    bias=[number(v) for v in fixture['bias']]
    if zero_b:b=[[Fraction(0) for _ in range(2)] for _ in range(2)]
    if scale_mode not in ['declared','missing','double']:raise ValueError('unknown_scale_control')
    scale=Fraction(fixture['alpha'],fixture['rank'])
    if scale_mode=='missing':scale=Fraction(1)
    if scale_mode=='double':scale*=2
    delta=[[scale*sum(b[j][h]*a[h][k] for h in range(2)) for k in range(3)] for j in range(2)]
    merged=[[w[j][k]+delta[j][k] for k in range(3)] for j in range(2)]
    outputs=[[sum(merged[j][k]*row[k] for k in range(3))+bias[j] for j in range(2)] for row in x]
    return {'scale':scale,'delta':delta,'merged':merged,'outputs':outputs}

def text_tree(value):
    if isinstance(value, dict):return {key:text_tree(item) for key,item in value.items()}
    if isinstance(value, list):return [text_tree(item) for item in value]
    return str(value)

def compare_rows(actual, expected, *, atol, rtol):
    if len(actual)!=len(expected) or any(len(a)!=len(e) for a,e in zip(actual,expected)):
        raise ValueError('comparison_shape_mismatch')
    errors=[];limits=[];checks=[]
    for row,reference in zip(actual,expected):
        er=[];lim=[];ok=[]
        for value,target in zip(row,reference):
            finite=math.isfinite(value) and math.isfinite(target)
            error=abs(value-target) if finite else None
            limit=atol+rtol*abs(target) if math.isfinite(target) else None
            er.append(error);lim.append(limit);ok.append(finite and error<=limit)
        errors.append(er);limits.append(lim);checks.append(ok)
    finite_errors=[v for row in errors for v in row if v is not None]
    return {'passed':all(all(row) for row in checks),'absolute_errors':errors,'allowed_errors':limits,'coordinate_pass':checks,'max_abs_error':max(finite_errors,default=None)}
