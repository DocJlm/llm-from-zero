import math
import statistics
import numpy as np
from .common import key

def wilson(k,n):
    if type(k) is not int or type(n) is not int or not 0<=k<=n or n<1:raise ValueError('Wilson counts')
    z=1.959963984540054;p=k/n;d=1+z*z/n;c=(p+z*z/(2*n))/d;r=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [max(0,c-r),min(1,c+r)]

def interval(values):
    a=np.asarray(values,float)
    if a.ndim!=1 or not len(a) or not np.isfinite(a).all():raise ValueError('Finite paired values required')
    rng=np.random.Generator(np.random.PCG64(20261028))
    means=np.array([a[rng.integers(0,len(a),len(a))].mean() for _ in range(2000)])
    return np.quantile(means,[.025,.975],method='linear').tolist()

def calibration(records,total):
    values=[r['branch'] for r in records if r.get('branch') is not None]
    bins=[]
    for i in range(10):
        part=[r for r in values if min(9,int(r['probability']*10))==i]
        bins.append({'lo':i/10,'hi':(i+1)/10,'count':len(part),
                     'mean_probability':statistics.mean(r['probability'] for r in part) if part else None,
                     'frequency_present':statistics.mean(r['truth'] for r in part) if part else None})
    n=len(values);ece=sum(b['count']*abs(b['mean_probability']-b['frequency_present']) for b in bins if b['count'])/n if n else None
    result={'available_worlds':n,'expected_worlds':total,'bins':bins,'ECE_available_only':ece,
            'ECE_full_cohort':ece if n==total else None,'BCE_clip_epsilon':1e-12}
    for name,field in [('Brier','Brier'),('BCE','BCE'),('argmax_accuracy','argmax_correct')]:
        avg=statistics.mean(r[field] for r in values) if values else None
        result[name+'_available_only']=avg;result[name+'_full_cohort']=avg if n==total else None
    return result

def reduced(score,expected,model,mode):
    for k in ['world','group']:
        if score[k]!=expected[k]:raise ValueError('Score world/group differs from planned denominator')
    if score['observation_mode']!=mode:raise ValueError('Score observation mode differs')
    ok=score['status'] in ['scored','scored_pixels_only'];images=score.get('images',{}).get('summary',{})
    common=False;observed=False
    if ok:
        seen=images['seen'];novel=images['novel']
        observed=seen['rgb_MAE']<=.05 and seen['valid_coverage']>=.99
        common=observed and novel['rgb_MAE']<=.08 and novel['Z_MAE_m']<=.10 and novel['valid_coverage']>=.99
    branch=score.get('branch')
    if branch is not None:
        p=branch['probability'];y=expected['branch']
        if not math.isfinite(p) or not 0<=p<=1 or y not in [0,1]:raise ValueError('Bad branch probability')
        branch={**branch,'argmax_correct':int(p>.5)==y,
                'public_draws':[(i+.5)/16 for i in range(16)],'sampled_branches':[int((i+.5)/16<p) for i in range(16)]}
    return {**expected,'truth_branch':expected['branch'],'status':score['status'],'included_in_denominator':True,'common_image_success':bool(common),
            'observed_constraint_success':bool(observed),'joint_success':bool(score.get('joint_success')) if model!='V' and mode=='dual' else None,
            'images':images,'geometry_targets':score.get('geometry_targets'),'geometry_walls_separate':score.get('geometry_walls_separate'),
            'panel_parameter_abs_error_m':score.get('panel_parameter_abs_error_m'),'branch':branch,'collision':score.get('collision'),
            'consistency':score.get('consistency'),'revisit_max_difference':score.get('revisit_max_difference'),
            'missing_outputs':['persistent mesh','collision geometry'] if model=='V' else [],'reason':score.get('reason')}

def summarize(identity,records):
    expected=identity['expected'];model=identity['selected']['model'];mode=identity['mode']
    ids={r['world'] for r in expected};by={};groups={}
    if len(ids)!=len(expected) or not ids:raise ValueError('Explicit unique denominator required')
    for row in expected:groups.setdefault(row['group'],[]).append(row)
    if any(len(v)!=2 or sorted(r['branch'] for r in v)!=[0,1] for v in groups.values()):raise ValueError('Need whole paired layouts')
    for r in records:
        if r['world'] not in ids or r['world'] in by:raise ValueError('Duplicate/unexpected result')
        by[r['world']]=r
    rows=[]
    for e in expected:
        r=by.get(e['world'],{**e,'truth_branch':e['branch'],'status':'pending','common_image_success':False,'observed_constraint_success':False,
                           'joint_success':False if model!='V' and mode=='dual' else None,'branch':None,'images':{}})
        if r['world']!=e['world'] or r['group']!=e['group'] or r['truth_branch']!=e['branch']:raise ValueError('Record identity mismatch')
        rows.append({**r,'truth_branch':e['branch'],'included_in_denominator':True})
    complete=len(by)==len(expected);rates={}
    for metric in ['common_image_success','observed_constraint_success','joint_success']:
        applicable=metric!='joint_success' or (model!='V' and mode=='dual')
        k=sum(r.get(metric) is True for r in rows)
        pair_values=[sum(r.get(metric) is True for r in rows if r['group']==g)/2 for g in groups]
        rates[metric]={'applicable':applicable,'successes':k if applicable else None,'worlds':len(rows),
                       'rate':k/len(rows) if applicable else None,
                       'paired_layout_bootstrap_95':interval(pair_values) if complete and applicable else None,
                       'Wilson_95_IID_reference':wilson(k,len(rows)) if complete and applicable else None}
    means={}
    for view in ['seen','novel','additional_unseen']:
        means[view]={}
        for metric in ['rgb_MAE','Z_MAE_m','valid_coverage','ROI_rgb_MAE','ROI_Z_MAE_m']:
            values=[r.get('images',{}).get(view,{}).get(metric) for r in rows]
            actual=[v for v in values if v is not None]
            if any(not math.isfinite(v) or v<0 for v in actual):raise ValueError('Bad numeric metric')
            means[view][metric]={'available_worlds':len(actual),'expected_worlds':len(rows),
                'available_only_mean':statistics.mean(actual) if actual else None,
                'full_cohort_mean':statistics.mean(actual) if len(actual)==len(rows) else None}
    geometry={}
    for category in ['geometry_targets','geometry_walls_separate']:
        values=[(r.get(category) or {}).get('F1') for r in rows];available=[v for v in values if v is not None]
        full=len(available)==len(rows)
        pair_values=[statistics.mean(values[i] for i,r in enumerate(rows) if r['group']==g) for g in groups] if full else []
        geometry[category]={'available_worlds':len(available),'expected_worlds':len(rows),
            'F1_available_only_mean':statistics.mean(available) if available else None,
            'F1_full_cohort_mean':statistics.mean(available) if full else None,
            'paired_layout_bootstrap_95':interval(pair_values) if complete and full else None}
    slices={}
    for factor in sorted({r.get('ood_factor') or 'ID' for r in rows}):
        chosen=[r for r in rows if (r.get('ood_factor') or 'ID')==factor]
        slices[factor]={'worlds':len(chosen),'layout_pairs':len({r['group'] for r in chosen}),
                        'common_image_success_rate':sum(r['common_image_success'] is True for r in chosen)/len(chosen),
                        'joint_success_rate':sum(r['joint_success'] is True for r in chosen)/len(chosen) if model!='V' and mode=='dual' else None}
    return {'format':'doorway-queue-summary-v1','identity':identity,'complete':complete,'completed_worlds':len(by),
            'expected_worlds':len(rows),'layout_pairs':len(groups),'cohort_sha256':key(expected),
            'failed_worlds':sum(r['status'] not in ['scored','scored_pixels_only','pending'] for r in rows),
            'pending_worlds':sum(r['status']=='pending' for r in rows),'rates':rates,'image_means':means,'geometry_F1':geometry,'factor_slices':slices,
            'calibration':calibration(rows,len(rows)) if model!='V' else None,'records':rows,
            'interval_scope':'2000 whole-layout paired resamples, PCG64 seed20261028; Wilson is only an IID world-count reference because two branches are correlated. Incomplete queue rates are lower bounds, intervals withheld.',
            'quality_scope':'diagnostic only' if identity['selected']['profile']=='diagnostic' else 'selected completed training budget',
            'full_training_run':identity['selected']['full_learning_budget_completed']}

def aggregate(summaries):
    if not summaries:raise ValueError('At least one real report required')
    seeds=(17,29,43);by={};first=summaries[0]
    for s in summaries:
        i=s['identity'];seed=i['selected']['seed']
        if seed not in seeds or seed in by:raise ValueError('Unexpected or duplicate seed')
        for field in ['data_manifest_sha256','source','split','mode','branch_mode','draw_index','expected']:
            if i[field]!=first['identity'][field]:raise ValueError('Incompatible seed cohort/protocol')
        for field in ['model','profile','full_learning_budget_completed']:
            if i['selected'][field]!=first['identity']['selected'][field]:raise ValueError('Incompatible model/training scope')
        by[seed]=s
    missing=[seed for seed in seeds if seed not in by];unfinished=[seed for seed,s in by.items() if not s['complete']]
    complete=not missing and not unfinished;metrics={}
    for metric in first['rates']:
        values=[by[seed]['rates'][metric]['rate'] for seed in seeds] if complete else []
        usable=complete and all(v is not None for v in values)
        metrics[metric]={'mean':statistics.mean(values) if usable else None,'sample_std':statistics.stdev(values) if usable else None}
    return {'complete':complete,'expected_seeds':list(seeds),'missing_seeds':missing,'unfinished_seeds':unfinished,
            'across_seed_rates':metrics,'pooled_Wilson':None,'seed_reports':summaries,
            'reason':'Same layouts repeat across seeds. No pooled independence assumption; no mean/std until all three complete reports exist.'}
