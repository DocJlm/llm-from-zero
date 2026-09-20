"""Read saved artifacts, check source identities and all numerical fields; no updates."""
from pathlib import Path
import argparse,json
import torch
from checks import check_report
from run_lab import load,identities,FIXTURE,checkpoint,software

def main():
    p=argparse.ArgumentParser();p.add_argument('output_dir',type=Path);args=p.parse_args()
    fixture=load(FIXTURE);torch.set_num_threads(fixture['threads'])
    report=load(args.output_dir/'report.json')
    assert report['identities']==identities(),'Source identity mismatch'
    assert report['software']==software(),'Software differs from the recorded exact replay'
    assert report['fixture_id']==fixture['id'],'Fixture ID mismatch'
    assert report['sampling_provenance']==fixture['uniform_provenance'],'Sampling provenance mismatch'
    assert report['kind']=='three_logit_probability_tree_not_language_model_training','Experiment kind mismatch'
    assert set(report['variants'])==set(fixture['variants']),'Recipe set mismatch'
    assert report['formal_optimizer_steps']==len(fixture['variants'])*fixture['steps'],'Update budget mismatch'
    assert report['resume_replay_steps']==len(fixture['variants']),'Replay budget mismatch'
    resumed={}
    for variant in fixture['variants']:
        saved_checkpoint=load(args.output_dir/f'{variant}-step1.json')
        expected_checkpoint=checkpoint(fixture,variant,report['variants'][variant][0])
        assert saved_checkpoint==expected_checkpoint,f'Checkpoint differs from its first step: {variant}'
        replay=load(args.output_dir/f'{variant}-resumed.json')
        assert replay['variant']==variant,f'Replay recipe mismatch: {variant}'
        assert replay['software']==report['software'],f'Replay software mismatch: {variant}'
        resumed[variant]=replay
    result=check_report(report,fixture,resumed)
    assert result==report['verification'],'Verification differs from saved report'
    print(json.dumps({'status':'passed','checks':result['count'],
                      'finite_difference_coordinates':result['finite_difference_coordinates'],
                      'max_difference_error':result['finite_difference_max_absolute_error'],
                      'checkpoints_matched_to_first_steps':len(fixture['variants']),
                      'scope':'saved numeric fields, checkpoint parameters/recipe/identity, replay metadata and equality; no optimizer steps'},ensure_ascii=False))
if __name__=='__main__':main()
