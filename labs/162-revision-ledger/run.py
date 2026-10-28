"""Generate the complete original A package in a new output directory."""
from pathlib import Path
import argparse,sys
from common import ROOT,RULES,canonical,write_json,read_json,file_record,source_records,ARTIFACTS
from corpus import generate_worlds,cases_for_world
from rules import predict_all,score
from metrics import Metrics
def run(output):
    output=Path(output);output.mkdir(exist_ok=False)
    config=read_json(ROOT/'config.json');sources=source_records();worlds,attempts=generate_worlds(config)
    print(f'Generated {len(worlds)} worlds from {attempts["attempts"]} attempts.',flush=True)
    metrics=Metrics();case_count=prediction_count=0
    with (output/'worlds.jsonl').open('x',encoding='utf8',newline='\n') as wf,(output/'cases.jsonl').open('x',encoding='utf8',newline='\n') as cf,(output/'predictions.jsonl').open('x',encoding='utf8',newline='\n') as pf:
        for world in worlds:
            wf.write(canonical(world)+'\n')
            for case in cases_for_world(world,config):
                cf.write(canonical(case)+'\n');case_count+=1;predictions=[]
                for rule,answer in predict_all(case['input_ids']).items():
                    row={'case_id':case['case_id'],'rule':rule,'answer_ids':answer,**score(answer,case['answer_ids'])};predictions.append(row);pf.write(canonical(row)+'\n');prediction_count+=1
                metrics.add(case,predictions)
    write_json(output/'metrics.json',metrics.finish())
    splits={s:[w['world_id'] for w in worlds if w['split']==s] for s in config['split_worlds']}
    write_json(output/'split-manifest.json',{'version':config['version'],'seed':config['seed'],'generation':attempts,'world_ids':splits,'unique_questions_per_split':{s:8*len(ids) for s,ids in splits.items()},'case_counts_per_split':{s:32*len(ids) for s,ids in splits.items()},'V3_training_allowed':False,'world_count':len(worlds),'case_count':case_count,'prediction_count':prediction_count,'hash_payload':'canonical UTF-8 JSON of {records: entity/revision-sorted records}, without construction_index/split/world_id','notes_seed_policy':'seed+construction_index+domain, no answer passed to NOTE streams'})
    if source_records()!=sources:raise RuntimeError('source_changed_during_run')
    write_json(output/'file-manifest.json',{'version':config['version'],'python':sys.version.split()[0],'command':'python -B -X utf8 run.py --output <new-directory>','sources':sources,'artifacts':[file_record(output/name) for name in ARTIFACTS],'case_count':case_count,'prediction_count':prediction_count,'training_steps':0,'model_forwards':0,'network_calls':0})
    print(f'Saved {case_count} cases and {prediction_count} rule predictions.',flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True,type=Path);args=parser.parse_args()
    try:run(args.output)
    except (OSError,ValueError,RuntimeError) as exc:parser.exit(1,f'{type(exc).__name__}: {exc}\n')
