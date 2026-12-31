"""Compare all Notebook duplicate mappings in the frozen inventory. Do not execute reference code."""
import ast
from collections import Counter
from hashlib import sha1, sha256
import json
from pathlib import Path
import subprocess
import sys

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
OUT=ROOT/'research/manifests'/SELF.with_suffix('.json').name
PIN='8ecc11b1a756c7cd2e23a4c2247a77389041c827'
INDEX='research/manifests/datawhale-notebooks-20261227.json'


def git(ref,path):
    return subprocess.check_output(['git','--no-replace-objects','show',ref+':'+path],cwd=ROOT)


def digest(raw):
    return sha256(raw).hexdigest()


def src(c):
    return ''.join(c['source'])


def stdout(c):
    record,=c['outputs']
    assert record['name']=='stdout'
    return ''.join(record['text'])


def loader(short,long):
    a=ast.parse(src(short[3]))
    b=ast.parse('\n'.join(src(long[j]) for j in [70,71,93,95,99]))
    def node(tree,name):
        match,=[n for n in tree.body if getattr(n,'name',None)==name]
        return match
    for label in ('GPTDatasetV1','create_dataloader_v1'):
        assert ast.dump(node(a,label))==ast.dump(node(b,label))
    def value(tree,key):
        expr,=[n.value for n in tree.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
               and n.targets[0].id==key]
        return expr
    def params(tree):
        numbers={k:ast.literal_eval(value(tree,k)) for k in ('max_length','output_dim')}
        def resolve(expr):
            if isinstance(expr,ast.Name):return numbers[expr.id]
            return ast.literal_eval(expr)
        func=node(tree,'create_dataloader_v1')
        defaults=dict(zip([n.arg for n in func.args.args][-len(func.args.defaults):],
                          map(ast.literal_eval,func.args.defaults),strict=True))
        call=value(tree,'dataloader')
        assert call.func.id==func.name
        defaults.update({kw.arg:resolve(kw.value) for kw in call.keywords})
        emb=value(tree,'pos_embedding_layer')
        assert ast.unparse(emb.func)=='torch.nn.Embedding'
        assert [n.id for n in emb.args]==['block_size','output_dim']
        return dict(defaults,rows=resolve(value(tree,'block_size')),width=numbers['output_dim'])
    result=[params(a),params(b)]
    assert result==[dict(batch_size=8,max_length=4,stride=stride,shuffle=shuffle,drop_last=True,rows=p,width=256)
                    for p,stride,shuffle in [(1024,4,True),(4,5,False)]]
    assert stdout(short[5])==stdout(long[102])=='torch.Size([8, 4, 256])\n'
    for item in result:item['parameters']=item['rows']*item['width']
    return result


def windows(n,stride,batch,context=4):
    # Enumerate legal starts directly, independently of the expression used in the tutorial.
    origins=[i for i in range(n) if i%stride==0 and i+context<n]
    rows=[list(range(i+1,i+context+1)) for i in origins]
    return dict(starts=origins,targets=rows,batches=len(rows)//batch)


def compare():
    raw=git(PIN,INDEX)
    assert digest(raw)=='052bbd1426d253f7ff425aee10751441ad12c00aed27c23ce9f7d3c077b3b332'
    index=json.loads(raw)
    records=[]
    manifest={}
    files={}
    for repo,source in index['sources'].items():
        cases=[v for v in source['files'] if v['status']=='duplicate' and v['path'].endswith('.ipynb')]
        if not cases:continue
        info=json.loads(git(index['commit'],'research/manifests/'+repo.replace('/','--')+'.json'))
        assert info['repository']==repo and info['commit']==source['commit']
        manifest[repo]=source['commit']
        table={k['path']:k for k in info['files']}
        def fetch(name):
            item=table[name]
            p=ROOT/'.references'/repo/name
            data=p.read_bytes()
            assert item['bytes']==len(data)
            assert sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==item['blob_sha']
            h=digest(data)
            assert item.get('sha256',h)==h
            files[repo+'/'+name]=len(data)
            return data,h
        for row in cases:
            name,target=row['path'],row['referTo']
            x,hx=fetch(name)
            y,hy=fetch(target.split('#')[0])
            assert hx==row['sha256'] and (x==y)==row['sameBytes']
            cells=json.loads(x)['cells']
            record=dict(repo=repo,name=name,target=target,source=hx,reference=hy,notes=row['notes'])
            if x==y:
                record.update(relation='identical file')
            elif target.endswith('.py'):
                main=ast.parse(y).body[-1]
                assert isinstance(main,ast.If) and len(cells)==2 and not src(cells[1]).strip()
                top=ast.parse(src(cells[0])).body
                assert top[0].module=='python_environment_check'
                assert [ast.dump(n) for n in top[1:]]==[ast.dump(n) for n in main.body]
                record.update(relation='python entry',lines=len(stdout(cells[0]).splitlines()))
            elif target.endswith('.md'):
                exceptional=[j for j,c in enumerate(cells) if src(c).strip() not in y.decode('utf8')]
                assert exceptional==[0,11,20,27] and not any(c.get('outputs') for c in cells)
                assert '你怎么样？' in src(cells[11]) and 'How are you?' in y.decode('utf8')
                assert src(cells[20])=='model.dtype'
                record.update(relation='markdown substring',unmatched=exceptional)
            else:
                base=json.loads(y)['cells']
                assert row['sameCellSources']==([(c['cell_type'],src(c)) for c in cells]==[(c['cell_type'],src(c)) for c in base])
                if name.endswith('/dataloader.ipynb'):
                    record.update(relation='selected definitions',setup=loader(cells,base))
                else:
                    if '#' in target:
                        assert target.endswith('#cells-16-29')
                        base=base[16:30]
                    changes,outputs=[],[]
                    for j,(c,d) in enumerate(zip(cells,base,strict=True)):
                        assert c['cell_type']==d['cell_type']
                        if src(c)!=src(d):changes.append(j)
                        if c.get('outputs')!=d.get('outputs'):
                            lhs,rhs=[json.dumps(v['outputs'],sort_keys=True) for v in [c,d]]
                            assert rhs.replace('Gemma3','Gemma4')==lhs
                            outputs.append(j)
                    if '#' in target:
                        assert changes==[j for j,c in enumerate(cells) if c['cell_type']=='markdown']
                        assert not outputs and len(changes)==10
                    if 'Gemma4/' in name:
                        assert (changes,outputs) in [([5,12,20,24],[12,17,22]),([2,3,32,34,36,38],[3])]
                    record.update(relation='paired cells',sourceDiff=changes,outputDiff=outputs)
            records.append(record)
    assert len(records)==index['notebooks']['status']['duplicate']==11
    assert Counter(r['relation'] for r in records)==Counter({'identical file':4,'paired cells':4,
        'python entry':1,'markdown substring':1,'selected definitions':1})
    for n in range(1,130):
        for step in range(1,9):
            assert windows(n,step,2)['starts']==list(range(0,n-4,step))
    test={str(n):{str(step):windows(n,step,2) for step in (4,5)} for n in (9,10)}
    assert [r['batches'] for row in test.values() for r in row.values()]==[1,0,1,1]
    return dict(version=PIN,driver=digest(SELF.read_bytes()),input=digest(raw),sources=manifest,files=len(files),
                bytes=sum(files.values()),pairs=records,examples=test,windowChecks=129*8,executedUpstream=False)


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    report=compare()
    if sys.argv[1:]==['--record']:
        with OUT.open('x',encoding='utf8',newline='\n') as f:
            json.dump(report,f,ensure_ascii=False,indent=2)
            f.write('\n')
    assert json.loads(OUT.read_bytes())==report
    print(report['files'],report['bytes'],report['windowChecks'],len(report['pairs']))
