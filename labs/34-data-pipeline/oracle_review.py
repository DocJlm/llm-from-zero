"""Compare pipeline decisions with separately written fixture intent; no tuning."""
import argparse
import itertools
import json
from pathlib import Path
import pipeline


def pairs(groups):
    return {tuple(sorted(pair)) for group in groups for pair in itertools.combinations(group,2)}


def compare(result, oracle):
    predicted=pairs(result['duplicate_groups'])
    expected=pairs(oracle['duplicate_families'])
    true_positive=predicted & expected
    false_positive=predicted-expected
    false_negative=expected-predicted
    keep={row['id'] for row in result['kept']}
    hits=set(result['report']['known_reference_hit_ids'])
    actual_contaminated=set(oracle['contaminated'])
    return {
        'duplicate_pairs':{
            'true_positive':sorted(true_positive),'false_positive':sorted(false_positive),'false_negative':sorted(false_negative),
            'precision':len(true_positive)/len(predicted) if predicted else None,
            'recall':len(true_positive)/len(expected) if expected else None,
            'population':'unordered record pairs in manually specified duplicate families; not a random web sample'},
        'lost_required_ids':sorted(set(oracle['content_to_keep'])-keep),
        'retained_reject_ids':sorted(set(oracle['content_to_reject']) & keep),
        'contamination':{'true_positive':sorted(hits & actual_contaminated),
                         'false_positive':sorted(hits-actual_contaminated),
                         'false_negative':sorted(actual_contaminated-hits)},
        'release_ready_for_training':False,
        'scope':'all hand labels were authored with the synthetic fixture; development diagnostics, no independent generalization estimate',
    }


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    result=pipeline.run()
    review=compare(result,pipeline.read_json(pipeline.DATA/'oracle.json'))
    if args.output:pipeline.write_json(args.output,review)
    print(json.dumps(review,ensure_ascii=False,indent=2))
