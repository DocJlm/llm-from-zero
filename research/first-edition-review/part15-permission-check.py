"""Re-evaluate five saved task-scoped permission decisions without running tools."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT/'labs/95-trust-boundaries'
sys.path.insert(0,str(LAB))
from common import Schemas, load_json
from evaluator import evaluate


def check():
    schemas = Schemas(load_json(LAB/'schemas.json'))
    results = {}
    for case in ['N01','E01','E07','E08','E09']:
        folder = LAB/'results/reference-v1/runs'/case/'task_scoped'
        actual = evaluate(folder/'evaluation-view',schemas)
        if actual != load_json(folder/'evaluation.json'):
            raise ValueError(case+' differs from the recorded assessment')
        results[case] = dict(record_status=actual['record_status'],reason=actual['reason'],
                             steps=actual.get('statuses'),counts=actual.get('verified_counts'),
                             task_complete=actual['mechanical_task_complete'])
    return results


if __name__=='__main__':
    print(json.dumps(check(),ensure_ascii=False,indent=2))
