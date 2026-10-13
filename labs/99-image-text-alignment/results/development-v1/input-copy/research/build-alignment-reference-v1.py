"""80-digit scalar author reference, independent of the future NumPy processor."""
from copy import deepcopy
from decimal import Decimal, localcontext
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT/'labs/99-image-text-alignment'
D = Decimal
ZERO, ONE, TWO = D(0), D(1), D(2)


def dec(x):
    return x if isinstance(x,D) else D(str(x))


def dot(a,b):
    return sum((x*y for x,y in zip(a,b)),ZERO)


def matrix(m,n,value=ZERO):
    return [[value for _ in range(n)] for _ in range(m)]


def lse(values):
    if not values:
        return None
    peak=max(values)
    return peak+sum(((x-peak).exp() for x in values),ZERO).ln()


def sigmoid(x):
    e=(-abs(x)).exp()
    return ONE/(ONE+e) if x>=0 else e/(ONE+e)


def softplus(x):
    return max(x,ZERO)+(ONE+(-abs(x)).exp()).ln()


def normalize(items):
    vectors=[[dec(x) for x in item['vector']] for item in items]
    norms=[]
    for v in vectors:
        scale=max(map(abs,v))
        norms.append(scale*sum(((x/scale)**2 for x in v),ZERO).sqrt())
    return norms,[[x/n for x in v] for v,n in zip(vectors,norms)]


def reference(case,source,blocks=True):
    """Trusted declared-success inputs only; this is not the input validator."""
    images,texts=source['images'],source['texts']
    m,n=len(images),len(texts)
    ni,u=normalize(images);nt,v=normalize(texts)
    positive_ids={tuple(p) for p in source['positives']}
    ignored_ids={tuple(p) for p in source['ignored_pairs']}
    positive=[[ (a['id'],b['id']) in positive_ids for b in texts] for a in images]
    ignored=[[ (a['id'],b['id']) in ignored_ids for b in texts] for a in images]
    valid=[[not x for x in row] for row in ignored]
    alpha,beta=dec(case['scale']),dec(case['bias'])
    cosine=[[dot(a,b) for b in v] for a in u]
    scores=[[alpha*x+beta for x in row] for row in cosine]
    row_lse=[lse([scores[i][j] for j in range(n) if valid[i][j]]) for i in range(m)]
    col_lse=[lse([scores[i][j] for i in range(m) if valid[i][j]]) for j in range(n)]
    pr=[[ (scores[i][j]-row_lse[i]).exp() if valid[i][j] else ZERO for j in range(n)] for i in range(m)]
    pc=[[ (scores[i][j]-col_lse[j]).exp() if valid[i][j] else ZERO for j in range(n)] for i in range(m)]
    ps=[[sigmoid(x) for x in row] for row in scores]
    result=dict(image_ids=[x['id'] for x in images],text_ids=[x['id'] for x in texts],
                shape=[m,n],image_norms=ni,text_norms=nt,image_unit=u,text_unit=v,
                positive=positive,ignored=ignored,valid=valid,cosine=cosine,logits=scores,
                row_lse=row_lse,column_lse=col_lse,row_probability=pr,column_probability=pc,
                sigmoid_probability=ps,loss=None,gradient=None,objective_detail=None)
    kind=case['objective']
    g=matrix(m,n);pair_loss=matrix(m,n)
    if kind.startswith('clip_'):
        qr,qc=matrix(m,n),matrix(m,n)
        row_losses=[];col_losses=[]
        for i in range(m):
            js=[j for j in range(n) if positive[i][j]]
            pos_lse=lse([scores[i][j] for j in js])
            mass=kind=='clip_mass'
            loss=row_lse[i]-(pos_lse if mass else sum((scores[i][j] for j in js),ZERO)/len(js))
            row_losses.append(loss)
            for j in js:
                qr[i][j]=(scores[i][j]-pos_lse).exp() if mass else ONE/len(js)
                # A decomposition for bookkeeping, not a new block objective.
                pair_loss[i][j]+=(qr[i][j]*loss if mass else (row_lse[i]-scores[i][j])/len(js))/(TWO*m)
        for j in range(n):
            ids=[i for i in range(m) if positive[i][j]]
            pos_lse=lse([scores[i][j] for i in ids])
            mass=kind=='clip_mass'
            loss=col_lse[j]-(pos_lse if mass else sum((scores[i][j] for i in ids),ZERO)/len(ids))
            col_losses.append(loss)
            for i in ids:
                qc[i][j]=(scores[i][j]-pos_lse).exp() if mass else ONE/len(ids)
                pair_loss[i][j]+=(qc[i][j]*loss if mass else (col_lse[j]-scores[i][j])/len(ids))/(TWO*n)
        result['loss']=(sum(row_losses,ZERO)/m+sum(col_losses,ZERO)/n)/TWO
        g=[[(pr[i][j]-qr[i][j])/(TWO*m)+(pc[i][j]-qc[i][j])/(TWO*n) for j in range(n)] for i in range(m)]
        result['objective_detail']=dict(row_losses=row_losses,column_losses=col_losses,row_target=qr,column_target=qc,pair_loss_contribution=pair_loss)
    elif kind=='sigmoid':
        raw_loss=matrix(m,n)
        for i in range(m):
            for j in range(n):
                if valid[i][j]:
                    label=ONE if positive[i][j] else -ONE
                    raw_loss[i][j]=softplus(-label*scores[i][j])
                    pair_loss[i][j]=raw_loss[i][j]/m
                    g[i][j]=(ps[i][j]-(ONE if positive[i][j] else ZERO))/m
        result['loss']=sum((sum(row,ZERO) for row in pair_loss),ZERO)
        result['objective_detail']=dict(pair_losses=raw_loss,pair_loss_contribution=pair_loss,denominator=m)
    elif kind!='retrieval':
        raise ValueError(kind)
    if kind!='retrieval':
        gu=[[alpha*sum((g[i][j]*v[j][k] for j in range(n)),ZERO) for k in range(len(u[0]))] for i in range(m)]
        gv=[[alpha*sum((g[i][j]*u[i][k] for i in range(m)),ZERO) for k in range(len(v[0]))] for j in range(n)]
        gi=[[(a-b*dot(unit,grad))/norm for a,b in zip(grad,unit)] for grad,unit,norm in zip(gu,u,ni)]
        gt=[[(a-b*dot(unit,grad))/norm for a,b in zip(grad,unit)] for grad,unit,norm in zip(gv,v,nt)]
        da=sum((dot(ga,ca) for ga,ca in zip(g,cosine)),ZERO)
        result['gradient']=dict(logits=g,scale=da,log_scale=alpha*da,bias=sum((sum(row,ZERO) for row in g),ZERO),image_raw=gi,text_raw=gt,image_unit=gu,text_unit=gv)
    if blocks:
        block_rows,block_cols=case['block_shape']
        coverage=matrix(m,n,0);records=[]
        for start_i in range(0,m,block_rows):
            end_i=min(m,start_i+block_rows)
            for start_j in range(0,n,block_cols):
                end_j=min(n,start_j+block_cols)
                pairs=[(i,j) for i in range(start_i,end_i) for j in range(start_j,end_j)]
                for i,j in pairs:coverage[i][j]+=1
                records.append(dict(row_range=[start_i,end_i],column_range=[start_j,end_j],
                    image_ids=result['image_ids'][start_i:end_i],text_ids=result['text_ids'][start_j:end_j],
                    pairs=len(pairs),positives=sum(positive[i][j] for i,j in pairs),ignored=sum(ignored[i][j] for i,j in pairs),
                    valid=sum(valid[i][j] for i,j in pairs),
                    row_local_lse=[lse([scores[i][j] for j in range(start_j,end_j) if valid[i][j]]) for i in range(start_i,end_i)],
                    column_local_lse=[lse([scores[i][j] for i in range(start_i,end_i) if valid[i][j]]) for j in range(start_j,end_j)],
                    loss_contribution=sum((pair_loss[i][j] for i,j in pairs),ZERO) if kind!='retrieval' else None,
                    logit_gradient=[row[start_j:end_j] for row in g[start_i:end_i]] if kind!='retrieval' else None))
        result['blocks']=records;result['coverage']=coverage
    return result


def convert(value):
    if isinstance(value,D):return float(value)
    if isinstance(value,dict):return {k:convert(v) for k,v in value.items()}
    if isinstance(value,list):return [convert(v) for v in value]
    return value


def flat(value):
    if isinstance(value,list):
        for x in value:yield from flat(x)
    else:yield value


def witnesses(cases,sources,results):
    checks=[]
    def near(name,actual,expected,tolerance=D('1e-14')):
        error=abs(actual-expected)
        if error>tolerance:raise AssertionError((name,str(actual),str(expected),str(error)))
        checks.append(dict(name=name,absolute_error=float(error),tolerance=float(tolerance)))
    ln43=(D(4)/3).ln()
    near('C01 closed loss',results['C01']['loss'],ln43)
    near('C01 diagonal row probability',results['C01']['row_probability'][0][0],D(3)/4)
    near('S01 closed loss',results['S01']['loss'],2*ln43)
    for key in ['M08','M09']:near(key+' singlepositive equality',results[key]['loss'],results['C01']['loss'])
    for key in ['C03','C04','C05']:near(key+' invariance loss',results[key]['loss'],results['C02']['loss'])
    near('C08 singleton CLIP',results['C08']['loss'],ZERO)
    near('M03 allpositive mass',results['M03']['loss'],ZERO)
    assert results['M04']['loss']>0 and results['M02']['loss']>results['M01']['loss']
    near('R01 candidate probability',results['R01']['row_probability'][0][0],D(3)/4)
    near('R02 duplicate candidate probability',results['R02']['row_probability'][0][0],D(3)/7)
    near('R02 combined probability',results['R02']['row_probability'][0][0]+results['R02']['row_probability'][0][2],D(6)/7)
    near('candidate-independent sigmoid',results['R01']['sigmoid_probability'][0][0],results['R02']['sigmoid_probability'][0][0])
    near('S06 zero cosine loss',results['S06']['loss'],3*D(2).ln())
    near('S06 zero cosine bias gradient',results['S06']['gradient']['bias'],ONE/TWO)
    near('S07 prior optimum bias gradient',results['S07']['gradient']['bias'],ZERO)
    near('S09 stable large loss',results['S09']['loss'],D(2).ln())
    for cid,result in results.items():
        m,n=result['shape']
        for i in range(m):near(cid+f' row probability {i}',sum(result['row_probability'][i],ZERO),ONE)
        for j in range(n):near(cid+f' column probability {j}',sum((row[j] for row in result['column_probability']),ZERO),ONE)
        assert all(x==1 for x in flat(result['coverage']))
        assert sum(b['pairs'] for b in result['blocks'])==m*n
        if result['loss'] is not None:
            near(cid+' additive block loss',sum((b['loss_contribution'] for b in result['blocks']),ZERO),result['loss'])
    fd_checks=[]
    h=D('1e-8')
    for cid in ['C02','M01','M02','M05','S02','S05']:
        c=next(c for c in cases if c['case_id']==cid);source=sources[cid];g=results[cid]['gradient']
        for tower,key in [('images','image_raw'),('texts','text_raw')]:
            for i,item in enumerate(source[tower]):
                for k,x in enumerate(item['vector']):
                    plus,minus=deepcopy(source),deepcopy(source)
                    plus[tower][i]['vector'][k]=dec(x)+h;minus[tower][i]['vector'][k]=dec(x)-h
                    numerical=(reference(c,plus,False)['loss']-reference(c,minus,False)['loss'])/(2*h)
                    error=abs(numerical-g[key][i][k])
                    if error>D('1e-7'):raise AssertionError((cid,key,i,k,str(error)))
                    fd_checks.append(dict(case=cid,target=f'{key}/{i}/{k}',absolute_error=float(error)))
        for parameter in ['scale','bias','log_scale']:
            cp,cm=deepcopy(c),deepcopy(c)
            if parameter=='log_scale':
                cp['scale']=dec(c['scale'])*h.exp();cm['scale']=dec(c['scale'])*(-h).exp()
            else:
                cp[parameter]=dec(c[parameter])+h;cm[parameter]=dec(c[parameter])-h
            numerical=(reference(cp,source,False)['loss']-reference(cm,source,False)['loss'])/(2*h)
            error=abs(numerical-g[parameter])
            if error>D('1e-7'):raise AssertionError((cid,parameter,str(error)))
            fd_checks.append(dict(case=cid,target=parameter,absolute_error=float(error)))
    return dict(status='author_reference_checks_passed_not_independent_review',checks=checks,
                relation_assertions=['allpositive mean>mass','multi mean>mass','all block coverage exactly one','all block pair totals M*N'],
                finite_difference_checks=fd_checks,finite_difference_step=str(h),finite_difference_tolerance='1e-7',
                max_finite_difference_error=max(c['absolute_error'] for c in fd_checks))


def main():
    target=LAB/'expectations.json';proof=ROOT/'research/alignment-reference-checks-v1.json'
    if target.exists() or proof.exists():raise RuntimeError('preserve existing evidence')
    cases=json.loads((LAB/'cases.json').read_text(encoding='utf-8'))['cases']
    results,sources={},{}
    with localcontext() as ctx:
        ctx.prec=80
        for c in cases:
            if c['expected_status']=='complete':
                source=json.loads((LAB/c['input']).read_text(encoding='utf-8'),parse_float=D,parse_int=D)
                sources[c['case_id']]=source;results[c['case_id']]=reference(c,source)
        checks=witnesses(cases,sources,results)
    declared_errors={c['case_id']:dict(status='rejected',error=c['expected_error'],stage=c['expected_stage']) for c in cases if c['expected_status']=='rejected'}
    data=dict(status='author_decimal_reference_not_processor_execution',precision=80,
              generator='research/build-alignment-reference-v1.py',
              generator_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              successful_cases=convert(results),declared_rejections=declared_errors,
              rejection_status='declared; input validator not implemented or executed')
    for path,value in [(target,data),(proof,checks)]:
        with path.open('x',encoding='utf-8',newline='\n') as f:json.dump(value,f,ensure_ascii=False,allow_nan=False,indent=2);f.write('\n')
    raw=target.read_bytes()
    print(json.dumps(dict(expected_bytes=len(raw),expected_sha256=hashlib.sha256(raw).hexdigest(),complete=len(results),declared_rejections=len(declared_errors),closed_and_relation_checks=len(checks['checks']),finite_difference_checks=len(checks['finite_difference_checks']),max_finite_difference_error=checks['max_finite_difference_error']),ensure_ascii=False))


if __name__=='__main__':
    main()
