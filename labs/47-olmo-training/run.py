"""Run Lab47's small original calculations. Output is new-only, never a training claim."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path

import torch

from checks import run_checks
from mechanisms import losses, parameter_average, query_example, resource_ledger, rms_norm, training_cost, two_layer

HERE=Path(__file__).resolve().parent


def serialize(value):
    if isinstance(value,torch.Tensor):return value.detach().cpu().tolist()
    if isinstance(value,dict):return {k:serialize(v) for k,v in value.items()}
    if isinstance(value,(tuple,list)):return [serialize(v) for v in value]
    return value


def calculate():
    torch.set_num_threads(1)
    dtype=torch.float64
    model_config=json.loads((HERE/'models.json').read_text(encoding='utf8'))
    models=model_config['models']
    checks=run_checks(models)
    q=torch.tensor([1.,2.,10.,20.],dtype=dtype,requires_grad=True)
    gain=torch.tensor([.8,1.2,.9,1.1],dtype=dtype)
    normalization={mode:query_example(q,gain,per_head=mode=='per_head') for mode in ['full_projection','per_head']}
    normalization['input']=q
    normalization['gain']=gain
    normalization['full_jacobian']=torch.autograd.functional.jacobian(lambda x:rms_norm(x,gain),q)
    base_logits=torch.tensor([[0.,math.log(2.),math.log(3.)]],dtype=dtype)
    labels=torch.tensor([2])
    offset=torch.tensor(10.,dtype=dtype,requires_grad=True)
    offset_updates=[]
    for step in range(9):
        ce,z=losses(base_logits+offset,labels,multiplier=.01)
        gradient,=torch.autograd.grad(z,offset)
        offset_updates.append(dict(step=step,offset=offset.item(),ce=ce.item(),z=z.item(),gradient=gradient.item()))
        if step<8:offset=(offset-5*gradient).detach().requires_grad_(True)
    assert offset_updates[-1]['z']<offset_updates[0]['z']
    assert max(abs(row['ce']-math.log(2)) for row in offset_updates)<1e-14
    # This is a real update of one scalar offset, not training a language model.
    first=torch.tensor([[1.],[-1.]],dtype=dtype)
    second=torch.tensor([[1.,1.]],dtype=dtype)
    inputs=torch.tensor([[-2.],[-.5],[0.],[1.],[3.]],dtype=dtype)
    original=(first,second)
    permuted=(first.flip(0),second.flip(1))
    scaled=(torch.tensor([[2.],[-.5]],dtype=dtype),torch.tensor([[.5,2.]],dtype=dtype))
    soup={}
    for name,other in [('hidden_permutation',permuted),('same_coordinate_rescaling',scaled)]:
        avg=parameter_average([original,other],[.5,.5])
        first_output=two_layer(inputs,*original);second_output=two_layer(inputs,*other)
        ensemble=(first_output+second_output)/2
        merged=two_layer(inputs,*avg)
        assert torch.equal(first_output,second_output)
        assert not torch.allclose(merged,ensemble)
        soup[name]=dict(first_parameters=original,second_parameters=other,averaged_parameters=avg,
                        first_output=first_output,second_output=second_output,output_average=ensemble,parameter_average_output=merged)
    lineage={
        'pre':dict(tokens=1000,parents=[]),
        'mid_a':dict(tokens=100,parents=['pre']),
        'mid_b':dict(tokens=200,parents=['pre']),
        'mid_soup':dict(tokens=0,parents=['mid_a','mid_b']),
        'long':dict(tokens=50,parents=['mid_soup']),
        'long_checkpoint_average':dict(tokens=0,parents=['long']),
    }
    resources=[]
    for model in models:
        ledger=resource_ledger(model,batch=1,length=model['context'])
        resources.append(dict(name=model['name'],batch=1,length=model['context'],element_bytes=2,**ledger))
    sources={name:sha256((HERE/name).read_bytes()).hexdigest() for name in ['run.py','mechanisms.py','checks.py','models.json']}
    return serialize(dict(scope='Original CPU arithmetic, one scalar optimization, source-backed integer resource estimates. No real OLMo weights, training quality, throughput or cloud costs measured.',
                          floating_point='float64; resource element bytes explicitly2',checks=checks,
                          normalization=normalization,z_loss=dict(multiplier=.01,offset_learning_rate=5,base_logits=base_logits,labels=labels,updates=offset_updates),
                          soup=dict(inputs=inputs,cases=soup),lineage=dict(nodes=lineage,final=training_cost(lineage,'long_checkpoint_average'),single_mid_a=training_cost(lineage,'mid_a')),
                          resources=resources,source_sha256=sources))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True,help='New report.json; existing files are refused.')
    args=parser.parse_args()
    if args.output.exists():parser.error('output already exists; choose a new file')
    result=calculate()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open('x',encoding='utf8') as out:json.dump(result,out,ensure_ascii=False,indent=2,allow_nan=False)
    print(json.dumps(dict(passed=result['checks']['passed'],max_z_gradient_difference=result['checks']['max_z_gradient_difference'],
                          final_z=result['z_loss']['updates'][-1]['z'],lineage_tokens=result['lineage']['final']['tokens']),ensure_ascii=False))


if __name__=='__main__':main()
