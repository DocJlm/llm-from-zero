"""Deterministic virtual completion schedule; time units are never real seconds."""
import heapq,math


def simulate(items,workers,release_fraction):
    if not items or type(workers) is not int or workers<1 or not 0<release_fraction<=1:raise ValueError('simulation configuration')
    if len({x['id'] for x in items})!=len(items) or any(type(x['duration']) is not int or x['duration']<1 for x in items):raise ValueError('duration/identity')
    available=[(0,i) for i in range(workers)];heapq.heapify(available);events=[]
    for row in items:
        start,worker=heapq.heappop(available);finish=start+row['duration']
        events.append({'id':row['id'],'worker':worker,'started':start,'finished':finish,'duration':row['duration'],'behavior_version':0})
        heapq.heappush(available,(finish,worker))
    events.sort(key=lambda x:(x['finished'],x['id']));need=math.ceil(len(items)*release_fraction)
    boundary=events[need-1]['finished'];released=[e for e in events if e['finished']<=boundary];pending=[e for e in events if e['finished']>boundary]
    # Work started before the learner's first illustrative update keeps version0.
    # Events merely simulate frozen duration: no neural outputs or speed claim.
    return {'clock':'virtual units, not measured seconds','all_tasks':len(items),'workers':workers,'release_fraction':release_fraction,
            'first_release_time':boundary,'released_at_boundary':len(released),'pending_at_boundary':len(pending),
            'final_completion_time':max(e['finished'] for e in events),'total_service_units':sum(x['duration'] for x in items),
            'released_mean_duration':sum(x['duration'] for x in released)/len(released),
            'all_mean_duration':sum(x['duration'] for x in events)/len(events),'events':events,
            'retained_final_denominator':len(events),'learner_update_time_not_modeled':True}


def filter_groups(groups,group_size,criterion='strict_reward'):
    if criterion not in ('strict_reward','training_reward') or type(group_size) is not int or group_size<2:raise ValueError('filter contract')
    seen=set();retained=[];rejected=[];all_tokens=0
    for group in groups:
        if not isinstance(group['id'],str) or group['id'] in seen:raise ValueError('duplicate group')
        seen.add(group['id']);rows=group['rows']
        if len({r['sample_id'] for r in rows})!=len(rows):raise ValueError('duplicate sample')
        if any(type(r['generated_tokens']) is not int or r['generated_tokens']<0 for r in rows):raise ValueError('token count')
        all_tokens+=sum(r['generated_tokens'] for r in rows)
        if len(rows)!=group_size or any(r.get('status')!='ok' for r in rows):reason='incomplete_or_failed'
        else:
            rewards=[r[criterion] for r in rows]
            if any(type(x) not in (int,float) or x not in (0,1) for x in rewards):raise ValueError('binary filter criterion')
            reason='constant_'+str(int(rewards[0])) if len(set(rewards))==1 else None
        (retained if reason is None else rejected).append({'id':group['id'],'reason':reason,'rows':rows})
    kept_tokens=sum(r['generated_tokens'] for g in retained for r in g['rows'])
    return {'criterion':criterion,'group_size':group_size,'sampled_groups':len(groups),'retained_groups':len(retained),
            'sampled_responses':sum(len(g['rows']) for g in groups),'retained_responses':sum(len(g['rows']) for g in retained),
            'all_generated_tokens':all_tokens,'retained_tokens':kept_tokens,'filtered_or_failed_tokens':all_tokens-kept_tokens,
            'retained':retained,'rejected':rejected,'optimizer_updates':0}
