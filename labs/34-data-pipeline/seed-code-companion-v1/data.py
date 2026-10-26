"""Original affine programs. Ground truth is generated separately from code parsing."""
import hashlib,json
STYLES=('compact','documented','renamed','parenthesized')
def digest(x):return hashlib.sha256(x.encode('utf8')).hexdigest()
def serialize(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def code(a,b,style):
    if style=='compact':return f'def f(x):\n    return {a}*x+({b})\n'
    if style=='documented':return f'def f(x):\n    """Compute a linear transformation."""\n    # Multiply first, then add the constant.\n    return ({a} * x) + ({b})\n'
    if style=='renamed':return f'def f(value):\n    return {a} * value + ({b})\n'
    if style=='parenthesized':return f'def f(x):\n    return (({a}) * (x)) + (({b}))\n'
    raise ValueError('unknown style')
def expected(a,b,x):
    # Repeated addition, independent of the candidate AST evaluator.
    value=b
    for _ in range(abs(a)):value+=x if a>0 else -x
    return value
def build():
    inputs=[];targets=[];groups=[]
    for a in range(-4,5):
        if a==0:continue
        for b in range(-10,11,2):
            i=len(groups);group=digest(f'affine-v1:{a}:{b}')[:16]
            split='train' if i%11<8 else 'validation' if i%11==8 else 'test'
            groups.append({'group':group,'a':a,'b':b,'split':split})
            values=[expected(a,b,x) for x in range(-3,4)]
            for style in STYLES:
                for delta in (0,1):
                    program=code(a,b+delta,style)
                    ident=digest(serialize({'requirement':[a,b],'code':program}))[:24]
                    inputs.append({'id':ident,'group':group,'split':split,'style':style,'requirement':{'multiplier':a,'offset':b},'code':program})
                    targets.append({'id':ident,'expected_values':values,'authored_correct':delta==0})
    assert len(inputs)==704 and len({x['id'] for x in inputs})==704
    return inputs,targets,groups
