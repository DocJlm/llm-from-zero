"""Verify frozen Datawhale inputs, path and label examples, and adapter shape arithmetic."""
import ast
import hashlib
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import sys
from urllib.request import urlopen
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SELF=Path(__file__).resolve()
SOURCE=ROOT/'.references/datawhalechina/self-llm'
PIN='e0fe14a35123f5cab6d32cb9e716b571bf0994cf'
WHEEL='https://files.pythonhosted.org/packages/ac/05/75b5d750608d7354dc3dd023dca7101e5f3b4645cb3e5b816536d472a058/modelscope-1.9.5-py3-none-any.whl'
SHA='43630a55316f9806230b674aa8fe5f3ef90f731974392875dd0c5180da472c60'


def digest(b):
    return hashlib.sha256(b).hexdigest()


def nodes(obj,kind):
    return [n for n in ast.walk(obj) if isinstance(n,kind)]


def verify_library():
    # Inspect release files in memory. No wheel installation, imports or model requests.
    with urlopen(WHEEL,timeout=45) as response:
        assert response.url==WHEEL
        data=response.read(5390573)
    assert len(data)==5390572 and digest(data)==SHA
    hashes={}
    rules={'snapshot_download.py':(74,76,163),'utils/utils.py':(22,23,24,28),
           'utils/caching.py':(34,135),'constants.py':(14,)}
    with ZipFile(BytesIO(data)) as archive:
        for file,lines in rules.items():
            code=archive.read('modelscope/hub/'+file)
            source=code.decode('utf8').splitlines()
            tree=ast.parse(code)
            hashes[file]=dict(sha256=digest(code),lines=list(lines))
            if file=='constants.py':
                assert any(b.id=='MODEL_ID_SEPARATOR' and ast.literal_eval(a.value)=='/'
                           for a in nodes(tree,ast.Assign) for b in a.targets if isinstance(b,ast.Name))
            elif file=='utils/utils.py':
                assert all('model_id.split(MODEL_ID_SEPARATOR)' in source[k-1] for k in (23,24))
            elif file=='utils/caching.py':
                assert 'os.path.join(cache_root, owner, name)' in source[134]
            else:
                assert 'ModelFileSystemCache(cache_dir, group_or_owner, name)' in source[75]
                assert 'cache.get_root_location()' in source[162]
    return dict(url=WHEEL,sha256=SHA,files=hashes)


def read_inputs():
    records=(HERE/'systems-corpus-coverage-audit.jsonl').read_text('utf8').splitlines()
    selected={}
    for i in (493,494,495,496,497,499,500):
        r=json.loads(records[i-1])
        assert r['repository']=='datawhalechina/self-llm' and r['commit']==PIN
        p=SOURCE/r['path']
        assert p.resolve().is_relative_to(SOURCE.resolve())
        b=p.read_bytes()
        assert len(b)==r['bytes'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==r['blob_sha']
        ledger=json.loads((HERE/r['ledger']).read_text('utf8').splitlines()[r['ledger_line']-1])
        assert (ledger['path'],ledger['commit'])==(r['path'],PIN)
        selected[i]=dict(path=r['path'],blob=r['blob_sha'],sha256=digest(b),line=i,
                         original=r['reading_status'],bytes=len(b))
    return selected


def examples(files):
    groups={}
    ids=[]
    consumer=[]
    syntax=[]
    for i in (493,494,495,497):
        text=(SOURCE/files[i]['path']).read_text('utf8')
        assert 'modelscope==1.9.5' in text
        blocks={}
        for m in re.finditer(r'^```Python\n(.*?)^```',text,re.M|re.S):
            line=text.count('\n',0,m.start())+1
            try:
                tree=ast.parse(m[1])
            except SyntaxError:
                syntax.append([i,line])
                continue
            blocks[line]=tree
            for call in nodes(tree,ast.Call):
                if isinstance(call.func,ast.Name) and call.func.id=='snapshot_download':
                    info={v.arg:ast.literal_eval(v.value) for v in call.keywords}
                    ids.append([i,line,ast.literal_eval(call.args[0]),info['cache_dir'],info['revision']])
            for c in nodes(tree,ast.Constant):
                if isinstance(c.value,str) and c.value.startswith('/root/') and c.value.endswith('-7B-Chat'):
                    consumer.append([i,c.lineno+line,c.value])
        groups[i]=blocks
    assert syntax==[[493,128],[493,139],[494,113],[495,150]]
    assert len(ids)==5 and len({tuple(x[2:]) for x in ids})==1
    _,_,model,base,version=ids[0]
    owner,repo=model.split('/')
    expected=PurePosixPath(base,owner,repo)
    assert len(consumer)==5 and all(PurePosixPath(x[2])==expected for x in consumer)
    # Manually read the unobstructed line 191. Do not recover pixels under the red frame.
    screenshot=PurePosixPath('/root/autodl-tmp/model/baichuan-inc/Baichuan2-7B-Chat')
    assert screenshot!=expected and screenshot==PurePosixPath(base,'model',owner,repo)
    wrapper,=[n for n in nodes(groups[495][47],ast.FunctionDef) if n.name=='_call']
    refs={n.id for n in nodes(wrapper,ast.Name) if isinstance(n.ctx,ast.Load)}
    assert 'prompt' in refs and not refs.intersection(['stop','run_manager','kwargs'])
    notebook=json.loads((SOURCE/files[496]['path']).read_bytes())
    cells=notebook['cells']
    def code(n):
        return ast.parse(''.join(cells[n-1]['source']))
    def saved(n):
        return ''.join(cells[n-1]['outputs'][-1]['data']['text/plain'])
    def kwargs(node,fun,fields):
        call,=[a for a in nodes(node,ast.Call) if isinstance(a.func,ast.Name) and a.func.id==fun]
        return {a.arg:ast.literal_eval(a.value) for a in call.keywords if a.arg in fields}
    assert len(cells)==28 and ast.dump(code(7))==ast.dump(groups[497][73])
    assert set(ast.literal_eval(groups[497][47].body[0].value))=={'instrution','input','output'}
    assert 'instruction' in {c.value for c in nodes(code(7),ast.Constant)}
    assert any(isinstance(a,ast.Constant) and a.value==256 for a in nodes(code(7),ast.Constant))
    # Direct reconstruction of the token-count effect, without a model or a tokenizer.
    cases=[]
    for prompt in (251,252,253,254,255,256,257):
        labels=([-100]*prompt+[11,12,13,2])[:256]
        effective=[v for v in labels[1:] if v!=-100]
        assert len(effective)==max(0,min(4,256-prompt))
        cases.append([prompt,len(effective),2 in effective])
    counts=[]
    for n in (9,10,11):
        indices=[v.slice.value for v in nodes(code(n),ast.Subscript) if isinstance(v.value,ast.Name)
                 and v.value.id=='tokenized_id' and isinstance(v.slice,ast.Constant)]
        counts.append(indices)
    assert counts==[[0],[0],[1]]
    attrs=['output_dir','num_train_epochs','learning_rate','per_device_train_batch_size','gradient_accumulation_steps']
    configs=[kwargs(t,'TrainingArguments',attrs) for t in (groups[497][145],code(21))]
    reloads=[]
    for conf,t in zip(configs,(groups[497][189],code(25))):
        f,=[a.value.value for a in nodes(t,ast.Assign) if any(getattr(x,'id',None)=='peft_model_id' for x in a.targets)]
        assert PurePosixPath(f).parent!=PurePosixPath(conf['output_dir'])
        reloads.append(f)
    steps=int(re.search(r'global_step=(\d+)',saved(23))[1])
    assert steps==932 and int(reloads[1].split('-')[-1])>steps
    return dict(downloads=ids,consumers=consumer,calculated=str(expected),screen=str(screenshot),
        shellFences=syntax,configs=configs,reloads=reloads,savedGlobalStep=steps,observedRows=counts,
        examples=cases,cells=len(cells),sourceLines=[len((SOURCE/files[k]['path']).read_text('utf8').splitlines())
                         for k in (493,494,495,497)]),shapes(saved,code,kwargs)


def shapes(saved,code,kwargs):
    dimensions=re.findall(r'\((\w+)\): Linear\(in_features=(\d+), out_features=(\d+), bias=False\)',saved(13))
    config=kwargs(code(17),'LoraConfig',{'r','target_modules'})
    rank=config['r']
    layers=int(re.search(r'(\d+) x DecoderLayer',saved(13))[1])
    assert len(dimensions)==5 and set(config['target_modules'])=={v[0] for v in dimensions}
    entries={n:[int(a),int(b),rank*(int(a)+int(b))] for n,a,b in dimensions}
    n=layers*sum(d[2] for d in entries.values())
    printout=''.join(json.loads(next((SOURCE/'models/BaiChuan').glob('*.ipynb')).read_bytes())['cells'][18]['outputs'][0]['text'])
    counted,total=map(lambda s:int(s.replace(',','')),re.search(r'trainable params: ([\d,]+).*all params: ([\d,]+)',printout).groups())
    assert n==counted==17891328 and total==7523864576
    # Three separate rank-r input projections instead of one shared rank-r projection.
    h,o,old=entries['W_pack']
    assert o==3*h
    alt=3*rank*(h+h)
    delta=layers*(alt-old)
    assert delta==2097152
    return dict(dimensions=entries,layers=layers,rank=rank,perLayer=n//layers,allReported=total,
                adapters=n,ifSeparated=n+delta,additional=delta,executedModel=False)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    assert sys.argv[1:] in [[],['--verify-wheel']]
    files=read_inputs()
    audit,ranks=examples(files)
    dest=SELF.with_suffix('.json')
    if sys.argv[1:]:lib=verify_library()
    else:lib=json.loads(dest.read_bytes())['historicalWheel']
    assert lib['sha256']==SHA
    result=dict(pin=PIN,program=digest(SELF.read_bytes()),versions=list(files.values()),
                audit=audit,shapes=ranks,historicalWheel=lib)
    if not dest.exists() and sys.argv[1:]:
        with dest.open('xb') as stream:
            stream.write((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    assert result==json.loads(dest.read_bytes())
    print(len(files),len(audit['downloads']),audit['examples'],ranks)
