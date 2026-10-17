"""Check frozen author material relationships using only the standard library."""
from pathlib import Path
from fractions import Fraction as F
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/107-video-time-evidence'
OUT=ROOT/'research/video-videomae-material-check-v1.json'


def identity(p):
    b=p.read_bytes()
    return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}


def main():
    if OUT.exists() or not __debug__:raise SystemExit('Preserve receipt; use normal Python.')
    inp=LAB/'videomae-c1-inputs-v1.json';exp=LAB/'videomae-c1-expected-v1.json'
    d=json.loads(inp.read_bytes());e=json.loads(exp.read_bytes());expect=e['expected'];checks=[]
    def check(name,actual,expected):
        checks.append({'id':name,'actual':actual,'expected':expected,'passed':actual==expected})
    check('inputs_unrun',d['actual_results'],None)
    check('expectations_not_measurements',e['actual_results'],None)
    check('positive_case_ids',[x['id'] for x in d['cases']],list(expect))
    check('declared_rejections_only',[x['id'] for x in d['rejections']],e['rejection_ids'])
    values=[d['coordinate_tensor'][b][c][t][h][w] for b in range(2) for c in range(3) for t in range(4) for h in range(2) for w in range(4)]
    check('coordinate_material',[len(values),len(set(values)),all(d['coordinate_tensor'][b][c][t][h][w]==1000*b+100*c+10*t+4*h+w for b in range(2) for c in range(3) for t in range(4) for h in range(2) for w in range(4))],[192,192,True])
    for c in d['cases'][:4]:
        t,h,w=c['grid'];masked=int(F(str(c['ratio']))*h*w)
        q=expect[c['id']]
        check(c['id']+'-counts',[t*h*w,masked,t*masked,t*(h*w-masked)],[q['total'],q['masked_per_time'],q['masked'],q['visible']])
    packed=[]
    for b in range(2):
        clips=[]
        for nt in range(2):
            for nw in range(2):
                clips.append([d['coordinate_tensor'][b][c][nt*2+dt][h][nw*2+dw] for dt in range(2) for h in range(2) for dw in range(2) for c in range(3)])
        packed.append(clips)
    check('coordinate_pack_shape',[len(packed),len(packed[0]),len(packed[0][0])],expect['P01']['shape'])
    check('independent_first_token',packed[0][0],expect['P01']['first_token'])
    check('token_first_scalars',[[q[0] for q in row] for row in packed],expect['P01']['first_scalar_by_token'])
    vis=[[i for i,x in enumerate(row) if not x] for row in d['fixed_masks']]
    mask=[[i for i,x in enumerate(row) if x] for row in d['fixed_masks']]
    check('decoder_and_label_order',[vis,mask,[v+m for v,m in zip(vis,mask)]],[expect['P02']['visible_indices'],expect['P02']['masked_indices'],expect['P02']['decoder_order']])
    samples=[[F(str(v)) for v in row] for row in d['normalization_samples']]
    means=[sum(row[c] for row in samples)/len(samples) for c in range(3)]
    variances=[sum((row[c]-means[c])**2 for row in samples)/(len(samples)-1) for c in range(3)]
    check('channel_means',[str(x) for x in means],expect['P03']['mean'])
    check('unbiased_channel_variance',[str(x) for x in variances],expect['P03']['unbiased_variance'])
    check('constant_green',all(row[1]-means[1]==0 for row in samples),True)
    labels=[[packed[b][i] for i in mask[b]] for b in range(2)]
    count=sum(len(q) for row in labels for q in row)
    check('masked_loss_denominator',[count,4*count,F(4*count,count).numerator],[96,384,4])
    p5=next(c for c in d['cases'] if c['id']=='P05')
    check('constant_display_sources',p5['constant_rgb'],expect['P05']['recovered_first_rgb'])
    error=sum((row[j][k]-row[1-j][k])**2 for row in labels for j in range(2) for k in range(24))
    check('wrong_target_order',str(F(error,count)),str(expect['P06']['wrong_order_mse']))
    check('rounded_ratio',str(F(1408,1568)),'44/49')
    check('encoder_score_entries',[1568**2,160**2],[2458624,25600])
    check('source_learning_rate_examples',[str(F('0.00015')*b/256) for b in [1024,2048]],['3/5000','3/2500'])
    for x in d['sources']:
        a=identity(ROOT/x['path']);assert a['bytes']==x['bytes'] and a['sha256']==x['sha256'],x['path']
    passed=all(x['passed'] for x in checks)
    files=[LAB/n for n in ['C1_VIDEOMAE_SPEC_V1.md','author_videomae_c1_materials_v1.py','videomae-c1-inputs-v1.json','videomae-c1-expected-v1.json']]
    report={'scope':'Author pre-execution material consistency only; no C1 processor or upstream execution',
      'checks':checks,'passed':passed,'count':len(checks),'files':[identity(p) for p in files],
      'script':identity(Path(__file__)),'coordinate_scalar_count':len(values),
      'rejection_cases_executed':False,'torch_or_numpy_imported':False,'actual_results_remain_null':True}
    OUT.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
    print(json.dumps({'passed':passed,'material_relationships':len(checks),'receipt':identity(OUT),'C1_run':False}))
    if not passed:raise SystemExit(1)


if __name__=='__main__':main()
