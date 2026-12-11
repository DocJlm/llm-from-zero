"""Write the complete B run matrix without launching training or inference."""
from pathlib import Path
import argparse
import itertools
import json
import b_unified_experiment_v1 as b
import data_eval_v1 as material


def validation_checkpoints(cfg):
    return list(range(cfg['save_every'], cfg['total_updates'] + 1, cfg['save_every']))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=False)
    cfg,_,_=b.setup()
    jobs=[]
    for sharing,representation,seed in itertools.product(cfg['sharing'],cfg['representation'],cfg['training_seeds']):
        job_id=f'{sharing}-{representation}-seed{seed}'
        jobs.append({'job_id':job_id,'sharing':sharing,'representation':representation,'seed':seed,
                     'status':'not_started','planned_updates':cfg['total_updates'],'global_batch':8,'micro_batch':2,
                     'validation_checkpoints':validation_checkpoints(cfg),
                     'validation_requests_each':672,'test_requests_after_selection':672,
                     'condition_ablation_modes':['no_image','no_text'],'mixed_control_images':2,'mixed_control_text_refs':8,
                     'actual_optimizer_calls':None,'checkpoint':None,'metrics':None,'GPU':None,'elapsed_seconds':None})
    material.dump_lines(args.output/'jobs.jsonl',jobs)
    material.dump(args.output/'plan.json',{'schema':'lab113-B-plan-v1','protocol':b.protocol(cfg),
                                        'jobs':len(jobs),'training_updates_planned':24000,'task_presentations_planned':192000,
                                        'validation_points':120,'validation_requests_planned':80640,'test_requests_planned':8064,
                                        'ablation_requests_planned':16128,'execution_started':False,
                                        'jobs_sha256':b.sha(args.output/'jobs.jsonl')})
    print(json.dumps({'jobs':len(jobs),'execution_started':False}))


if __name__=='__main__':
    main()
