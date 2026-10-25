"""Original evaluation contracts for the planned translation lab, stdlib only.

This is not an IFMTBench replacement and does not assess open-domain semantics.
"""
from collections import Counter
import json,math,re

class ContractError(ValueError):pass

def key(row):
    values=(row.get('id'),row.get('instruction_lang'))
    if any(not isinstance(v,str) or not v.strip() for v in values):raise ContractError('id and instruction_lang required')
    return values

def align(expected,responses):
    """Strict composite-key join; missing rows retained, duplicate/unknown rows rejected."""
    keys=[key(r) for r in expected]
    if len(keys)!=len(set(keys)):raise ContractError('duplicate expected key')
    known=set(keys);found={}
    for row in responses:
        k=key(row)
        if k not in known:raise ContractError('unknown response key')
        if k in found:raise ContractError('duplicate response key')
        if not isinstance(row.get('response'),str):raise ContractError('response must be string')
        found[k]=row
    return [(r,found.get(k)) for r,k in zip(expected,keys)]

def compose(required,dimensions):
    """Bounds preserve unknown judgments; known zero gates are decisive."""
    if not required or set(required)!=set(dimensions):raise ContractError('dimension set mismatch')
    gate_values=[];continuous=[];missing=[]
    for name,kind in required.items():
        if kind not in {'gate','continuous'}:raise ContractError('unknown dimension type')
        v=dimensions[name]
        if v is None:missing.append(name);v_range=(0.0,1.0)
        else:
            if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not 0<=v<=1:raise ContractError('invalid score')
            if kind=='gate' and v not in (0,1):raise ContractError('gate must be binary')
            v_range=(float(v),float(v))
        (gate_values if kind=='gate' else continuous).append(v_range)
    bounds=[]
    for side in (0,1):
        g=math.prod(v[side] for v in gate_values)
        c=sum(v[side] for v in continuous)/len(continuous) if continuous else 1.0
        bounds.append(g*c)
    return {'lower':bounds[0],'upper':bounds[1],'score':bounds[0] if not missing else None,'missing_dimensions':missing,'complete':not missing}

def summarize(rows):
    if not rows:return {'total':0,'lower_mean':None,'upper_mean':None,'conditional_scored_mean':None,'complete':False}
    valid=[];bounds=[];missing=0
    for row in rows:
        if row.get('output_missing'):
            missing+=1;bounds.append((0.0,0.0));continue
        result=compose(row['required'],row['dimensions']);bounds.append((result['lower'],result['upper']))
        if result['complete']:valid.append(result['score'])
    n=len(rows)
    return {'total':n,'output_missing':missing,'judged_items':len(valid),'unresolved_judgments':n-missing-len(valid),
      'lower_mean':sum(v[0] for v in bounds)/n,'upper_mean':sum(v[1] for v in bounds)/n,
      'conditional_scored_mean':sum(valid)/len(valid) if valid else None,'complete':len(valid)+missing==n}

PLACEHOLDER=re.compile(r'\{\{[^{}]+\}\}|\$\{[^{}]+\}|\{[^{}]+\}|%[sd]')
def strict_json(text):
    def pairs(items):
        out={}
        for k,v in items:
            if k in out:raise ContractError('duplicate JSON key')
            out[k]=v
        return out
    def constant(_):raise ContractError('nonfinite JSON constant')
    try:return json.loads(text,object_pairs_hook=pairs,parse_constant=constant)
    except (json.JSONDecodeError,TypeError) as e:raise ContractError('invalid JSON') from e

def check_json_contract(source,response,translatable_paths):
    """Only declared string leaves can change; placeholder multiplicity stays per leaf."""
    expected=strict_json(source);actual=strict_json(response);errors=[];visited=set()
    def walk(a,b,p):
        if type(a) is not type(b):errors.append((p,'type'));return
        if isinstance(a,dict):
            if set(a)!=set(b):errors.append((p,'keys'))
            for k in a.keys()&b.keys():walk(a[k],b[k],p+(k,))
        elif isinstance(a,list):
            if len(a)!=len(b):errors.append((p,'length'))
            for i,(x,y) in enumerate(zip(a,b)):walk(x,y,p+(i,))
        elif isinstance(a,str) and p in translatable_paths:
            visited.add(p)
            if a.strip() and not b.strip():errors.append((p,'empty_translation'))
            if Counter(PLACEHOLDER.findall(a))!=Counter(PLACEHOLDER.findall(b)):errors.append((p,'placeholders'))
        elif a!=b:errors.append((p,'immutable_value'))
    walk(expected,actual,())
    if not set(translatable_paths)<=visited:errors.append(((),'invalid_or_missing_translation_path'))
    return {'valid':not errors,'errors':errors,'semantic_validation':'not_performed'}
