"""Re-run pinned data loading and validation on small CPU examples. No optimizer, checkpoint or training."""
import argparse
import ast
from contextlib import redirect_stdout
from hashlib import sha1, sha256
from io import StringIO
from math import isclose
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import gc, json, math, os, sys, textwrap, time
import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset, Subset
from tokenizers import Tokenizer

HERE=Path(__file__).resolve()
ROOT=HERE.parents[2]
REF='3afe8d3883167c1417d796f50c24e1f039f34a01'
SOURCE=ROOT/'.references/datawhalechina/diy-llm/coursework'
FILE='assignment3-scaling/train.py'
TRAIN_SHA='cd48a33744c5396f0406c31088085055603ff8007d71351599b06d0a09fef70a'
TOKEN_SHA='7d05487da977e78716bb49a2299bbee7261787994b62893c411c4120dc9af0f6'
SIZES=(5,8,16,32,64,65)
WIDTH=128


def sha(b):
    return sha256(b).hexdigest()


def fixed():
    import subprocess
    path='research/manifests/datawhalechina--diy-llm.json'
    manifest=json.loads(subprocess.check_output(['git','show','HEAD:'+path],cwd=ROOT))
    assert manifest['commit']==REF
    rows={r['path']:r for r in manifest['files']}
    def get(name):
        row=rows['coursework/'+name]
        data=(SOURCE/name).read_bytes()
        blob=sha1(b'blob '+str(len(data)).encode()+bytes([0])+data).hexdigest()
        assert blob==row['blob_sha'] and row['bytes']==len(data)
        return data
    raw=get(FILE)
    assert sha(raw)==TRAIN_SHA
    token=get('assignment3-scaling/tokenizer.json')
    assert token==get('assignment1-basics/Assignment1_Ablations/tokenizer.json')
    assert sha(token)==TOKEN_SHA
    original=get('assignment1-basics/bpe_tokenizer/tokenizer.json')
    assert original.replace(b'\r\n',b'\n').strip()==token.strip()
    obj=json.loads(token)
    table=obj['model']['vocab']
    assert sorted(table.values())==list(range(50257))
    special={a['content']:a['id'] for a in obj['added_tokens']}
    assert len(special)==5 and all(table[k]==v for k,v in special.items())
    vocab_size=Tokenizer.from_buffer(token).get_vocab_size(with_added_tokens=False)
    assert vocab_size==len(table)
    # Each merge must have two existing operands. Check products, not just the number of rules.
    formed=set()
    for pair in obj['model']['merges']:
        assert len(pair)==2
        left,right=pair
        word=left+right
        assert all(k in table for k in (left,right,word))
        assert word not in formed and table[word]>max(table[left],table[right])
        formed.add(word)
    base=set(table)-formed-special.keys()
    assert all(len(s)==1 for s in base) and len(base)==178
    return raw.decode().splitlines(),dict(base=len(base),special=special,merges=len(formed),total=vocab_size)


def fragment(lines,start,stop):
    snippet=textwrap.dedent('\n'.join(lines[start-1:stop]))
    tree=ast.parse(snippet)
    ast.increment_lineno(tree,start-1)
    return compile(tree,FILE,'exec')


def segments(lines):
    return {k:fragment(lines,*ab) for k,ab in {
        'args':(199,212),'missing':(219,224),'dataset':(91,127),'splits':(226,243),
        'loaders':(252,267),'loss':(311,311),'steps':(313,314),'validate':(393,416)
    }.items()}


def start(snips,work):
    g={'argparse':argparse,'np':np,'torch':torch,'os':os}
    old=sys.argv
    try:
        sys.argv=['train.py']
        exec(snips['args'],g)
    finally:
        sys.argv=old
    args=g['args']
    assert args.batch_size==16 and args.context_length==128 and args.epochs==7
    assert args.data_path=='data.bin' and not hasattr(args,'vocab_size')
    args.data_path=str(work/'data.bin')
    assert not Path(args.data_path).exists()
    with redirect_stdout(StringIO()):
        try:
            exec(snips['missing'],g)
        except AttributeError as exc:
            assert exc.name=='vocab_size' and exc.obj is args
            name=exc.name
        else:raise AssertionError('expected missing option')
    assert g['dummy_len']==40960 and not Path(args.data_path).exists()
    return dict(exception='AttributeError',field=name,written=False,length=g['dummy_len'])


def load(snips,file,count):
    g=dict(Dataset=Dataset,DataLoader=DataLoader,torch=torch,np=np,
           args=SimpleNamespace(context_length=WIDTH,batch_size=16,epochs=7,data_path=str(file)))
    for k in ['dataset','splits','loaders','steps']:exec(snips[k],g)
    valid=g['val_ds']
    sizes=[len(y) for x,y in g['val_loader']]
    assert len(valid.data)==count
    train=len(g['train_ds'])
    summary=dict(ids=count,maxFull=(count-1)//WIDTH,selected=g['total_blocks'],train=train,
                 validation=len(valid),validBatches=sizes,trainSteps=len(g['train_loader']),
                 trainDropped=train%16,totalSteps=g['total_steps'],saves=g['total_steps']//200)
    # The executed class keeps a reference to its globals, including the three maps.
    # Only the validation split is used after this function.
    for key in ('total_ds','train_ds'):
        g.pop(key).data._mmap.close()
    for key in ('train_loader','val_loader','val_ds'):
        g.pop(key)
    return valid,summary


class Fixed(torch.nn.Module):
    def __init__(self,masses):
        super().__init__()
        self.scores=torch.tensor(masses,dtype=torch.float64).log()

    def forward(self,x):
        # This distribution is independent of x and never reads targets.
        return self.scores.expand(*x.shape,3).contiguous()


def evaluate(snips,loader,model):
    g=dict(torch=torch,nn=torch.nn,model=model,val_loader=loader,device='cpu',vocab_size=3,
           step_v=0,val_ppls=[],epoch_avg_vlosses=[],epoch_avg_vppls=[],time=time,math=math)
    exec(snips['loss'],g)
    exec(snips['validate'],g)
    assert g['step_v']==len(loader) and len(g['val_losses'])==len(loader)
    assert g['criterion'].reduction=='mean'
    # Independent numerator and count from every target, without batch means.
    counts=[0,0,0]
    total=0.0
    for x,y in loader:
        scores=model(x).view(-1,3)
        total+=torch.nn.functional.cross_entropy(scores,y.reshape(-1),reduction='sum').item()
        counts=[a+b for a,b in zip(counts,torch.bincount(y.reshape(-1),minlength=3).tolist())]
    assert counts==[64*WIDTH,WIDTH,0]
    return g['epoch_vppl'],math.exp(total/sum(counts))


def probe(snips,work):
    boundary=[]
    file=work/'ids.bin'
    for count in (2561,2689,40960,41088,41089,41216,41217):
        data=np.zeros(count,dtype=np.int32)
        if count==41217:data[320*WIDTH+1:321*WIDTH+1]=1
        data.tofile(file)
        ds,row=load(snips,file,count)
        boundary.append(row)
        if count!=41217:
            ds.data._mmap.close()
            del ds
            gc.collect()
    assert boundary[0]['train']>0 and boundary[0]['trainSteps']==0
    assert boundary[2]['totalSteps']==105 and boundary[2]['saves']==0
    assert boundary[-2]['validBatches']==[16]*4 and boundary[-1]['validBatches']==[16]*4+[1]
    assert len(ds)==65 and ds.start_block==256
    for i in range(65):
        x,y=ds[i]
        assert len(x)==len(y)==WIDTH and torch.all(y==int(i==64))
        assert torch.equal(x[1:],y[:-1])
    try:
        return boundary,all_scores(snips,ds)
    finally:
        ds.data._mmap.close()


def all_scores(snips,ds):
    cases=[]
    a,b=Fixed([16,1,15]),Fixed([1,1,1])
    for batch in SIZES:
        for pos in range(1,66):
            order=list(range(64))
            order.insert(pos-1,64)
            if batch==16 and pos==65:
                loader=DataLoader(ds,batch_size=16,shuffle=False,drop_last=False)
            else:
                loader=DataLoader(Subset(ds,order),batch_size=batch,shuffle=False,drop_last=False)
            count=len(loader)
            length=min(batch,65-((pos-1)//batch)*batch)
            value,whole=evaluate(snips,loader,a)
            flat,flat_whole=evaluate(snips,loader,b)
            expected=2**(1+4/(count*length))
            for actual,exact in [(whole,2**(69/65)),(value,expected),(flat,3),(flat_whole,3)]:
                assert isclose(actual,exact,rel_tol=1e-12),(batch,pos,actual,exact)
            cases.append((batch,pos,length,count,round(value,10),round(whole,10)))
    return cases


def main():
    torch.set_num_threads(1)
    lines,token=fixed()
    snips=segments(lines)
    with TemporaryDirectory(prefix='ppl-batch-') as temp:
        start_case=start(snips,Path(temp))
        boundaries,results=probe(snips,Path(temp))
    assert not Path(temp).exists()
    print('rows',boundaries,'runs',len(results),'reversals',sum(r[4]>3 for r in results))
    record=dict(program=sha(HERE.read_bytes()),reference=REF,train=TRAIN_SHA,tokenizer=TOKEN_SHA,
                vocabulary=token,missing=start_case,datasets=boundaries,sizes=SIZES,
                allCases=sha(json.dumps(results,separators=(',',':')).encode()),cases=len(results),
                bySize=[dict(size=n,first=next(r for r in results if r[:2]==(n,1)),
                    last=next(r for r in results if r[:2]==(n,65)),reversed=sum(r[0]==n and r[4]>3 for r in results))
                    for n in SIZES],runtime=dict(torch=torch.__version__,numpy=np.__version__,python=sys.version.split()[0]),
                order=['batch','position','activeGroupSize','groups','meanOfMeansPPL','allTargetsPPL'],
                removed=True,trained=False,sourceModels=False,synthetic=True)
    p=HERE.with_suffix('.json')
    blob=(json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode()
    if sys.argv[1:]==['--record']:
        with p.open('xb') as f:f.write(blob)
    saved=json.loads(p.read_bytes())
    assert saved.pop('runtime') and {k:v for k,v in json.loads(blob).items() if k!='runtime'}==saved


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    main()
