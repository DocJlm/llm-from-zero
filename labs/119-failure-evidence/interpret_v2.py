"""Display the actual interval levels returned by the frozen Lab119 calculation."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy


CORE = Path(__file__).resolve().with_name('interpret_v1.py')
EXPECTED = 'd0b7ca2a8ca9ad34ebfbddf78ce90cc3f111596922887075f4ea5018044647af'


def summarize(case):
    def interval(name,decision):
        item=case[name]
        return dict(interval_level=item['interval_level'],interval=item['interval'],reject=item[decision])

    return dict(id=case['id'],alpha=case['alpha'],bounds=case['bounds'],
                zero_difference=interval('zero_test','reject'),
                equivalence=interval('equivalence_test','reject_union_null'),
                near_numeric_boundary=case['near_numeric_boundary'],quadrant=case['quadrant'])


def run(input_path,output_path):
    output=Path(output_path)
    if output.exists():
        raise FileExistsError('output_must_be_new')
    if sha256(CORE.read_bytes()).hexdigest()!=EXPECTED:
        raise ValueError('unexpected_core_sha256')
    # Do not invoke the old CLI, whose field names assumed alpha=0.05.
    compute=runpy.run_path(str(CORE))['run']
    report=compute(Path(input_path),output)
    if report['sources']['script_sha256']!=EXPECTED:
        raise ValueError('unexpected_report_source')
    script=Path(__file__).read_bytes()
    with (output/'interpret_v2.py').open('xb') as f:
        f.write(script)
    summary=dict(schema='lab119-interval-summary-v2',
                 scope='authored known-SE examples only; null decisions require numerical review',
                 core_sha256=EXPECTED,entry_sha256=sha256(script).hexdigest(),
                 report_sha256=sha256((output/'report.json').read_bytes()).hexdigest(),
                 cases=[summarize(case) for case in report['cases']])
    with (output/'summary.json').open('xb') as f:
        f.write((json.dumps(summary,indent=2,ensure_ascii=False,allow_nan=False)+'\n').encode('utf8'))
    return summary


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(run(args.input,args.output),ensure_ascii=True,indent=2,allow_nan=False))
