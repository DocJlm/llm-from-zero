"""Compare an observation with an explicit end on Lab120's authored timeline."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy

BASE=Path(__file__).resolve().parent
INPUT=BASE/'author-resources-v1.json'
SOURCE_SHA256='38b4d026c6858c12b39537e2bbada236035aa15e99a50bea485d8e5b3b28b372'
summarize=runpy.run_path(str(BASE/'record_packet_v1.py'))['resource_summary']


def compare(second):
    if type(second) is not int or not 150<=second<=180:
        raise ValueError('this exercise compares integer times 150 through 180')
    raw=INPUT.read_bytes()
    if sha256(raw).hexdigest()!=SOURCE_SHA256:
        raise ValueError('unexpected timeline identity')
    result={}
    for key,ended in [('last_observation',False),('release_confirmed',True)]:
        data=json.loads(raw)
        row,=[s for s in data['segments'] if s['id']=='c-allocation']
        if ended:
            row.update(status='failed',end=second,last_observed=None)
        else:
            row['last_observed']=second
        report=summarize(data)
        result[key]=dict(
            status_of_C=row['status'],end=row['end'],last_observed=row['last_observed'],
            gpu_a=report['per_device_class']['GPU-A'],sum_seconds=report['sum_segment_observed_seconds'],
            union_seconds=report['observed_union']['seconds'],intervals=report['observed_union']['intervals'],
            envelope_seconds=report['observed_envelope_seconds'],
            uncovered_seconds=report['uncovered_within_observed_envelope_seconds'],
            unknown_ends=report['unknown_end_segments'],planned=report['planned_segments'],
            observed_allocations_complete=report['total_complete'])
    return dict(second=second,source=SOURCE_SHA256,
                scope='two hypothetical records, not observed hardware, busy time or a release-time estimate',
                **result)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--second',type=int,default=160)
    args=parser.parse_args()
    try:
        print(json.dumps(compare(args.second),indent=2))
    except ValueError as error:
        parser.error(str(error))
