from pathlib import Path
import argparse,json,math,copy
import torch
import torch.nn.functional as F
from model import Config,Editor,Attention,patchify,unpatchify,rope,flow_target,loss_parts,time_grid,condition_at
from spec import canonical,digest
def main(out):
    out.mkdir(parents=True,exist_ok=False);torch.set_num_threads(1);torch.manual_seed(151)
    checks=[];details={};autograd=0;attention_calls=0
    def check(name,value):assert value,name;checks.append(name)
    def close(name,a,b,atol=5e-6,rtol=5e-6):
        check(name,torch.allclose(a,b,atol=atol,rtol=rtol));return float((a-b).detach().abs().max())
    def rejects(name,fn):
        try:fn()
        except (ValueError,TypeError,KeyError):check(name,True)
        else:raise AssertionError(name)
    def independent_rope(x,coords):
        pieces=[];half=x.shape[-1]//2
        for axis in range(2):
            part=x[...,axis*half:(axis+1)*half].contiguous();z=torch.view_as_complex(part.reshape(*part.shape[:-1],half//2,2))
            freq=10000**(-torch.arange(half//2,dtype=x.dtype)/(half//2));phase=coords[:,axis,None]*freq[None]
            pieces.append(torch.view_as_real(z*torch.polar(torch.ones_like(phase),phase)).flatten(-2))
        return torch.cat(pieces,-1)
    x=torch.arange(2*3*16*16,dtype=torch.float64).reshape(2,3,16,16)
    manual=torch.stack([torch.cat([x[b,:,y:y+4,z:z+4].reshape(1,-1) for y in range(0,16,4) for z in range(0,16,4)]) for b in range(2)])
    close('patch_independent_order',patchify(x,4),manual,0,0);close('unpatchify_inverse',unpatchify(manual,16,4),x,0,0)
    q=torch.randn(2,4,7,8,dtype=torch.float64);coords=torch.tensor([[i//3,i%3] for i in range(7)],dtype=torch.float64)
    close('paired_2D_rope_complex_oracle',rope(q,coords),independent_rope(q,coords),1e-12,1e-12)
    close('rope_preserves_norm',rope(q,coords).square().sum(-1),q.square().sum(-1),1e-12,1e-12)
    c=Config(size=16,patch=4,width=32,heads=4,layers=2,ff=64);attn=Attention(c).double()
    with torch.no_grad():attn.q_norm.weight.copy_(torch.linspace(.7,1.3,8));attn.k_norm.weight.copy_(torch.linspace(1.4,.6,8))
    a=torch.randn(2,7,32,dtype=torch.float64);mask=torch.ones(2,7,7,dtype=torch.bool);mask[:,:,4]=False
    actual,_=attn(a,coords,mask);attention_calls+=1
    projected=(a@attn.qkv.weight.T).reshape(2,7,3,4,8);qq,kk,vv=[projected[:,:,i].permute(0,2,1,3) for i in range(3)]
    qq=independent_rope(qq,coords);kk=independent_rope(kk,coords)
    qq=qq/(qq.square().mean(-1,keepdim=True)+1e-6).sqrt()*attn.q_norm.weight;kk=kk/(kk.square().mean(-1,keepdim=True)+1e-6).sqrt()*attn.k_norm.weight
    expected=[]
    for b in range(2):
        hs=[]
        for h in range(4):hs.append((qq[b,h]@kk[b,h].T/math.sqrt(8)).masked_fill(~mask[b],-torch.inf).softmax(-1)@vv[b,h])
        expected.append(torch.stack(hs,1).reshape(7,32)@attn.out.weight.T)
    details['attention_oracle_max_abs']=close('attention_independent_head_oracle',actual,torch.stack(expected),1e-11,1e-11)
    m=Editor(c).double();tokens=torch.tensor([[1,3,8,13,2,0,0,0],[1,7,18,20,2,0,0,0]])
    source=torch.randn(2,3,16,16,dtype=torch.float64,requires_grad=True);current=torch.randn_like(source);time=torch.tensor([.2,.8],dtype=torch.float64)
    output=m(current,time,tokens,source,'clean');loss=output.square().mean();gs,gp=torch.autograd.grad(loss,(source,m.condition_proj.weight));autograd+=1
    check('source_gradient_finite_nonzero',torch.isfinite(gs).all() and gs.abs().max()>1e-9)
    check('condition_projection_gradient_nonzero',gp.abs().max()>1e-9)
    index=int(gp.abs().argmax());row,col=divmod(index,gp.shape[1]);old=float(m.condition_proj.weight[row,col].detach());vals=[];eps=1e-5
    with torch.no_grad():
        for delta in [eps,-eps]:
            m.condition_proj.weight[row,col]=old+delta;vals.append(float(m(current,time,tokens,source,'clean').square().mean()))
        m.condition_proj.weight[row,col]=old
    details['finite_difference']={'analytic':float(gp[row,col]),'numeric':(vals[0]-vals[1])/(2*eps)}
    check('condition_weight_finite_difference',math.isclose(details['finite_difference']['analytic'],details['finite_difference']['numeric'],rel_tol=2e-4,abs_tol=1e-8))
    with torch.no_grad():
        y1,p1=m(current,time,tokens,source,'clean',True);y2,p2=m(current*1.7,time,tokens,source,'clean',True)
        for i,(u,v) in enumerate(zip(p1,p2)):
            for j,(aa,bb) in enumerate(zip(u,v)):close(f'prefix_no_generation_dependency_{i}_{j}',aa,bb,0,0)
        check('dynamic_output_depends_on_current_image',(y1-y2).abs().max()>1e-5)
        for arm in ['clean','text']:
            cache=m.prefill(tokens,source,arm);copies=[tuple(v.clone() for v in kv) for kv in cache['layers']]
            full=m(current,time,tokens,source,arm);cached=m.forward_cached(current,time,cache)
            details[arm+'_cache_max_abs']=close(arm+'_cached_matches_full',cached,full,5e-6,5e-6)
            for i,(before,after) in enumerate(zip(copies,cache['layers'])):
                for j,(aa,bb) in enumerate(zip(before,after)):close(f'{arm}_prefix_cache_preserved_{i}_{j}',aa,bb,0,0)
        t1=m(current,time,tokens,source,'text');t2=m(current,time,tokens,source*0-10,'text');close('text_arm_does_not_read_source',t1,t2,0,0)
        batch=m(current,time,tokens,source,'clean');singles=torch.cat([m(current[i:i+1],time[i:i+1],tokens[i:i+1],source[i:i+1],'clean') for i in range(2)])
        close('batch_equals_separate_requests',batch,singles,5e-6,5e-6)
        oldpad=m.text.weight[0].clone();m.text.weight[0].fill_(19);pad=m(current,time,tokens,source,'clean');m.text.weight[0].copy_(oldpad)
        close('padding_embedding_is_not_visible_key',batch,pad,1e-11,1e-11)
        eta=torch.randn_like(source);noisy_now=condition_at(source,time,eta,'noisy');wrong=m.prefill(tokens,eta,'clean')
        stale=m.forward_cached(current,time,wrong);fresh=m(current,time,tokens,noisy_now,'noisy');details['deliberate_stale_noisy_cache_max_abs']=float((stale-fresh).abs().max())
        check('stale_noisy_prefix_changes_result',details['deliberate_stale_noisy_cache_max_abs']>1e-4)
        rejects('reject_noisy_prefix_reuse',lambda:m.prefill(tokens,noisy_now,'noisy'))
        good=m.prefill(tokens,source,'clean')
        for label,patch in [('owner',{'owner':0}),('arm',{'arm':'noisy'}),('layers',{'layers':good['layers'][:1]})]:
            bad={**good,**patch};rejects('reject_cache_'+label,lambda bad=bad:m.forward_cached(current,time,bad))
        bad=copy.deepcopy(good);bad['layers'][0][0][0,0,0,0]=float('nan');rejects('reject_cache_nonfinite',lambda:m.forward_cached(current,time,bad))
        m.head.weight.add_(0);rejects('reject_cache_after_parameter_update',lambda:m.forward_cached(current,time,good))
    rejects('reject_cache_with_grad_enabled',lambda:m.prefill(tokens,source,'clean'))
    rejects('reject_missing_clean_condition',lambda:m(current,time,tokens,None,'clean'))
    # Independent weighted objective and the global denominator for accumulation.
    pred=torch.randn(2,3,4,4,dtype=torch.float64,requires_grad=True);v=torch.randn_like(pred);s=torch.ones_like(pred);im=s.clone();s[0,:,:1,:1]=-1;s[1]=-1
    num,den=loss_parts(pred,v,s,im);w=torch.ones(2,1,4,4,dtype=torch.float64);w[0,:,:1,:1]=4;w[1]=4
    expected=((pred-v).square()*w).sum()/(w.sum()*3);close('weighted_loss_independent',num/den,expected,1e-12,1e-12)
    grad=torch.autograd.grad(num/den,pred,retain_graph=True)[0];autograd+=1
    parts=[loss_parts(pred[i:i+1],v[i:i+1],s[i:i+1],im[i:i+1]) for i in range(2)]
    grad_acc=torch.autograd.grad(sum(n for n,d in parts)/sum(d for n,d in parts),pred)[0];autograd+=1
    close('microbatch_global_denominator_gradient',grad,grad_acc,1e-12,1e-12)
    check('local_mean_average_is_different',abs(float(sum((n/d).detach() for n,d in parts)/2-expected.detach()))>1e-5)
    target=torch.randn(2,3,4,4);noise=torch.randn_like(target)
    x0,v0=flow_target(target,noise,torch.zeros(2));x1,v1=flow_target(target,noise,torch.ones(2))
    close('flow_t0_is_target',x0,target,0,0);close('flow_t1_is_noise',x1,noise,0,0);close('linear_velocity_noise_minus_target',v0,noise-target,0,0)
    grid=time_grid(8);state=noise.clone()
    for a,b in zip(grid[:-1],grid[1:]):state=state+(b-a)*v1
    close('Euler_constant_field_returns_target',state,target,1e-6,1e-6)
    close('clean_condition_is_source',condition_at(target,torch.ones(2),noise,'clean'),target,0,0)
    close('noisy_condition_endpoint_noise',condition_at(target,torch.ones(2),noise,'noisy'),noise,0,0)
    close('noisy_condition_endpoint_source',condition_at(target,torch.zeros(2),noise,'noisy'),target,0,0)
    check('text_condition_is_none',condition_at(target,torch.ones(2),noise,'text') is None)
    rejects('zero_steps_rejected',lambda:time_grid(0));rejects('nonfinite_shift_rejected',lambda:time_grid(8,float('nan')))
    default=Editor();default.eval()
    with torch.no_grad():dy=default(torch.randn(1,3,64,64),torch.tensor([.5]),tokens[:1],torch.randn(1,3,64,64),'clean')
    check('default_model_RGB64_output',dy.shape==(1,3,64,64) and torch.isfinite(dy).all())
    params=sum(p.numel() for p in default.parameters());details['default_parameter_count']=params
    details['resource_formulas']={'FP32_weight_bytes':4*params,'FP32_grad_and_Adam_two_moments_bytes':12*params,'FP32_weight_grad_Adam_subtotal':16*params,'prefix_KV_bytes_B1_FP32':3*2*4*72*16*4,'one_layer_attention_scores_B1_FP32':4*137*137*4,'not_peak_memory':True}
    sources=[{'path':p.name,'sha256':digest(p.read_bytes())} for p in sorted(Path(__file__).parent.glob('*.py'))]
    result={'passed':True,'checks':checks,'check_count':len(checks),'details':details,'calls':{'small_Editor':m.calls,'default_Editor':default.calls,'standalone_Attention':attention_calls,'autograd_calls':autograd,'optimizer_steps':0},'CPU_only':True,'torch':torch.__version__,'full_pretrained_model_runs':0,'learning_quality_claim':False,'sources':sources}
    (out/'result.json').write_bytes(canonical(result)+b'\n');print(json.dumps({'passed':True,'checks':len(checks),'calls':result['calls'],'parameters':params},ensure_ascii=False))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();main(a.out)
