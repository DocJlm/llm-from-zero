"""Exact/scalar demonstrations. No traces below come from a trained model."""
from fractions import Fraction
import math,statistics

def objective(r,a,low=.2,high=.28):return min(r*a,min(max(r,1-low),1+high)*a)
def attention(keys,values,q=1):
    logits=[q*k for k in keys];m=max(logits);weights=[math.exp(x-m) for x in logits];z=sum(weights)
    return sum(w*v for w,v in zip(weights,values))/z

def build(candidates,groups):
    first=candidates[0]['prompt_id'];selected=[g for g in groups if g['prompt_id']==first]
    lookup={c['candidate_id']:c for c in candidates if c['prompt_id']==first}
    kept=[g for g in selected if not g['filtered_zero_advantage']]
    raw=[x/g['centered_advantage_denominator'] for g in kept for x in g['centered_advantage_numerators']]
    mu=statistics.mean(raw);sd=statistics.pstdev(raw);normal=[(x-mu)/max(sd,1e-8) for x in raw]
    audit=[];index=0;group_objectives=[];contributions=[]
    for group in kept:
        records=[];total=sum(lookup[cid]['output_length'] for cid in group['candidate_ids'])
        for cid in group['candidate_ids']:
            length=lookup[cid]['output_length'];ratios=[[.7,.9,1.1,1.4][(index+t)%4] for t in range(length)]
            values=[objective(r,normal[index]) for r in ratios]
            numerator=sum(values);contribution=numerator/total/len(kept)
            records.append(dict(candidate_id=cid,length=length,raw_advantage=raw[index],normalized_advantage=normal[index],
                                ratios=ratios,clipped_terms=values,numerator=numerator,contribution=contribution))
            contributions.append(contribution);index+=1
        value=sum(x['numerator'] for x in records)/total
        group_objectives.append(value)
        audit.append(dict(kind=group['kind'],total_output_tokens=total,records=records,token_aggregate=value,
                          equal_sequence_average=statistics.mean(x['numerator']/x['length'] for x in records)))
    micro=[contributions[i:i+4] for i in range(0,len(contributions),4)]
    normalization=dict(prompt_id=first,mean=mu,population_std=sd,epsilon=1e-8,ddof=0,sequences=len(raw),
        groups=audit,objective=statistics.mean(group_objectives),
        microbatch_widths=[len(x) for x in micro],microbatch_contribution_sums=[sum(x) for x in micro],
        accumulated_objective=sum(sum(x) for x in micro),
        wrong_equal_microbatch_scaled_estimate=len(raw)*statistics.mean(statistics.mean(x) for x in micro),
        ratio_origin='Constructed ratio cycle, not probabilities from any policy. Normalization conventions are project choices.')
    clip=[]
    for r in [.7,.8,1,1.26,1.27,1.28,1.3]:
        for a in [-1,1]:
            for hi in [.26,.28]:clip.append(dict(ratio=r,advantage=a,epsilon_low=.2,epsilon_high=hi,value=objective(r,a,high=hi)))
    actions=[0,0,1,1];versions=[0,0,1,1]
    policies={0:[Fraction(3,4),Fraction(1,4)],1:[Fraction(1,4),Fraction(3,4)]}
    behavior=[policies[v][a] for v,a in zip(versions,actions)]
    frozen=[policies[0][a] for a in actions]
    current=[Fraction(1,2)]*4
    mixed=dict(actions=actions,policy_versions=versions,behavior_probabilities=list(map(str,behavior)),
        current_probabilities=list(map(str,current)),correct_token_ratios=[str(a/b) for a,b in zip(current,behavior)],
        wrong_frozen_v0_ratios=[str(a/b) for a,b in zip(current,frozen)],
        correct_sequence_ratio=str(math.prod(current)/math.prod(behavior)),
        wrong_frozen_sequence_ratio=str(math.prod(current)/math.prod(frozen)),
        scope='Fixed Bernoulli arithmetic fixture, not a sampled rollout or a GRPO equivalence proof.')
    cache=dict(tokens=[1,2,3],old_K_weight=1,old_V_weight=1,new_K_weight=2,new_V_weight=3,query=1,
        stale_keys=[1,2,6],stale_values=[1,2,9],recomputed_keys=[2,4,6],recomputed_values=[3,6,9],
        stale_output=attention([1,2,6],[1,2,9]),recomputed_output=attention([2,4,6],[3,6,9]),
        scope='Hand-specified scalar attention; demonstrates stale states can change output. No neural forward or timing.')
    ticks=[2,9,3,8,4,7];finish=sorted(range(6),key=lambda i:(ticks[i],i));planned=[3,0,5,1,4,2]
    queue=dict(service_ticks=ticks,arrival_order=finish,prespecified_order=planned,take=3,
        earliest_three_mean_ticks=statistics.mean(ticks[i] for i in finish[:3]),
        planned_three_mean_ticks=statistics.mean(ticks[i] for i in planned[:3]),
        all_jobs_mean_ticks=statistics.mean(ticks),
        scope='Abstract service ticks, not wall time. Planned order can block but does not select on observed completion time.')
    resources=[]
    for name,l,h,q,kv,d,f in [('B',3,96,4,2,24,256),('C_optional_larger',6,256,8,4,32,768)]:
        p=l*(2*h*q*d+2*h*kv*d+3*h*f+2*h)+h+2*128*h
        resources.append(dict(model=name,layers=l,width=h,Q=q,KV=kv,head_dim=d,ffn=f,parameters=p,
            fp32_adamw_parameter_state_bytes=16*p,KV_elements_per_output_token=2*l*kv*d,
            scope='Parameter-state estimate only; excludes activations, allocator and communication buffers.'))
    return dict(scope='Seven constructed CPU mechanism audits, not training observations.',
        reward_groups=[{k:g[k] for k in ['kind','reward_units','centered_advantage_numerators','centered_advantage_denominator','filtered_zero_advantage']} for g in selected],
        normalization=normalization,clipping_cases=clip,mixed_policy=mixed,stale_cache=cache,completion_order=queue,resources=resources)
