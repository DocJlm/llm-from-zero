"""Fixed-denominator evaluation slices; incomplete full-seed runs stay missing."""
from collections import Counter
from independent_score import score


def report(tasks,responses,split_by_id):
    if set(split_by_id)!={t['id'] for t in tasks}:raise ValueError('split mapping must match all inputs')
    graded=score(tasks,responses);details={r['id']:r for r in graded['details']};groups={}
    for task in tasks:
        row=details[task['id']]
        for key in [('split',split_by_id[task['id']]),('nodes',str(len(task['nodes']))),
                    ('budget','up_to_8' if task['max_actions']<=8 else 'over_8')]:
            g=groups.setdefault(key,{'denominator':0,'successes':0,'reasons':Counter()});g['denominator']+=1;g['successes']+=row['success'];g['reasons'][row['reason']]+=1
    slices=[]
    for (axis,key),g in sorted(groups.items()):
        slices.append({'axis':axis,'key':key,'denominator':g['denominator'],'successes':g['successes'],
                       'success_rate':g['successes']/g['denominator'] if graded['submission_valid'] else None,'reasons':dict(g['reasons'])})
    return {'overall':graded,'slices':slices,'scope':'Output quality on registered inputs; not training reward.'}


def seed_summary(entries,expected=(17,29,43)):
    if len({e['seed'] for e in entries})!=len(entries) or any(e['seed'] not in expected for e in entries):raise ValueError('seed identity')
    full={e['seed']:e for e in entries if e['profile']=='full' and e['step']==e['total_steps'] and e['full_budget_matches_plan']}
    missing=[s for s in expected if s not in full]
    return {'expected_seeds':list(expected),'diagnostic_seen_seeds':sorted(e['seed'] for e in entries if e['profile']=='diagnostic'),
            'full_completed_seeds':sorted(full),'full_missing_seeds':missing,
            'full_mean_success_rate':None if missing else sum(full[s]['success_rate'] for s in expected)/len(expected)}
