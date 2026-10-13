"""Independent Decimal80 scalar reference, never importing a tested processor."""
from copy import deepcopy
from datetime import datetime, timezone
from decimal import Decimal as D, localcontext
import ast
import hashlib
import json
from pathlib import Path
import platform

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/100-visual-language-connectors'


def number(x): return D(str(x))
def vector(x): return [number(v) for v in x]
def matrix(x): return [vector(r) for r in x]
def zero(rows,cols): return [[D(0) for _ in range(cols)] for _ in range(rows)]
def dot(a,b): return sum((x*y for x,y in zip(a,b)),D(0))
def tanh(a):
    e=(2*a).exp()
    return (e-1)/(e+1)


def softmax(scores):
    peak=max(scores); terms=[(x-peak).exp() for x in scores]; total=sum(terms)
    return [v/total for v in terms],peak+total.ln()


def losses(logits,targets):
    """targets contains explicitly (source logit row, target position, class)."""
    grads=zero(len(logits),len(logits[0])); terms=[]; probabilities=[]
    n=len(targets)
    for source,position,tid in targets:
        p,lse=softmax(vector(logits[source])); probabilities.append(p)
        terms.append(lse-number(logits[source][tid]))
        for j,v in enumerate(p):grads[source][j]+=(v-int(j==tid))/n
    return dict(targets=[dict(logit_position=s,target_position=p,target_id=t) for s,p,t in targets],
                per_target_loss=terms,probabilities=probabilities,target_count=n,
                loss=sum(terms)/n,grad_logits=grads)


def calculate(document):
    d=document['data'];route=document['route']
    if route=='projection':
        h,w,b=matrix(d['features']),matrix(d['weight']),vector(d['bias'])
        output=[[sum((row[k]*w[k][j] for k in range(len(w))),D(0))+b[j] for j in range(len(b))] for row in h]
        return dict(output=output,input_shape=[len(h),len(h[0])],output_shape=[len(h),len(b)],parameter_count=len(w)*len(b)+len(b))
    if route=='chain':
        x,w,a,t=map(number,[d['x'],d['w'],d['a'],d['target']]);z=w*x;y=a*z;e=y-t
        return dict(z=z,y=y,loss=e*e/2,mathematical_derivatives=dict(x=e*a*w,w=e*a*x,a=e*z))
    if route=='qformer_mask':
        values=matrix(d['values']);q=d['query_count'];n=len(values);mode=d['mode']
        mask=[]
        for i in range(n):
            row=[]
            for j in range(n):
                allowed=True if mode=='itm' else ((i<q)==(j<q) if mode=='itc' else (j<q if i<q else j<q or j<=i))
                row.append(allowed)
            mask.append(row)
        weights=[[D(int(v))/sum(row) for v in row] for row in mask]
        output=[[sum((weights[i][j]*values[j][k] for j in range(n)),D(0)) for k in range(len(values[0]))] for i in range(n)]
        return dict(mask=mask,weights=weights,output=output,visual_reader=[i<q for i in range(n)])
    if route=='resampler':
        f,q=matrix(d['features']),matrix(d['queries']);kv=f+q if d['include_latents'] else f
        scale=D(len(q[0])).sqrt();scores=[[dot(a,b)/scale for b in kv] for a in q]
        probabilities=[softmax(row)[0] for row in scores]
        attention=[[sum((p[j]*kv[j][k] for j in range(len(kv))),D(0)) for k in range(len(q[0]))] for p in probabilities]
        return dict(kv=kv,scores=scores,probabilities=probabilities,attention=attention,
                    output=[[a+b for a,b in zip(qq,aa)] for qq,aa in zip(q,attention)],score_shape=[len(q),len(kv)])
    if route=='gates':
        x,v,tc,tf,ac,af,a,t,lr=[number(d[k]) for k in ['x','v','theta_cross','theta_ffw','alpha_cross','alpha_ffw','a','target','learning_rate']]
        gc,gf=tanh(ac),tanh(af);u=x+gc*tc*v;k=1+gf*tf;h=u*k;y=a*h;e=y-t;g=e*a
        grads=dict(theta_cross=g*k*gc*v,theta_ffw=g*u*gf,alpha_cross=g*k*tc*v*(1-gc*gc),alpha_ffw=g*u*tf*(1-gf*gf))
        before={key:number(d[key]) for key in grads}
        return dict(gates=dict(cross=gc,ffw=gf),u=u,h=h,y=y,loss=e*e/2,gradients=grads,
                    before=before,after={key:value-lr*grads[key] for key,value in before.items()},
                    unchanged={key:number(d[key]) for key in ['x','v','a','target']})
    if route=='media_memory':
        n=d['length'];images=d['images'];phi=[]
        for position in range(n):
            candidates=[k+1 for k,item in enumerate(images) if (item['before']<=position if d['policy']=='previous' else item['before']>position)]
            phi.append((candidates[-1] if d['policy']=='previous' else candidates[0]) if candidates else 0)
        direct=[number(images[i-1]['value']) if i else D(0) for i in phi]
        return dict(image_ids=[x['id'] for x in images],phi=phi,
                    self_mask=[[j<=i for j in range(n)] for i in range(n)],
                    cross_mask=[[p==j+1 for j in range(len(images))] for p in phi],
                    direct_values=direct,history_values=[sum(direct[:i+1])/D(i+1) for i in range(n)])
    if route=='decoder_labels':
        tokens=d['tokens'];valid=[t['role']!='padding' for t in tokens];n=len(tokens)
        labels=[t['token_id'] if t['role']=='target' else -100 for t in tokens]
        targets=[(i-1,i,label) for i,label in enumerate(labels) if label!=-100]
        result=dict(labels=labels,valid=valid,position_ids=[i if v else None for i,v in enumerate(valid)],
                    self_mask=[[valid[i] and valid[j] and j<=i for j in range(n)] for i in range(n)])
        result.update(losses(d['logits'],targets));return result
    if route=='seq2seq_labels':
        valid=[t['role']!='padding' for t in d['encoder_tokens']];n=len(valid)
        labels=d['labels'];decvalid=[l is not None for l in labels]
        inputs=[d['decoder_start_id']]+[l if l is not None else d['pad_id'] for l in labels[:-1]]
        result=dict(encoder_valid=valid,encoder_mask=[[valid[i] and valid[j] for j in range(n)] for i in range(n)],
                    labels=[l if l is not None else -100 for l in labels],decoder_input_ids=inputs,
                    decoder_mask=[[decvalid[i] and decvalid[j] and j<=i for j in range(len(labels))] for i in range(len(labels))])
        result.update(losses(d['logits'],[(i,i,l) for i,l in enumerate(labels) if l is not None]));return result
    if route=='weighted_loss':
        sums=vector(d['loss_sums']);counts=d['target_counts'];total=sum(counts);world=len(counts)
        means=[s/c if c else None for s,c in zip(sums,counts)];nonempty=[m for m in means if m is not None]
        scaled=[world*s/total for s in sums]
        return dict(global_sum=sum(sums),global_count=total,global_mean=sum(sums)/total,local_means=means,
                    naive_nonempty_rank_mean=sum(nonempty)/len(nonempty),per_rank_scaled_loss=scaled,ddp_mean_scaled=sum(scaled)/world)
    raise ValueError(route)


def serial(value):
    if isinstance(value,D):return float(value)
    if isinstance(value,list):return [serial(v) for v in value]
    if isinstance(value,dict):return {k:serial(v) for k,v in value.items()}
    return value


def save(path,value):
    with path.open('x',encoding='utf-8',newline='\n') as f:
        f.write(json.dumps(serial(value),ensure_ascii=False,allow_nan=False,indent=2)+'\n')


def identity(path):
    b=path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def main():
    outputs=[LAB/'expectations.json',ROOT/'research/connector-reference-checks-v1.json']
    assert not any(p.exists() for p in outputs) and not (LAB/'pipeline.py').exists()
    cases=json.loads((LAB/'cases.json').read_text(encoding='utf-8'))['cases']
    docs={c['case_id']:json.loads((LAB/c['input']).read_text(encoding='utf-8')) for c in cases if c['expected_status']=='complete'}
    with localcontext() as ctx:
        ctx.prec=80
        expected={cid:calculate(doc) for cid,doc in docs.items()}
        checks=[]
        def close(name,actual,wanted,tol=D('1e-60')):
            error=abs(actual-wanted);passed=error<=tol*(1+abs(wanted))
            checks.append(dict(name=name,passed=passed,absolute_error=error,tolerance=tol))
            assert passed,(name,actual,wanted)
        def exact(name,actual,wanted):
            passed=actual==wanted;checks.append(dict(name=name,passed=passed));assert passed,name
        exact('projection square',expected['P01']['output'],matrix([[2.5,-1.5],[1.5,2.5]]))
        exact('projection rectangular',expected['P02']['output'],matrix([[1,-1.5,3.5],[-1,-2.5,.5]]))
        close('chain loss',expected['C01']['loss'],D('264.5'))
        close('chain dw',expected['C01']['mathematical_derivatives']['w'],D(345))
        close('zero input dw',expected['C02']['mathematical_derivatives']['w'],D(0))
        close('latent-inclusive uniform',expected['R01']['output'][0][0],D(1)/3)
        close('latent-exclusive uniform',expected['R02']['output'][0][0],D(1)/2)
        close('two latent uniform',expected['R03']['output'][0][0],D(1)/4)
        close('zero gate loss',expected['G01']['loss'],D('4.5'))
        close('zero branch gradient',expected['G01']['gradients']['theta_cross'],D(0))
        close('zero gate gradient',expected['G01']['gradients']['alpha_cross'],D(-36))
        close('second gate gradient',expected['G03']['gradients']['alpha_ffw'],D(-12))
        # Saved atanh decimal digits only approximate the exact analytic gate values.
        for key,wanted in [('theta_cross',6),('alpha_cross',27)]:
            close('half gate '+key,expected['G02']['gradients'][key],D(wanted),D('1e-14'))
        for key,wanted in [('theta_cross',-1),('theta_ffw',2),('alpha_cross',-4.5),('alpha_ffw',-15)]:
            close('two gate '+key,expected['G04']['gradients'][key],D(str(wanted)),D('1e-14'))
        exact('previous phi',expected['M01']['phi'],[0,0,1,1,2,2])
        exact('next phi',expected['M03']['phi'],[1,1,2,2,0,0])
        close('old history original',expected['M01']['history_values'][4],D(11)/5)
        close('old history changed',expected['M02']['history_values'][4],D(3))
        exact('direct new image unchanged',expected['M01']['direct_values'][4:],expected['M02']['direct_values'][4:])
        exact('no images zero',expected['M04']['direct_values'],[D(0)]*4)
        exact('causal query unaffected',expected['Q03']['output'][:3],expected['Q04']['output'][:3])
        exact('matching query affected',expected['Q05']['output'][0]!=expected['Q06']['output'][0],True)
        exact('contrastive query unaffected',expected['Q01']['output'][:2],expected['Q02']['output'][:2])
        close('prefix loss unchanged',expected['D01']['loss'],expected['D02']['loss'])
        exact('prefix shifts source positions',[t['logit_position'] for t in expected['D02']['targets']],[3,4])
        exact('encoder decoder targets unshifted',[t['logit_position'] for t in expected['S01']['targets']],[0,1])
        exact('encoder decoder input shifted once',expected['S01']['decoder_input_ids'],[0,2,3])
        close('global weighted loss',expected['W01']['global_mean'],D('3.5'))
        close('wrong local mean',expected['W01']['naive_nonempty_rank_mean'],D(3))
        for cid in ['W01','W02','W03']:close(cid+' DDP algebra',expected[cid]['ddp_mean_scaled'],expected[cid]['global_mean'])
        for a,b in zip(expected['R05']['output'][0],expected['R06']['output'][0]):close('resampler permutation',a,b)
        # Finite differences do not reuse the analytic derivative expression.
        for cid in ['C01','C02']+[f'G{i:02d}' for i in range(1,7)]:
            doc=docs[cid];key='mathematical_derivatives' if cid.startswith('C') else 'gradients'
            for param,analytic in expected[cid][key].items():
                left,right=deepcopy(doc),deepcopy(doc);h=D('1e-20');value=number(doc['data'][param])
                left['data'][param]=value-h;right['data'][param]=value+h
                numeric=(calculate(right)['loss']-calculate(left)['loss'])/(2*h)
                close(f'{cid} finite difference {param}',numeric,analytic,D('1e-14'))
        # Stable cross entropy and probabilities checked independently of any processor.
        for cid in ['D01','D02','D03','S01','S02']:
            for row in expected[cid]['probabilities']:close(cid+' probability sum',sum(row),D(1))
            for row in expected[cid]['grad_logits']:close(cid+' logit gradient sum',sum(row),D(0))
        for cid in ['R01','R02','R03','R04','R05','R06','R07']:
            for row in expected[cid]['probabilities']:close(cid+' probability sum',sum(row),D(1))
        rejected={c['case_id']:dict(status='rejected',stage=c['expected_stage'],error=c['expected_error']) for c in cases if c['expected_status']=='rejected'}
        save(outputs[0],dict(schema_version=1,reference='independent Decimal80 scalar computation; not implementation output',
                            success=expected,rejections=rejected,atol=1e-10,rtol=1e-9))
        save(outputs[1],dict(created_utc=datetime.now(timezone.utc).isoformat(),status='passed_independent_reference_checks_not_processor_acceptance',
                            python=platform.python_version(),decimal_precision=80,success_cases=len(expected),
                            authored_rejections=len(rejected),rejections_runtime_verified=False,checks=checks,
                            check_count=len(checks),processor_exists=False,models_executed=0,
                            source=identity(Path(__file__)),input_generator=identity(ROOT/'research/build-connector-inputs-v1.py'),
                            cases=identity(LAB/'cases.json'),expectations=identity(outputs[0])))
    print(json.dumps(dict(success_cases=len(expected),rejection_cases=len(rejected),reference_checks=len(checks),
                         all_reference_checks_passed=True,expectations=identity(outputs[0]),record=identity(outputs[1])),ensure_ascii=False))


if __name__=='__main__':main()
