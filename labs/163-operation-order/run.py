from pathlib import Path
import argparse,json
import corpus,candidates,metrics,mechanisms
from common import ROOT,ARTIFACTS,SOURCE_FILES,require_assertions,write_json,write_rows,file_record

def run(output):
    require_assertions();output=Path(output).resolve();output.mkdir(parents=True,exist_ok=False)
    worlds,prompts,split=corpus.build();records,groups=candidates.build(worlds,prompts)
    for name,rows in [('worlds',worlds),('prompts',prompts),('candidates',records),('groups',groups)]:write_rows(output/(name+'.jsonl'),rows)
    write_json(output/'metrics.json',metrics.build(worlds,records,groups))
    write_json(output/'mechanisms.json',mechanisms.build(records,groups))
    write_json(output/'split-manifest.json',split)
    expected=ROOT/'expected.json'
    write_json(output/'file-manifest.json',dict(version='operation-order-v1',
        files={name:file_record(output/name) for name in ARTIFACTS},sources={name:file_record(ROOT/name) for name in SOURCE_FILES},
        identity_anchor=file_record(expected) if expected.exists() else None,
        execution=dict(engine='Python standard library',policy_samples=0,constructed_candidates=len(records),
            full_models=0,training_steps=0,GPU_calls=0,network_requests=0),
        scope='CPU task/verifier and scalar mechanism evidence only; B/C/D are designs.'))
    return dict(worlds=len(worlds),prompts=len(prompts),candidates=len(records),groups=len(groups),
        universe_worlds=split['universe_worlds'],output=str(output),identity_anchor_present=expected.exists())

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args()
    print(json.dumps(run(args.output),ensure_ascii=False))
