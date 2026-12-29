"""Replay the two downloaded experiment bundles, the standalone listings and the interactive examples."""
import argparse
from decimal import Decimal, localcontext
from hashlib import sha256
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ENTRY = {20:'text_tokenization',21:'language_objectives',23:'language_generation',
         25:'attention',27:'multihead_position',28:'decoder'}


def command(args, folder):
    p = subprocess.run([sys.executable,'-B','-X','utf8',*map(str,args)],cwd=folder,
                       env=dict(os.environ,PYTHONIOENCODING='utf8',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1'),
                       encoding='utf8',capture_output=True,timeout=120)
    assert p.returncode == 0,(args,p.stderr[-1500:])
    return p


def module(path):
    spec = importlib.util.spec_from_file_location(path.stem,path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def sampling_cases():
    cases = []
    with localcontext() as ctx:
        ctx.prec = 70
        for temp in ['0.5','1','2']:
            for k in range(5):
                for cutoff in ['1','0.9','0.75','0.6','0.5']:
                    weights = [p**(Decimal(1)/Decimal(temp)) for p in map(Decimal,['.5','.25','.15','.1'])]
                    if k:
                        weights[k:] = [Decimal(0)]*(4-k)
                    if cutoff!='1':
                        limit = Decimal(cutoff)*sum(weights)
                        end = next(i for i in range(1,5) if sum(weights[:i])>=limit)
                        weights[end:] = [Decimal(0)]*(4-end)
                    total = sum(weights)
                    choices = ''.join('ABCD'[next(j for j in range(4) if 100*sum(weights[:j+1])>u*total)]
                                      for u in range(100))
                    cases.append(dict(temperature=temp,k=k,p=cutoff,probabilities=[float(w/total) for w in weights],
                                      draws=choices))
    return cases


def verify_labs(folder):
    labs = []
    reports = {}
    for path in sorted((folder/'labs').iterdir()):
        number = int(path.name[:2])
        dest = folder/'results'/str(number)
        flag = '--output' if number in (20,21) else '--out'
        cli = path/(ENTRY[number]+'.py')
        command([cli,flag,dest],folder)
        r = json.loads((dest/'report.json').read_bytes())
        test = command([path/'check_examples.py'],folder)
        match = re.search(r'Ran (\d+) tests?',test.stderr)
        assert match and test.stderr.strip().endswith('OK')
        labs.append(dict(number=number,script=cli.name,checks=int(match[1]),outputs=sorted(f.name for f in dest.iterdir())))
        reports[number] = r
    return labs,reports


def verify_listings(folder,part):
    results = []
    for page in sorted(next((ROOT/'docs/zh-cn/course').glob(f'{part:02d}-*')).glob('*.md')):
        s=page.read_text('utf8')
        number=int(re.search(r'^order: (\d+)$',s,re.M)[1])
        runs=[]
        blocks = [(i, code) for i,(lang,code) in enumerate(re.findall(
            r'^`{3}([^\n]*)\n(.*?)^`{3}',s,re.M|re.S)) if lang == 'python']
        if number in (601,605):
            # The second example explicitly continues the first in the same script.
            assert len(blocks)==2
            blocks=[(blocks[0][0],'\n'.join(body for _,body in blocks))]
        elif number==606:
            # decoder_fragments supplies the model for the six class excerpts.
            assert len(blocks)==8
            blocks=blocks[6:]
        for i,code in blocks:
            path=folder/f'example-{number}-{i}.py'
            path.write_text(code,encoding='utf8')
            p=command([path],folder)
            runs.append(dict(block=i,stdout=p.stdout.strip(),stderr=p.stderr.strip()))
        results.append(dict(number=number,sha256=sha256(page.read_bytes()).hexdigest(),runs=runs))
    return sorted(results,key=lambda row:row['number'])


def decoder_fragments(folder):
    """Execute the chapter's six excerpts in the context of the packaged Lab28 model."""
    import torch
    from torch.nn import functional as F
    sys.path.insert(0,str(folder/'labs/28-transformer-block'))
    import decoder
    page=ROOT/'docs/zh-cn/course/06-transformer/decoder-block.md'
    code=re.findall(r'^`{3}python\n(.*?)^`{3}',page.read_text('utf8'),re.M|re.S)
    assert len(code)==8
    code=code[:6]
    decoder.configure_cpu()
    model=decoder.TinyDecoder(decoder.Config()).eval()
    ctx=dict(torch=torch,math=math,F=F)
    exec(code[0],ctx)
    ids,targets=ctx['ids'],ctx['targets']
    assert all(torch.equal(a,b) for a,b in zip((ids,targets),decoder.make_batch(),strict=True))
    batch,time=ids.shape
    width=model.config.width
    ctx.update(time=time,token_embedding=model.token_embedding,position_embedding=model.position_embedding)
    exec(code[1],ctx)
    x=ctx['x']
    torch.testing.assert_close(x,model.embed(ids))
    block=model.blocks[0]
    attention=block.attention
    normalized=block.norm1(x)
    per_head=width//attention.heads
    q,k,v=[t.reshape(batch,time,attention.heads,per_head).transpose(1,2)
           for t in attention.qkv(normalized).chunk(3,dim=-1)]
    ctx.update(q=q,k=k,v=v,batch=batch,width=width,head_width=per_head,allowed=attention.allowed)
    exec(code[2],ctx)
    torch.testing.assert_close(attention.out(ctx['joined']),attention(normalized))
    exec(code[3],ctx)
    torch.testing.assert_close(ctx['forward'](block,x),block(x))
    logits=model(ids)
    ctx.update(logits=logits)
    exec(code[4],ctx)
    torch.testing.assert_close(ctx['loss'],decoder.language_loss(logits,targets))
    ctx.update(self=model)
    exec(code[5],ctx)
    assert model.head.weight is model.token_embedding.weight
    return dict(blocks=len(code),ids=list(ids.shape),hidden=list(x.shape),weights=list(ctx['weights'].shape),
                logits=list(logits.shape),nll=ctx['loss'].item(),tied_parameters=sum(p.numel() for p in model.parameters()))


def check_text(folder,reports):
    lab20=folder/'labs/20-text-tokenization'
    bpe=module(lab20/'text_tokenization.py')
    codec_file=folder/'labs/21-language-objectives/tokenizer.json'
    fixed=json.loads(codec_file.read_bytes())
    corpus=json.loads((lab20/'corpus.json').read_bytes())
    assert fixed==reports[20]['tokenizer']
    examples=corpus+[dict(id='empty',text=''),dict(id='literal',text='<eos>')]
    rows=[]
    for item in examples:
        steps=[]
        for count in range(3):
            model=bpe.ByteBPE(fixed['merges'][:count])
            ids=model.encode(item['text'])
            assert model.decode(ids)==item['text']
            steps.append(ids)
        rows.append(dict(id=item['id'],text=item['text'],steps=steps))
    g=module(folder/'labs/23-language-generation/language_generation.py')
    boundary=[]
    for tokens,expected in [(['我','用','AI'],.9),(['我','用','用','AI'],.4)]:
        actual=math.exp(g.model_logits(tokens)[g.TOKENS.index('。')])
        assert math.isclose(actual,expected,abs_tol=1e-14)
        boundary.append(dict(prefix=tokens,period=actual))
    windows=reports[23]['windows']
    for step,coverage in [(1,8),(3,8),(4,6)]:
        block=windows[f'stride_{step}']
        assert len(set(block['scored_positions']))==len(block['scored_positions'])==coverage
    assert reports[21]['one_step']['count']==13
    result=dict(bpe=rows,context=boundary,valid_positions=13,windows={k:v['stats'] for k,v in windows.items()},
                weighted_ppl=reports[23]['aggregation']['correct_token_weighted']['perplexity'])
    assert math.isclose(result['weighted_ppl'], 2**(7/4))
    return result


def check_transformer(folder,reports):
    attention=module(folder/'labs/25-attention/attention.py')
    examples=[]
    for mode in ['causal','unmasked','leak']:
        for changed in [False,True]:
            x=[[1.,0.],[0.,1.],([10.,-5.] if changed else [1.,1.])]
            values=attention.example(attention.mix_future(x) if mode=='leak' else x,causal=mode!='unmasked')
            examples.append(dict(mode=mode,changed=changed,values=values))
    tiny=reports[28]
    parameter_count=7*8+8*8+2*(4*(8*8+8)+2*(2*8)+(8*32+32)+(32*8+8))+2*8+7*8
    assert parameter_count==tiny['parameters']['actual_unique_total']==1936
    assert parameter_count-7*8==tiny['parameters']['tied_unique_total']==1880
    budget=tiny['parameters']['budget']
    return dict(attention=examples,parameters=budget,total=tiny['parameters']['actual_unique_total'],
                tied=tiny['parameters']['tied_unique_total'],valid=tiny['batch']['valid_targets'],
                causal=tiny['causality'])


def replay(downloads):
    bundles=json.loads((HERE/'parts05-06-bundles.json').read_bytes())
    records=[]
    for part,bundle in zip([5,6],bundles,strict=True):
        path=Path(bundle['path'])
        archive=(downloads/path.name) if downloads else ROOT/path
        assert sha256(archive.read_bytes()).hexdigest()==bundle['sha256']
        with TemporaryDirectory() as work, ZipFile(archive) as z:
            assert z.testzip() is None
            z.extractall(work)
            folder=Path(work)/path.stem
            for name,h in bundle['members'].items():
                assert sha256((folder/name).read_bytes()).hexdigest()==h
            labs,reports=verify_labs(folder)
            listings=verify_listings(folder,part)
            checks=check_text(folder,reports) if part==5 else check_transformer(folder,reports)
            if part==6:
                checks['decoder_fragments']=decoder_fragments(folder)
            records.append(dict(part=part,archive=path.name,archive_sha256=bundle['sha256'],labs=labs,
                                listings=listings,checks=checks))
    return records


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--downloads',type=Path)
    args=parser.parse_args()
    values=replay(args.downloads)
    evidence=dict(python=sys.version.split()[0],source='browser download' if args.downloads else 'packaged files',
                  parts=values,sampling=sampling_cases())
    (HERE/'parts05-06-replay.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print([(r['part'],sum(l['checks'] for l in r['labs']),sum(len(p['runs']) for p in r['listings'])) for r in values])
