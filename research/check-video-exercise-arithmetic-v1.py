"""Verify authored exercise arithmetic; never re-run earlier Lab107 programs."""
from pathlib import Path
from fractions import Fraction as Q
from datetime import datetime,timezone
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
INPUT=ROOT/'labs/107-video-time-evidence/exercise-inputs-v1.json'


def ident(p):
    b=p.read_bytes()
    return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def calculate(case):
    x=case['input'];k=case['id']
    if k=='E01':
        prior=json.loads((ROOT/'research/video-videomae-c1-run-acceptance-v1.json').read_text(encoding='utf-8'))
        for item in prior['preserved_A_files']:
            got=ident(ROOT/item['path'])
            if got['bytes']!=item['bytes'] or got['sha256']!=item['sha256']:raise ValueError('Original A evidence changed')
        rows=json.loads((ROOT/'labs/107-video-time-evidence/results/first-run-v1/results.json').read_text(encoding='utf-8'))
        r={v['id']:v['result'] for v in rows};out={}
        for name in x['saved_A_ids']:
            a=r[name]
            if name in ['T02','T03','T04']:out[name]=[a['successes'],a['unique_frames'],a['unique_contents'],a['lamp_evidence']]
            elif name in ['T06','T07']:out[name]=[a['frames'][0],a['signed_errors'][0]]
            else:out[name]=[a['frames'][0],a['statuses'][0]]
        return out
    if k=='E02':
        lamp=x['lamp_pts']*Q(x['video_time_base'])-Q(x['video_origin'])
        pulse=Q(x['audio_origin'])+Q(x['audio_sample'],x['sample_rate'])-Q(x['video_origin'])
        wrong=Q(x['audio_sample'],x['sample_rate'])-lamp
        return {k:str(v) for k,v in dict(lamp=lamp,pulse=pulse,correct_difference=pulse-lamp,
            independent_zero_difference=wrong,extra_shift=wrong-(pulse-lamp),cropped_pulse=pulse-Q(x['crop']),
            cropped_lamp=lamp-Q(x['crop']),absolute_offset=Q(x['video_origin'])+Q(x['crop'])).items()}
    if k=='E03':
        groups=x['frames']//x['temporal'];spatial=(x['height']//x['patch'])*(x['width']//x['patch'])
        raw=groups*spatial;per=x['channels']*x['temporal']*x['patch']**2;merged=raw//x['merge']**2
        kv=2*x['layers']*x['kv_heads']*x['head_dim']*x['bytes_per_scalar'];total=kv*x['cache_length']
        return dict(raw_blocks=raw,scalars_per_block=per,packed_scalars=raw*per,visual_tokens=merged,
            large_raw_blocks=raw*4,large_visual_tokens=merged*4,large_packed_scalars=raw*per*4,
            group_attention_items=groups*spatial**2,joint_attention_items=raw**2,
            KV_bytes_per_token=kv,KV_bytes=total,KV_MiB=total//2**20,batch4_KV_MiB=4*total//2**20)
    if k=='E04':
        space=x['spatial_grid'][0]*x['spatial_grid'][1];masked=int(space*Q(x['mask_ratio']))*x['time_blocks']
        n=x['batch']*masked*x['target_scalars'];square=n*x['constant_error']**2
        a=list(map(Q,x['channel_values']));mean=sum(a)/len(a);ss=sum((v-mean)**2 for v in a)
        return dict(masked=masked,visible=space*x['time_blocks']-masked,loss_denominator=n,squared_error_sum=square,
            MSE=str(Q(square,n)),wrong_block_only_MSE=str(Q(square,x['batch']*masked)),mean=str(mean),
            unbiased_variance=str(ss/(len(a)-1)),population_variance=str(ss/len(a)))
    if k=='E05':
        a,b=x['gold'];c,d=x['prediction'];intersection=max(0,min(b,d)-max(a,c));iou=Q(intersection,(b-a)+(d-c)-intersection)
        return dict(full_accuracy=str(Q(x['correct'],x['questions'])),coverage=str(Q(x['parseable'],x['questions'])),
            conditional_accuracy=str(Q(x['correct'],x['parseable'])),IoU=str(iou),threshold_hits=[iou>=Q(q) for q in x['thresholds']])
    if k=='E06':
        n=sum(map(sum,x['counts']));g=sum(map(sum,x['gradient_sums']));world=x['world_size']
        rank_means=[Q(sum(gs),sum(ns)) for gs,ns in zip(x['gradient_sums'],x['counts'])]
        micro_means=[Q(g,n) for gs,ns in zip(x['gradient_sums'],x['counts']) for g,n in zip(gs,ns)]
        scaled=[Q(world*sum(gs),n) for gs in x['gradient_sums']];ddp=sum(scaled)/world
        w=Q(x['initial_weight'])-Q(x['lr'])*Q(g,n)
        return dict(N=n,gradient_sum=g,correct_gradient=str(Q(g,n)),mean_of_rank_means=str(sum(rank_means)/world),
            mean_of_micro_means=str(sum(micro_means)/len(micro_means)),scaled_rank_gradients=list(map(str,scaled)),
            DDP_gradient=str(ddp),extra_accumulation_division=str(ddp/len(x['counts'][0])),first_weight=str(w),
            second_weight=str(w-Q(x['lr'])*Q(x['tail_gradient_sum'],x['tail_count'])),wrong_tail_weight=str(w-Q(x['lr'])*Q(x['tail_gradient_sum'],n)))
    raise ValueError(k)


def main():
    data=json.loads(INPUT.read_text(encoding='utf-8'));assert data['actual_results'] is None
    rows=[]
    for case in data['cases']:
        try:
            actual=calculate({'id':case['id'],'input':case['input']})
            rows.append(dict(id=case['id'],actual=actual,expected=case['expected'],passed=actual==case['expected']))
        except Exception as e:rows.append(dict(id=case['id'],passed=False,error=type(e).__name__,message=str(e)))
    report=dict(scope='Six authored exercises, standard-library rational arithmetic plus read-only reuse of A; no media/model/optimizer execution',
        created_at=datetime.now(timezone.utc).isoformat(),input=ident(INPUT),source=ident(Path(__file__)),results=rows,
        passed=len(rows)==6 and all(r['passed'] for r in rows),old_experiments_rerun=False)
    p=ROOT/'research/video-exercise-arithmetic-v1.json'
    with p.open('xb') as stream:stream.write((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps({'passed':report['passed'],'cases':len(rows),'failed':[r['id'] for r in rows if not r['passed']],'old_experiments_rerun':False}))
    return 0 if report['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
