"""Counts and denominators, without model accuracy claims."""
from collections import Counter
from common import POLICIES,GROUPS

def build(worlds,candidates,groups):
    rows=[]
    for split in ['all','train','dev','test']:
        for policy in POLICIES:
            selected=[r for r in candidates if r['policy']==policy and (split=='all' or r['split']==split)]
            n=len(selected);formatted=sum(r['format_valid'] for r in selected)
            counts={field:sum(r[field] is True for r in selected) for field in ['used_all_cards','steps_valid','answer_matches_target','certificate_correct','same_language']}
            rows.append(dict(split=split,policy=policy,n=n,format_valid=formatted,**counts,
                reward_sum_units=sum(r['reward_units'] for r in selected),output_tokens=sum(r['output_length'] for r in selected),
                correct_over_all={'numerator':counts['certificate_correct'],'denominator':n},
                target_match_given_format={'numerator':counts['answer_matches_target'],'denominator':formatted,'value':None if not formatted else counts['answer_matches_target']/formatted}))
    group_rows=[]
    for split in ['all','train','dev','test']:
        for kind in GROUPS:
            selected=[g for g in groups if g['kind']==kind and (split=='all' or g['split']==split)]
            group_rows.append(dict(split=split,kind=kind,n=len(selected),filtered=sum(g['filtered_zero_advantage'] for g in selected),
                all_correct=sum(g['correct_count']==len(g['candidate_ids']) for g in selected),
                all_wrong=sum(g['correct_count']==0 and g['format_valid_count']==len(g['candidate_ids']) for g in selected)))
    hist=Counter(w['solution_count'] for w in worlds)
    return dict(candidate_rows=rows,group_rows=group_rows,solution_count_histogram={str(k):v for k,v in sorted(hist.items())},
        scope='Deterministic diagnostic outputs use a solver; these are not learned-model results.',
        format_failure_fields='None: not graded after format gate; never converted to correct/incorrect data.')
