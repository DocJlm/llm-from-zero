import hashlib
import json
import math
import statistics

def wilson(k,n):
    if type(k) is not int or type(n) is not int or not 0<=k<=n or n<1:raise ValueError('Wilson counts')
    z=1.959963984540054;p=k/n;den=1+z*z/n;centre=(p+z*z/(2*n))/den
    radius=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [max(0,centre-radius),min(1,centre+radius)]

def summarize(expected,records,kind,seed,split,manifest_sha):
    if not expected or len(set(expected))!=len(expected):raise ValueError('Explicit unique denominator required')
    if kind not in ['field','views']:raise ValueError('Kind')
    seen={}
    for row in records:
        key=row['object_id']
        if key not in expected or key in seen:raise ValueError('Unexpected or duplicate object record')
        seen[key]=row
    rows=[];success=0;secondary=[]
    for oid in expected:
        row=seen.get(oid,{'object_id':oid,'status':'missing','joint_success':False,'common_pixel_success':False})
        key='joint_success' if kind=='field' else 'common_pixel_success'
        passed=row.get('status')=='scored' and row.get(key) is True
        success+=int(passed);rows.append({**row,'included_in_denominator':True,'primary_success':passed})
        value=row.get('material_error')
        if value is not None:
            if not math.isfinite(value) or value<0:raise ValueError('Invalid material error')
            secondary.append(value)
    cohort=hashlib.sha256(json.dumps(sorted(expected),separators=(',',':')).encode()).hexdigest()
    return {'kind':kind,'seed':seed,'split':split,'dataset_manifest_sha256':manifest_sha,'cohort_sha256':cohort,
      'primary_metric':'joint_asset_success' if kind=='field' else 'common_pixel_success','successes':success,'total':len(expected),'success_rate':success/len(expected),
      'wilson_95':wilson(success,len(expected)),'interval_scope':'per-seed object proportion; descriptive IID approximation, not pooled seed independence',
      'missing_or_failed':sum(x['status']!='scored' for x in rows),'material_error_observed_mean':statistics.mean(secondary) if secondary else None,
      'material_error_observed_count':len(secondary),'records':rows,'joint_asset_success_rate':success/len(expected) if kind=='field' else None}

def selection_key(summary,step):
    if summary['split']!='val':raise ValueError('Checkpoint selection may only use validation')
    secondary=summary['material_error_observed_mean']
    return (summary['success_rate'],-secondary if secondary is not None else -math.inf,-step)

def aggregate(summaries,expected_seeds=(17,29,43)):
    by_seed={}
    for row in summaries:
        seed=row['seed']
        if seed not in expected_seeds or seed in by_seed:raise ValueError('Unexpected/duplicate seed')
        by_seed[seed]=row
    if not summaries:raise ValueError('Need at least one actual seed report')
    for row in summaries[1:]:
        for key in ['variant','kind','split','primary_metric','dataset_manifest_sha256','cohort_sha256','total']:
            if row[key]!=summaries[0][key]:raise ValueError('Incompatible seed reports: '+key)
    if any(row.get('variant') not in ['shared','no_consistency','single_view','independent_views'] for row in summaries):raise ValueError('Variant required')
    missing=[s for s in expected_seeds if s not in by_seed]
    unfinished=[s for s,row in by_seed.items() if row.get('complete') is not True]
    complete=not missing and not unfinished
    rates=[by_seed[s]['success_rate'] for s in expected_seeds] if complete else []
    return {'complete':complete,'expected_seeds':list(expected_seeds),'missing_seeds':missing,'incomplete_seeds':sorted(unfinished),'seed_reports':summaries,
       'mean_rate':statistics.mean(rates) if complete else None,'sample_std_rate':statistics.stdev(rates) if complete and len(rates)>1 else None,
       'pooled_wilson':None,'reason':'Same objects repeat across seeds; report per-seed intervals and across-seed mean/std, not an independent pooled interval.'}
