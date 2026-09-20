"""Independent scalar, analytic and finite-difference checks for the small lab."""
import math

import torch

from mechanisms import losses, parameter_average, query_example, resource_ledger, rms_norm, training_cost, two_layer


def run_checks(models):
    checked=[]
    q=torch.tensor([1.,2.,10.,20.],dtype=torch.float64,requires_grad=True)
    gain=torch.tensor([.8,1.2,.9,1.1],dtype=torch.float64)
    result=rms_norm(q,gain)
    s=math.sqrt(sum(x*x for x in q.tolist())/4+1e-6)
    expected=torch.tensor([g*x/s for x,g in zip(q.tolist(),gain.tolist())],dtype=q.dtype)
    assert torch.allclose(result,expected,atol=1e-15,rtol=0)
    jacobian=torch.autograd.functional.jacobian(lambda x:rms_norm(x,gain),q)
    analytic=torch.tensor([[gain[i].item()*((1/s if i==j else 0)-q[i].item()*q[j].item()/(4*s**3))
                            for j in range(4)] for i in range(4)],dtype=q.dtype)
    assert (jacobian-analytic).abs().max()<1e-15
    checked.extend(['scalar RMSNorm','analytic full Jacobian'])
    local=torch.autograd.functional.jacobian(lambda x:query_example(x,gain,per_head=True)['query'].flatten(),q)
    assert local[0,2:].abs().max()==0 and jacobian[0,2:].abs().min()>0
    checked.append('cross-head coupling distinction')
    for per_head in [False,True]:
        outcome=query_example(q,gain,per_head=per_head)
        manual=[]
        for query in outcome['query'].tolist():
            logits=[sum(a*b for a,b in zip(query,key))/math.sqrt(2) for key in outcome['keys'].tolist()]
            exp=[math.exp(v-max(logits)) for v in logits]
            probabilities=[v/sum(exp) for v in exp]
            manual.append([sum(p*value[channel] for p,value in zip(probabilities,outcome['values'].tolist())) for channel in range(2)])
        assert torch.allclose(outcome['output'],torch.tensor(manual,dtype=q.dtype),atol=1e-15,rtol=0)
    checked.append('scalar attention output for both norm axes')
    logits=torch.tensor([[0.,math.log(2),math.log(3)],[5.,-2.,1.],[1.,-1.,2.]],dtype=q.dtype,requires_grad=True)
    targets=torch.tensor([2,-100,0])
    ce,z=losses(logits,targets)
    assert torch.allclose(ce,losses(logits+1000,targets)[0],atol=1e-13,rtol=0)
    grad,=torch.autograd.grad(z,logits)
    oracle=[]
    for row,target in zip(logits.tolist(),targets.tolist()):
        total=sum(math.exp(v) for v in row)
        oracle.append([0. if target==-100 else .01*math.log(total)*math.exp(v)/total for v in row])
    assert torch.allclose(grad,torch.tensor(oracle,dtype=q.dtype),atol=1e-15,rtol=0)
    checked.extend(['CE invariant under common shift','z-loss analytic gradient and ignored targets'])
    step=1e-5
    numerical=torch.empty_like(logits)
    for row in range(3):
        for col in range(3):
            plus=logits.detach().clone();minus=plus.clone()
            plus[row,col]+=step;minus[row,col]-=step
            numerical[row,col]=(losses(plus,targets)[1]-losses(minus,targets)[1])/(2*step)
    assert (grad-numerical).abs().max()<1e-10
    checked.append('z-loss finite differences')
    extreme=torch.tensor([[10000.,9999.,-10000.]],dtype=q.dtype)
    assert all(torch.isfinite(value) for value in losses(extreme,torch.tensor([0])))
    for bad in [torch.full((3,),-100),torch.tensor([2,-100,0])]:
        try:losses(logits,bad,-1 if (bad!=-100).any() else .01)
        except ValueError:pass
        else:raise AssertionError('invalid loss input accepted')
    checked.extend(['stable extreme logits','all-masked and negative coefficient rejected'])
    assert losses(logits,targets,0)[1]==0
    # Unequal valid counts: (one-row sum + two-row sum)/3, not equal batch averages.
    a=torch.tensor([[0.,0.,0.]],dtype=q.dtype);b=torch.tensor([[4.,0.,0.],[4.,0.,0.]],dtype=q.dtype)
    global_loss=losses(torch.cat([a,b]),torch.tensor([0,0,0]))[0]
    one=losses(a,torch.tensor([0]))[0];two=losses(b,torch.tensor([0,0]))[0]
    assert torch.allclose(global_loss,(one+2*two)/3) and not torch.allclose(global_loss,(one+two)/2)
    checked.extend(['zero coefficient really disables z','valid-token weighted accumulation'])
    first=torch.tensor([[1.],[-1.]],dtype=q.dtype);second=torch.ones((1,2),dtype=q.dtype)
    inputs=torch.tensor([[-2.],[-.5],[0.],[1.],[3.]],dtype=q.dtype)
    original=two_layer(inputs,first,second)
    permuted=two_layer(inputs,first.flip(0),second.flip(1))
    merged=two_layer(inputs,*parameter_average([(first,second),(first.flip(0),second.flip(1))],[.5,.5]))
    assert torch.equal(original,inputs.abs()) and torch.equal(original,permuted) and merged.abs().max()==0
    checked.extend(['hidden permutation preserves function','parameter soup fails under permutation'])
    nodes={'pre':dict(tokens=1000,parents=[]),'a':dict(tokens=100,parents=['pre']),
           'b':dict(tokens=200,parents=['pre']),'soup':dict(tokens=0,parents=['a','b']),
           'long':dict(tokens=50,parents=['soup']),'final':dict(tokens=0,parents=['long'])}
    assert training_cost(nodes,'final')['tokens']==1350
    assert training_cost(nodes,'a')['tokens']==1100
    checked.append('shared-prefix lineage counted once')
    invalid={'x':dict(tokens=1,parents=['y']),'y':dict(tokens=1,parents=['x'])}
    try:training_cost(invalid,'x')
    except ValueError:pass
    else:raise AssertionError('cycle accepted')
    checked.append('lineage cycle rejected')
    tiny=dict(width=4,layers=2,q_heads=2,kv_heads=1,head_dim=2,ffn=6,vocab=7,global_layers=1,window=3)
    ledger=resource_ledger(tiny,2,5)
    key=torch.zeros((2,2,5,1,2),dtype=torch.float16)
    assert ledger['full_length_kv_bytes']==2*key.untyped_storage().nbytes()
    assert ledger['conditional_compact_kv_bytes']==2*2*(5+3)*1*2*2
    assert ledger['parameters']==2*7*4+2*(16+8+8+16+72+8+4+2)+4
    checked.extend(['KV bytes versus real tiny storage','independent parameter enumeration'])
    for model in models:
        ledger=resource_ledger(model,1,65536)
        assert ledger['conditional_compact_kv_bytes']<=ledger['full_length_kv_bytes']
    checked.append('resource conditions on all frozen dimensions')
    return dict(passed=len(checked),checks=checked,max_z_gradient_difference=(grad-numerical).abs().max().item())
