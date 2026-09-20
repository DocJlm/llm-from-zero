"""Independent finite coverage route: bit masks and combinatorics, no selectors."""
from fractions import Fraction
from math import comb

def coverage_by_masks(correct_flags,k):
    n=len(correct_flags); successes=total=0
    for mask in range(1<<n):
        if mask.bit_count()!=k: continue
        total+=1
        successes+=any(flag and (mask>>i)&1 for i,flag in enumerate(correct_flags))
    return Fraction(successes,total)

def coverage_closed(n,c,k):
    if not 0<=k<=n: raise ValueError('k')
    return 1-Fraction(comb(n-c,k) if k<=n-c else 0,comb(n,k))

def work_from_saved_strings(calls):
    counts={'generation_calls':0,'verifier_calls':0,'toy_generation_input_positions':0,
            'toy_generation_output_positions':0,'toy_verifier_input_positions':0}
    # Deliberately count characters explicitly instead of using the ledger's len/sum expressions.
    for event in calls:
        inputs=0
        for _ in event['input']: inputs+=1
        if event['kind']=='generation':
            outputs=0
            for _ in event['output']: outputs+=1
            counts['generation_calls']+=1
            counts['toy_generation_input_positions']+=inputs
            counts['toy_generation_output_positions']+=outputs
        elif event['kind']=='verifier':
            counts['verifier_calls']+=1; counts['toy_verifier_input_positions']+=inputs
        else: raise ValueError('call kind')
    return counts
