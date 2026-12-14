"""Replay only the three named reward functions and two zero tests, without loading weights."""
import ast
from decimal import Decimal
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import torch
import safetensors
from safetensors.torch import save_file,load_file

from systems_image_batch import ImageBatch
from systems_media_evidence import digest

PRIOR='ee7d0bea518b6f965c90b6750a888d01f12590bce125ce159491b5b88e778b30'


def scores(code):
    names=['match_format_approximately','check_answer','check_numbers']
    trainer,=[n for n in ast.walk(ast.parse(code[28])) if isinstance(n,ast.Call) and
              isinstance(n.func,ast.Name) and n.func.id=='GRPOTrainer']
    actual,=[[n.id for n in kw.value.elts] for kw in trainer.keywords if kw.arg=='reward_funcs']
    assert actual==names
    ctx=dict(re=re,tokenizer=SimpleNamespace(eos_token='<|im_end|>'),print=lambda *a:None,
             reasoning_end='<end_working_out>',solution_start='<SOLUTION>',solution_end='</SOLUTION>')
    for marker in ('reasoning_end','solution_start','solution_end'):
        assert ctx[marker] in code[2]
    # Drop imports, the display cell and example print calls. Do not run trainer code.
    for i in [19,22,23,24,25]:
        tree=ast.parse(code[i])
        tree.body=[n for n in tree.body if isinstance(n,(ast.Assign,ast.FunctionDef,ast.Global))]
        exec(compile(tree,f'cell-{i}','exec'),ctx)
    examples=[('8','8'),('8',' 8 '),('8','8.0'),('8','9'),('8','8+1'),
              ('0','0'),('0','0.0'),('1000','1,000'),('1','1e3'),('8',None)]
    examples.extend(('4',s) for s in ['8/2','4/2','4/0','4','4.0','5','4e1','4/1'])
    a=[y for y,_ in examples]
    replies=['missing' if value is None else
             ctx['reasoning_end']+ctx['solution_start']+value+ctx['solution_end'] for _,value in examples]
    data=dict(prompts=[[dict(content='fixture')]]*len(replies),
              completions=[[dict(content=s)] for s in replies],answer=a)
    cols=[ctx[k](**data) for k in names]
    table=[]
    for (gold,response),values in zip(examples,zip(*cols,strict=True),strict=True):
        match=ctx['match_numbers'].search(replies[len(table)])
        table.append(dict(gold=gold,field=response,parts=list(values),sum=sum(values),
                          numeric_capture=match.group(1) if match else None))
    assert table[0]['parts']==[1.5,5.0,3.5]
    assert table[5]['sum']==10 and table[6]['sum']==.5
    assert Decimal('0')==Decimal('0.0')
    assert table[8]['parts']==[1.5,-2.5,3.5] and Decimal('1e3')==1000
    assert table[9]['sum']==-7.5
    assert [item['sum'] for item in table[10:]]==[-4.5,.5,.5,10,7,-2.5,2.5,.5]
    return dict(functions=names,illustrative_sums=table)


def matrix_test(code,md):
    # Values are supplied to the exact AST nodes, not to the notebook's file loader.
    tree=ast.parse(code[31])
    calc,=[n for n in ast.walk(tree) if isinstance(n,ast.Assign) and n.targets[0].id=='n_zeros']
    test,=[n for n in ast.walk(tree) if isinstance(n,ast.Assert)]
    other,=[line.strip() for line in md.splitlines() if line.strip().startswith('assert n_zeros.item()')]
    checks=[compile(ast.Expression(e),'frozen-test','eval') for e in
            [calc.value,test.test,ast.parse(other).body[0].test]]
    z=torch.zeros((2,2),dtype=torch.float32)
    eye=torch.eye(2)
    a=torch.tensor([[1.,1.],[0.,0.]])
    b=torch.tensor([[0.,1.],[0.,1.]])
    assert torch.count_nonzero(a)>0 and torch.count_nonzero(b)>0 and torch.equal(b@a,z)
    samples={'zero':z,'unchanged_nonzero':eye,'one_nonzero':torch.diag(torch.tensor([1.,0.])),
             'nonfinite':torch.full_like(z,float('nan')),'one_element_zero':torch.zeros(1)}
    results={}
    with TemporaryDirectory() as tmp:
        target=Path(tmp)/'states.safetensors'
        save_file(samples,target)
        saved=load_file(target,device='cpu')
        assert set(samples)==set(saved)
        for name in sorted(samples):
            t=saved[name]
            torch.testing.assert_close(t,samples[name],rtol=0,atol=0,equal_nan=True)
            ctx={'__builtins__':{},'tensor':t}
            ctx['n_zeros']=eval(checks[0],ctx)
            results[name]=dict(count=t.numel(),zero_fraction=ctx['n_zeros'].item(),
                               notebook_accepts=eval(checks[1],ctx),markdown_accepts=eval(checks[2],ctx),
                               finite=torch.isfinite(t).all().item())
    assert results['zero']['notebook_accepts'] and not results['zero']['markdown_accepts']
    assert not results['one_element_zero']['notebook_accepts']
    for name in ['nonfinite','unchanged_nonzero']:
        assert results[name]['markdown_accepts'] and results[name]['notebook_accepts']
    return dict(tensors=results,low_rank=dict(A=a.tolist(),B=b.tolist(),BA=(b@a).tolist()),
                torch=torch.__version__,safetensors=safetensors.__version__,device='cpu')


def main():
    batch=ImageBatch(__file__,'self-qwen3-20261214',PRIOR,[*range(797,809),810,811,812,813,815,816,819,820])
    raw=batch.document(r'models/Qwen3/10-.*\.ipynb')
    cells=json.loads(raw)['cells']
    assert len(cells)==34 and not any(c.get('outputs') for c in cells)
    code=[''.join(c['source']) for c in cells]
    assert digest('\0'.join(code[i] for i in [19,22,23,24,25,31]).encode())==(
        '340ce150e63e2b1acb0fb7f90c7f9f520b936cd58e13fc914081b0f9fdcb7fee')
    md=batch.document(r'models/Qwen3/10-.*\.md')
    assert re.search(r'reward_funcs\s*=\s*\[\s*.*?\bmatch_format_exactly,',md,re.S)
    assert 'max_steps = 100' in code[27]
    source=batch.document(r'models/Qwen3/09-.*\.md')
    assert all(s in source for s in ['int(len(data_list) * 0.9)','eval_steps=100','logging_steps=10',
                                       'gradient_accumulation_steps=4','num_train_epochs=2'])
    assert int((2166+241)*.9)==2166 and 10+111==121
    assert batch.corpus.media[811]['blob_sha']==batch.corpus.media[815]['blob_sha']
    batch.finish(dict(rewards=scores(code),checks=matrix_test(code,md),
                      transcribed=dict(row_804=[2166,241],row_806=dict(step=500,train=1.2042,eval=1.1426),
                                       row_813=[0,-3,-2,-2.5],row_820=[10,111,121])),19)


if __name__=='__main__':
    main()
