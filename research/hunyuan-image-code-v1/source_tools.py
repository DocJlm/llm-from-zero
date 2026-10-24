"""Read-range checked, hash-locked AST extraction; never import upstream packages."""
from pathlib import Path
import ast,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-image-code-v1'
ledger={x['path']:x for x in [json.loads(line) for line in (R/'research/reading/hunyuan-image-code-files-v1.jsonl').read_bytes().splitlines()]}
def parsed(name):
    p=C/name;row=ledger[p.relative_to(R).as_posix()];data=p.read_bytes()
    assert hashlib.sha256(data).hexdigest()==row['sha256']
    return p,row,ast.parse(data.decode('utf8'))
def verify_node(p,row,node):
    assert any(start<=node.lineno and end>=node.end_lineno for start,end in row['ranges']),(p,node.name)
    return {'path':p.relative_to(R).as_posix(),'sha256':row['sha256'],'definition':node.name,'lines':[node.lineno,node.end_lineno]}
def load_top(name,names,env,record):
    p,row,tree=parsed(name);selected=[x for x in tree.body if isinstance(x,(ast.ClassDef,ast.FunctionDef)) and x.name in names]
    assert {x.name for x in selected}==set(names)
    record.extend(verify_node(p,row,x) for x in selected)
    exec(compile(ast.Module(body=selected,type_ignores=[]),str(p),'exec'),env)
def load_methods(name,owner,names,new_class,env,record):
    p,row,tree=parsed(name);cls=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name==owner)
    selected=[x for x in cls.body if isinstance(x,ast.FunctionDef) and x.name in names]
    assert {x.name for x in selected}==set(names)
    for x in selected:
        r=verify_node(p,row,x);r['definition']=owner+'.'+x.name;r['harness_class']=new_class;record.append(r)
        for dec in x.decorator_list:
            assert (isinstance(dec,ast.Name) and dec.id in ['staticmethod','classmethod','property']) or (isinstance(dec,ast.Call) and isinstance(dec.func,ast.Attribute) and isinstance(dec.func.value,ast.Name) and dec.func.value.id=='torch' and dec.func.attr=='no_grad'),ast.dump(dec)
    fresh=ast.ClassDef(name=new_class,bases=[],keywords=[],body=selected,decorator_list=[])
    exec(compile(ast.fix_missing_locations(ast.Module(body=[fresh],type_ignores=[])),str(p),'exec'),env)
