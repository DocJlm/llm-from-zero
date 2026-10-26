"""Bounded AST interpretation; never eval/exec or import candidate code."""
import ast,hashlib
class InvalidProgram(ValueError):pass
def parse(source):
    if not isinstance(source,str) or len(source.encode('utf8'))>4096:raise InvalidProgram('code size/type')
    try:tree=ast.parse(source)
    except (SyntaxError,ValueError,RecursionError) as e:raise InvalidProgram('syntax') from e
    if sum(1 for _ in ast.walk(tree))>128:raise InvalidProgram('node limit')
    if len(tree.body)!=1 or type(tree.body[0]) is not ast.FunctionDef:raise InvalidProgram('one function required')
    f=tree.body[0];args=f.args
    if f.name!='f' or f.decorator_list or f.returns or getattr(f,'type_params',[]):raise InvalidProgram('function header')
    if len(args.args)!=1 or args.posonlyargs or args.kwonlyargs or args.vararg or args.kwarg or args.defaults or args.kw_defaults:raise InvalidProgram('arguments')
    arg=args.args[0]
    if arg.annotation or arg.arg not in ('x','value'):raise InvalidProgram('argument name/type')
    body=f.body
    if body and isinstance(body[0],ast.Expr) and isinstance(body[0].value,ast.Constant) and type(body[0].value.value) is str:body=body[1:]
    if len(body)!=1 or type(body[0]) is not ast.Return or body[0].value is None:raise InvalidProgram('return expression only')
    root=body[0].value
    def inspect(n,depth=0):
        if depth>16:raise InvalidProgram('depth limit')
        if type(n) is ast.Constant:
            if type(n.value) is not int or abs(n.value)>1000:raise InvalidProgram('bounded integer only')
        elif type(n) is ast.Name:
            if n.id!=arg.arg:raise InvalidProgram('unknown name')
        elif type(n) is ast.UnaryOp and type(n.op) in (ast.UAdd,ast.USub):inspect(n.operand,depth+1)
        elif type(n) is ast.BinOp and type(n.op) in (ast.Add,ast.Sub,ast.Mult):inspect(n.left,depth+1);inspect(n.right,depth+1)
        else:raise InvalidProgram('unsupported expression')
    inspect(root)
    return root
def evaluate(root,x):
    if type(root) is ast.Constant:return root.value
    if type(root) is ast.Name:return x
    if type(root) is ast.UnaryOp:
        a=evaluate(root.operand,x);out=a if type(root.op) is ast.UAdd else -a
    else:
        a,b=evaluate(root.left,x),evaluate(root.right,x)
        out=a+b if type(root.op) is ast.Add else a-b if type(root.op) is ast.Sub else a*b
    if abs(out)>10**9:raise InvalidProgram('value limit')
    return out
def score(source,expected_values):
    if len(expected_values)!=7 or any(type(x) is not int for x in expected_values):raise ValueError('seven integer reference values required')
    try:
        root=parse(source);values=[evaluate(root,x) for x in range(-3,4)]
    except InvalidProgram as e:return {'valid_contract':False,'values':None,'passed_points':0,'all_points':False,'error':str(e)}
    correct=sum(x==y for x,y in zip(values,expected_values))
    return {'valid_contract':True,'values':values,'passed_points':correct,'all_points':correct==7,'error':None}
def style_score(source):
    # Explicit authored heuristic; no model, target, ID, split or correctness input.
    if '"""' in source:return 9
    if 'value' in source:return 4
    if '((' in source:return 5
    return 3
def choose(rows,salt='seed-code-random-v1'):
    chosen={'all':set(),'style_ge7':set(),'contract_oracle':set(),'matched_hash_sample':set()}
    for row in rows:
        chosen['all'].add(row['id'])
        if row['style_score']>=7:chosen['style_ge7'].add(row['id'])
        if row['score']['all_points']:chosen['contract_oracle'].add(row['id'])
    for split in ['train','validation','test']:
        subset=[r for r in rows if r['split']==split]
        n=sum(r['id'] in chosen['style_ge7'] for r in subset)
        ranked=sorted(subset,key=lambda r:hashlib.sha256((salt+':'+r['id']).encode()).hexdigest())
        chosen['matched_hash_sample'].update(r['id'] for r in ranked[:n])
    return chosen
