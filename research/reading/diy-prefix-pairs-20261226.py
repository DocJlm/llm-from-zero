"""Trace original tokenizer, data writer, shifted labels and a fixed CPU causal forward on six new rows."""
from contextlib import redirect_stdout,redirect_stderr
from hashlib import sha256,sha1
from importlib.metadata import version
from io import StringIO
import ast
import json
import math
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory

import numpy as np
import torch
from tokenizers import Tokenizer
from tokenizers.pre_tokenizers import ByteLevel

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
REPO='datawhalechina/diy-llm'
PIN='3afe8d3883167c1417d796f50c24e1f039f34a01'
MAN=ROOT/'research/manifests'
TABLE=json.loads((MAN/'datawhalechina--diy-llm.json').read_bytes())
assert TABLE['repository']==REPO and TABLE['commit']==PIN
FILES={r['path']:r for r in TABLE['files']}
DIR=ROOT/'.references'/REPO/'coursework'
MODEL='assignment3-scaling/model.py'
TRAIN='assignment3-scaling/train.py'
WRITER='assignment1-basics/get_train_data.py'
VOCAB='assignment3-scaling/tokenizer.json'
WRITER_VOCAB='assignment1-basics/bpe_tokenizer/tokenizer.json'
EXTRA='assignment1-basics/Assignment1_Ablations/tokenizer.json'
PINS={
    MODEL:'a1b17bff2c6ae150c1376e46b01fe5583781431adee68c87f63df38d4f4989e1',
    TRAIN:'cd48a33744c5396f0406c31088085055603ff8007d71351599b06d0a09fef70a',
    WRITER:'38ec1c7cce6e754dce6fc10cc33dab0c0c7b880e40ded6c78ac275fe1c70b964',
    VOCAB:'7d05487da977e78716bb49a2299bbee7261787994b62893c411c4120dc9af0f6',
    WRITER_VOCAB:'45a558396e9436a48d81c73ebb0d3cd588a10b0b1918bf13e5b8c3fb2063b448',
    EXTRA:'7d05487da977e78716bb49a2299bbee7261787994b62893c411c4120dc9af0f6'
}


def encode(obj):
    return (json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()


def sha(raw):
    return sha256(raw).hexdigest()


def load():
    data={}
    for name,h in PINS.items():
        r=FILES['coursework/'+name]
        raw=(DIR/name).read_bytes()
        assert sha(raw)==h and r['bytes']==len(raw)
        assert sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==r['blob_sha']
        data[name]=raw
    return data


def modules(data):
    # Pin all upstream bytes before using only the reviewed CPU methods. No CLI, checkpoint or network.
    writer={'__name__':'fixed_writer'}
    exec(compile(data[WRITER],WRITER,'exec'),writer)
    train=ast.parse(data[TRAIN])
    dataset,=[n for n in train.body if isinstance(n,ast.ClassDef) and n.name=='CausalMemmapDataset']
    namespace=dict(Dataset=torch.utils.data.Dataset,np=np,torch=torch)
    exec(compile(ast.Module(body=[dataset],type_ignores=[]),TRAIN,'exec'),namespace)
    model={'__name__':'fixed_transformer'}
    exec(compile(data[MODEL],MODEL,'exec'),model)
    return writer,namespace[dataset.name],model['BasicsTransformerLM']


def inspect_vocab(data):
    doc=json.loads(data[VOCAB])
    assert data[VOCAB]==data[EXTRA] and data[VOCAB]!=data[WRITER_VOCAB]
    assert doc==json.loads(data[WRITER_VOCAB])
    vocab=doc['model']['vocab']
    assert len(vocab)==50257 and sorted(vocab.values())==list(range(50257))
    assert doc['normalizer']==dict(type='NFKC') and not doc['model']['byte_fallback']
    assert doc['pre_tokenizer']['type']=='ByteLevel' and doc['pre_tokenizer']['add_prefix_space']
    assert not doc['model']['fuse_unk'] and vocab[doc['model']['unk_token']]==1
    alphabet=set(ByteLevel.alphabet())
    assert len(alphabet)==256 and len(alphabet&vocab.keys())==178
    assert len(doc['added_tokens'])==5 and len(doc['model']['merges'])==50074
    for i,(a,b) in enumerate(doc['model']['merges'],183):
        assert max(vocab[a],vocab[b])<i==vocab[a+b]
    tokenizer=Tokenizer.from_str(data[VOCAB].decode())
    trace=[]
    for c in ['狗','狼']:
        raw=c.encode()
        assert tokenizer.normalizer.normalize_str(c)==c
        (part,span),=tokenizer.pre_tokenizer.pre_tokenize_str(c)
        assert span==(0,1)
        mapping=[vocab.get(symbol) for symbol in part]
        assert mapping==[149,141,161,None] and tokenizer.encode(c).ids==[149,141,161,1]
        trace.append(dict(text=c,utf8=list(raw),units=part,vocab=mapping))
    assert trace[0]['units'][-1]!=trace[1]['units'][-1]
    return tokenizer,trace


def sentences(words,tokenizer):
    return [dict(word=word,label=label,ids=tokenizer.encode(word).ids,
                 target=tokenizer.encode(' '+label).ids[0]) for word,label in zip(words,['A','B'],strict=True)]


def sequences(folder,writer,dataset,tokenizer,items):
    lines=[x['word']+' '+x['label'] for x in items]*2
    source=folder/'lines.txt'
    source.write_bytes(('\n'.join(lines)+'\n').encode())
    out=folder/'out.bin'
    random.seed(438)
    with redirect_stdout(StringIO()),redirect_stderr(StringIO()):
        writer['build_random_data_bin'](str(source),str(DIR/WRITER_VOCAB),str(out),target_samples=len(lines))
    raw=np.fromfile(out,dtype=np.int32)
    eos=tokenizer.token_to_id('<|eos|>')
    assert eos==4 and len(raw)%4==0
    width=len(raw)//4
    assert raw.reshape(4,width).tolist()==[x['ids']+[x['target'],eos] for x in items]*2
    blocks=dataset(str(out),width)
    assert len(blocks)==2 and (len(raw)-1)//width==3
    pairs=[blocks[i] for i in range(len(blocks))]
    del blocks
    x=torch.stack([u for u,v in pairs])
    y=torch.stack([v for u,v in pairs])
    assert x.tolist()==raw[:width*2].reshape(2,width).tolist()
    assert y.tolist()==raw[1:width*2+1].reshape(2,width).tolist()
    assert y[:,-3].tolist()==[371,306] and x[:,-2].tolist()==[371,306]
    assert torch.equal(x[:,1:],y[:,:-1]) and y[:,-1].tolist()==[149,149]
    return x,dict(source=sha(source.read_bytes()),binary=sha(raw.tobytes()),tokens=len(raw),context=width,
                  reported_blocks=2,possible_blocks=3,label_logit_column_zero_based=width-3,x=x.tolist(),y=y.tolist())


def rng():
    return sha(torch.get_rng_state().numpy().tobytes())


def tiny(model,p):
    torch.manual_seed(531)
    net=model(vocab_size=50257,context_length=12,d_model=16,num_layers=1,num_heads=2,d_ff=32,
              attn_pdrop=0.0,residual_pdrop=p).cpu()
    net.eval()
    assert all(not module.training for module in net.modules())
    return net


def forward(net,x,same):
    # Compare the column just before the answer. The actual answer at the following column is masked.
    prefix=x[:,:-2]
    assert torch.equal(prefix[0],prefix[1])==same
    before=rng()
    outputs=net(x)
    alone=net(prefix)[:,-1]
    swapped=x.clone()
    swapped[:,-2]=x.flip(0)[:,-2]
    changed=net(swapped)
    assert before==rng()
    torch.testing.assert_close(outputs[:,-3],alone,rtol=1e-5,atol=1e-6)
    assert torch.equal(outputs[:,:-2],changed[:,:-2])
    assert not torch.equal(outputs[:,-2],changed[:,-2])
    logits=outputs[:,-3]
    diff=int(torch.count_nonzero(logits[0]-logits[1]))
    assert bool(diff)!=same
    return dict(all_scores=logits.shape[-1],unequal_scores=diff,
                future_label_changes_preceding_scores=False,
                max_prefix_difference=float((logits-alone).abs().max()),
                max_pair_difference=float((logits[0]-logits[1]).abs().max()))


def evaluation_dropout(model,source,x):
    lines=source.decode().splitlines()
    calls=[i for i,s in enumerate(lines,1) if 'F.dropout(' in s]
    assert len(calls)==3
    for i in calls:
        assert 'training' not in lines[i-1]
    net=tiny(model,.1)
    state=torch.get_rng_state()
    first=net(x)
    assert not torch.equal(state,torch.get_rng_state())
    second=net(x)
    assert not torch.equal(first,second)
    torch.set_rng_state(state)
    assert torch.equal(first,net(x))
    return dict(residual_probability=.1,eval=True,functional_calls=calls,random_state_advanced=True,
                repeated_equal=False,after_rng_restore_equal=True)


def score_rules():
    # Independent per-row guesses from two labels. A correct in row 1, B correct in row 2.
    rows=[]
    for p in range(101):
        for q in range(101):
            expected=(p+100-q)/200
            if p==q:
                assert expected==.5
            loss=-(math.log(p/100)+math.log((100-q)/100))/2 if p and q<100 else None
            rows.append((p,q,expected,loss))
    shared=[r for r in rows if r[0]==r[1] and r[3] is not None]
    best=min(shared,key=lambda r:r[3])
    assert best[:2]==(50,50) and best[3]==math.log(2)
    assert [(r[0],r[1]) for r in rows if r[2]==1]==[(100,0)]
    return dict(steps=101,settings=len(rows),shared_minimum=best[3],shared_equal_guess=best[:2],
                zero_target_probability=sum(r[3] is None for r in rows))


def run():
    assert sys.byteorder=='little'
    torch.set_num_threads(1)
    data=load()
    tokenizer,trace=inspect_vocab(data)
    writer,dataset,model=modules(data)
    ui=[]
    reports=[]
    with torch.no_grad():
        net=tiny(model,0.)
        for i,words in enumerate([['狗','狼'],['小狗','小狼'],['小狗','灰狼']]):
            items=sentences(words,tokenizer)
            assert [x['target'] for x in items]==[371,306]
            with TemporaryDirectory() as tmp:
                x,row=sequences(Path(tmp),writer,dataset,tokenizer,items)
            assert x.shape[1]==(6 if i==0 else 9)
            assert x[0,-5:-2].tolist()==x[1,-5:-2].tolist()==[141,161,1]
            row.update(forward=forward(net,x,i!=2))
            if i==0:
                check=evaluation_dropout(model,data[MODEL],x)
            reports.append(row)
            ui.append(items)
    result=dict(repository=REPO,pin=PIN,pins=PINS,script=sha(SELF.read_bytes()),data=sha(encode(ui)),
                packages={p:version(p) for p in ['torch','tokenizers','numpy','tqdm']},
                torch_runtime=torch.__version__,prefixes=trace,rows=reports,dropout=check,quiz=score_rules(),
                parameters=sum(p.numel() for p in net.parameters()),seed=531,
                scope='Synthetic input, untrained CPU forward, no optimizer step or upstream checkpoint')
    files=[(MAN/(SELF.stem+'.json'),result),(ROOT/'docs/.vitepress/theme/data/animal-prefixes.json',ui)]
    for p,record in files:
        if sys.argv[1:]==['--record']:
            p.write_bytes(encode(record))
        else:
            assert p.read_bytes()==encode(record),p.name
    print([r['forward'] for r in reports],check)


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--record']):
        raise SystemExit('Use --record only for the first capture.')
    run()
