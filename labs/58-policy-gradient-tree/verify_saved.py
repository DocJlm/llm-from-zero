"""Read saved artifacts, check source identities and all numerical fields; no updates."""
from pathlib import Path
import argparse,json
import torch
from checks import check_report
from run_lab import load,identities,FIXTURE

def main():
    p=argparse.ArgumentParser();p.add_argument('output_dir',type=Path);args=p.parse_args()
    fixture=load(FIXTURE);torch.set_num_threads(fixture['threads'])
    report=load(args.output_dir/'report.json')
    assert report['identities']==identities(),'Source identity mismatch'
    resumed={v:load(args.output_dir/f'{v}-resumed.json') for v in fixture['variants']}
    result=check_report(report,fixture,resumed)
    assert result==report['verification'],'Verification differs from saved report'
    print(json.dumps({'status':'passed','checks':result['count'],
                      'finite_difference_coordinates':result['finite_difference_coordinates'],
                      'max_difference_error':result['finite_difference_max_absolute_error'],
                      'scope':'saved numeric fields and resume equality; no optimizer steps'},ensure_ascii=False))
if __name__=='__main__':main()
