"""Finite analytic/autograd/selected-source checks; no trained model or video generation."""
from pathlib import Path
from datetime import datetime,timezone
from fractions import Fraction as Q
import argparse,ast,hashlib,json,math,sys,traceback,types

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent


def identity(p):
    b=p.read_bytes();return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args();out=args.output.resolve()
    if out.exists():ap.error('Retain existing evidence; choose new output')
    out.mkdir(parents=True);inp=json.loads((HERE/'r-inputs-v1.json').read_bytes())
    report=dict(started_at=datetime.now(timezone.utc).isoformat(),command=sys.argv,checks=[],nodes=[],source_files=[],failure=None,
        inputs=[identity(HERE/p) for p in ['R_CONTINUATION_SPEC_V1.md','r-inputs-v1.json','r_continuation_probe.py']],
        source_commit=inp['source_commit'],trained_model_runs=0,optimizer_updates=0,GPU_used=False,full_pipeline_run=False,
        autograd_used=True,old_A06_rerun=False,pretrained_weights_downloaded=False)
    try:
        import torch
        assert torch.__version__=='2.9.1+cpu';torch.set_num_threads(1)
        report['runtime']=dict(python=sys.version,torch=torch.__version__,device='cpu',threads=1)
        man=json.loads((ROOT/'research/manifests/multimodal-video-generation-self-forcing-code-v1.json').read_bytes())
        assert man['commit']==inp['source_commit'];sources={r['source_path']:r for r in man['files']}
        for r in sources.values():assert all(identity(ROOT/r['path'])[k]==r[k] for k in ['path','bytes','sha256'])
        def cpu_attention(q,k,v):
            scores=torch.einsum('bqhd,bkhd->bhqk',q,k)/math.sqrt(q.shape[-1])
            return torch.einsum('bhqk,bkhd->bqhd',scores.softmax(dim=-1),v)
        env=dict(torch=torch,nn=torch.nn,math=math,attention=cpu_attention)
        def load(name,names,owner=None):
            p=ROOT/sources[name]['path'];s=p.read_text(encoding='utf8');pool=ast.parse(s).body
            if owner:pool=next(n for n in pool if isinstance(n,ast.ClassDef) and n.name==owner).body
            nodes=[n for n in pool if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in names]
            assert {n.name for n in nodes}==set(names)
            for n in nodes:report['nodes'].append(dict(file=name,name=(owner+'.' if owner else '')+n.name,start=n.lineno,end=n.end_lineno,
                sha256=hashlib.sha256(ast.get_source_segment(s,n).encode()).hexdigest()))
            exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'),env)
        load('utils/scheduler.py',['FlowMatchScheduler'])
        load('utils/wan_wrapper.py',['_convert_flow_pred_to_x0'],'WanDiffusionWrapper')
        load('wan/modules/causal_model.py',['causal_rope_apply','CausalWanSelfAttention'])
        report['source_files']=[sources[n] for n in sorted({r['file'] for r in report['nodes']})]
        report['substitutions']=['R07 external attention kernel replaced by CPU scaled dot-product softmax',
            'R07 controlled identity projections, no QK norm; max_attention_size=2 for one-token frames',
            'R06 only flow conversion method with scheduler carrier; no Wan constructor',
            'R01/R02/R03/R04/R05/R08 original teaching mechanisms, not upstream implementations']
        def t(v):return torch.tensor(v,dtype=torch.float64)
        def close(a,b,tol=1e-10):torch.testing.assert_close(a,t(b).reshape(a.shape),atol=tol,rtol=0)

        def gaussian():
            S=t(inp['covariance']);alpha=inp['alpha'];sigma=inp['sigma'];z=t(inp['noisy']).requires_grad_();a=t(inp['known_clean'])
            V=alpha**2*S+sigma**2*torch.eye(3,dtype=torch.float64)
            K=alpha*S@torch.linalg.inv(V);P=S-alpha*K@S;m=K@z;r=a-m[:2]
            loglike=-.5*r@torch.linalg.solve(P[:2,:2],r)
            score=torch.autograd.grad(loglike,z,retain_graph=True)[0]
            exact=m[2]+P[2,:2]@torch.linalg.solve(P[:2,:2],r)
            scored=m[2]+sigma**2/alpha*score[2]
            variance=P[2,2]-P[2,:2]@torch.linalg.solve(P[:2,:2],P[:2,2])
            close(exact,float(Q(inp['exact_conditional_mean'])));close(scored,exact.detach());close(variance,float(Q(inp['exact_conditional_variance'])))
            loss=(r*r).sum();gradient=torch.autograd.grad(loss,z,retain_graph=True)[0]
            explicit=-2*K[:2].T@r;close(gradient,explicit.detach())
            fd=[];base=z.detach();h=1e-6
            for i in range(3):
                step=torch.zeros_like(base);step[i]=h
                fd.append((((a-K[:2]@(base+step))**2).sum()-((a-K[:2]@(base-step))**2).sum()).item()/(2*h))
            close(gradient,fd,1e-7)
            approximate=m[2]-alpha/2*gradient[2];assert abs(approximate.item()-exact.item())>1e-3
            detached_loss=((a-(K@z).detach()[:2])**2).sum();assert not detached_loss.requires_grad and detached_loss.grad_fn is None
            return dict(gain=K.tolist(),posterior_covariance=P.tolist(),unconditioned_mean=m.detach().tolist(),
                exact_mean=exact.item(),exact_variance=variance.item(),score_adjusted_mean=scored.item(),
                approximate_RG_mean=approximate.item(),loss_sum=loss.item(),input_gradient=gradient.tolist(),finite_difference=fd,
                denoiser_parameters_require_grad=K.requires_grad,detached_loss_has_grad_graph=False)

        def observation():
            z=t(inp['observation_input']).requires_grad_();W=t(inp['W']);D=t(inp['D']);y=t(inp['observation_target'])
            predicted=W@z;observed=D@predicted;loss=((observed-y)**2).sum();g=torch.autograd.grad(loss,z)[0]
            close(predicted,[2,-1,2,0]);close(observed,[.5,1]);close(loss,.25);close(g,inp['observation_gradient'])
            close(-.4*g,[-.2,-.2,-.1,-.1])
            return dict(prediction=predicted.detach().tolist(),observation=observed.detach().tolist(),loss=loss.item(),gradient=g.tolist(),RG_correction=(-.4*g).tolist())

        def markov():
            a_s,s_s,a_t,s_t=Q(4,5),Q(3,5),Q(3,5),Q(4,5);clean=Q(2);z_t=Q(0)
            transition=a_t/a_s;cov=transition*s_s**2
            mean=a_s*clean+cov/s_t**2*(z_t-a_t*clean);var=s_s**2-cov**2/s_t**2
            assert mean==Q(inp['markov_mean']) and var==Q(inp['markov_variance'])
            return dict(transition=str(transition),forward_step_variance=str(s_t**2-transition**2*s_s**2),
                cross_level_covariance=str(cov),conditional_mean=str(mean),conditional_variance=str(var),
                independently_redrawn_marginal_mean=str(a_s*clean),independently_redrawn_marginal_variance=str(s_s**2),independent_noise_cross_covariance='0')

        def overlap():
            chunks=[list(range(i,i+5)) for i in [0,3,6,9]];stitched=chunks[0]+[v for c in chunks[1:] for v in c[2:]]
            assert stitched==list(range(14))
            bad=[3,4,4,4,4];residual=sum((x-y)**2 for x,y in zip(chunks[0][-2:],bad[:2]))
            increments=[bad[i+1]-bad[i] for i in [1,2,3]];assert residual==0 and increments==[0,0,0]
            return dict(chunks=chunks,stitched=stitched,output_length=14,bad_continuation=bad,overlap_squared_error=residual,new_increments=increments,violations=3)

        def rollout():
            rows=[]
            for value,expected in zip(inp['feedback_gains'],inp['feedback_final']):
                gain=Q(value);e=Q(0);values=[]
                for _ in range(10):e=gain*e+Q(1,10);values.append(str(e))
                closed=Q(1,10)*10 if gain==1 else Q(1,10)*(gain**10-1)/(gain-1)
                assert e==closed==Q(expected)
                rows.append(dict(gain=str(gain),errors=values,final=float(e),one_step_teacher_context_error='1/10'))
            return dict(rows=rows,analytic_error_model=True,video_quality_measured=False)

        def scheduler():
            sched=env['FlowMatchScheduler'](shift=5,sigma_min=0.,extra_one_step=True)
            sched.set_timesteps(1000,training=True)
            selected=sched.sigmas[[0,250,500,750]].double();close(selected,[1,.9375,5/6,.625],1e-7)
            clean=t([2]).reshape(1,1,1,1);noise=t([-1]).reshape(1,1,1,1);time=sched.timesteps[750:751]
            xt=sched.add_noise(clean,noise,time);flow=sched.training_target(clean,noise,time)
            recovered=env['_convert_flow_pred_to_x0'](types.SimpleNamespace(scheduler=sched),flow,xt,time)
            close(xt,.125);close(flow,-3);close(recovered,2)
            queried=sched.add_noise(clean,noise,torch.zeros(1));small=sched.sigmas[-1].item()
            assert small>0 and math.isclose(small,5/1004,abs_tol=1e-8) and queried.item()!=2
            return dict(selected_sigmas=selected.tolist(),selected_times=sched.timesteps[[0,250,500,750]].tolist(),
                noisy=xt.item(),flow=flow.item(),recovered=recovered.item(),time0_nearest_sigma=small,
                time0_add_noise_output=queried.item(),time0_is_exact_identity=False)

        def cache():
            cls=env['CausalWanSelfAttention'];module=cls(6,1,local_attn_size=2,qk_norm=False).double();module.max_attention_size=2
            kv=dict(k=torch.zeros(1,2,1,6,dtype=torch.float64),v=torch.zeros(1,2,1,6,dtype=torch.float64),
                global_end_index=torch.tensor([0]),local_end_index=torch.tensor([0]))
            angles=torch.arange(16,dtype=torch.float64)[:,None]*t([.2,.3,.4])[None,:]
            freqs=torch.polar(torch.ones_like(angles),angles);grid=torch.tensor([[1,1,1]]);seq=torch.tensor([1]);trace=[]
            with torch.no_grad():
                for layer in [module.q,module.k,module.v,module.o]:layer.weight.copy_(torch.eye(6,dtype=torch.float64));layer.bias.zero_()
                for frame in range(4):
                    for kind,value in [('noisy',frame+1.5),('clean',frame+1.)]:
                        x=t([value,1,0,0,0,0]).reshape(1,1,6)
                        output=module(x,seq,grid,freqs,None,kv_cache=kv,current_start=frame)
                        count=min(frame+1,2);assert kv['global_end_index'].item()==frame+1 and kv['local_end_index'].item()==count
                        past_frames=list(range(max(0,frame-1),frame+1));vs=[float(f+1) for f in past_frames];vs[-1]=value
                        close(kv['v'][0,:count,0,0],vs)
                        keys=[]
                        for f,v in zip(past_frames,vs):
                            theta=.2*f;keys.append([v*math.cos(theta)-math.sin(theta),v*math.sin(theta)+math.cos(theta),0,0,0,0])
                        close(kv['k'][0,:count,0],keys)
                        q=keys[-1];logits=[sum(a*b for a,b in zip(q,k))/math.sqrt(6) for k in keys]
                        exp=[math.exp(l-max(logits)) for l in logits];weights=[e/sum(exp) for e in exp]
                        expected=[sum(w*v for w,v in zip(weights,vs)),1,0,0,0,0];close(output,expected)
                        trace.append(dict(frame=frame,kind=kind,global_end=kv['global_end_index'].item(),local_end=count,cached_values=vs,output=output.flatten().tolist()))
            close(kv['v'][0,:,0,0],[3,4]);return dict(trace=trace,final_global_end=4,final_local_end=2,
                real_attention_kernel=False,source_cache_and_rope_executed=True,sink_size=0)

        def truncation():
            result=[]
            for detach in [False,True]:
                theta=t(2.).requires_grad_();x=t(1.)
                for _ in range(3):x=theta*(x.detach() if detach else x)
                loss=x*x/2;grad=torch.autograd.grad(loss,theta)[0]
                close(x,8);close(grad,32 if detach else 96)
                result.append(dict(detach_previous_state=detach,output=x.item(),loss=loss.item(),parameter_gradient=grad.item()))
            return dict(rows=result,original_self_forcing_pipeline_run=False,optimizer_updates=0)

        for index,fn in enumerate([gaussian,observation,markov,overlap,rollout,scheduler,cache,truncation],1):
            try:report['checks'].append(dict(id=f'R{index:02d}',passed=True,detail=fn()))
            except Exception:report['checks'].append(dict(id=f'R{index:02d}',passed=False,error=traceback.format_exc()))
        report['passed']=len(report['checks'])==inp['expected_checks'] and all(r['passed'] for r in report['checks'])
    except Exception:report['failure']=traceback.format_exc();report['passed']=False
    finally:
        report['completed_at']=datetime.now(timezone.utc).isoformat()
        (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
    print(json.dumps(dict(output=str(out/'report.json'),passed=report['passed'],checks=[{k:r[k] for k in ['id','passed']} for r in report['checks']],failure=report['failure']),ensure_ascii=False))
    if not report['passed']:raise SystemExit(1)


if __name__=='__main__':main()
