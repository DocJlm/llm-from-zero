"""Recheck saved small CPU outputs and the CLI's no-overwrite behavior."""
from pathlib import Path
import hashlib
import json
import math
import subprocess
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / 'labs/14-deepseek-mechanisms'
SAVED = ROOT / 'research/reading/deepseek-mechanisms-run-20260919/report.json'
sys.path.insert(0, str(LAB))
from mechanisms import Dimensions, TinyMLA
from check_examples import scalar_attention

report = json.loads(SAVED.read_text(encoding='utf-8'))
assert report['script_sha256'] == hashlib.sha256((LAB/'mechanisms.py').read_bytes()).hexdigest()
model = TinyMLA(Dimensions(**report['mla']['dimensions']), report['mla']['weight_seed'])
oracle = scalar_attention(model, report['mla']['inputs'])
for name in ['expanded_output', 'absorbed_output', 'chunked_output']:
    np.testing.assert_allclose(report['mla'][name], oracle, rtol=2e-13, atol=2e-13)

# Independently derive selected IDs and output coefficients with Python lists.
routing = report['routing']
for scores, ids, weights in zip(routing['affinities'], routing['indices_after'], routing['weights_after']):
    ranked = sorted(range(len(scores)), key=lambda i: (-(scores[i]+routing['bias'][i]), i))[:2]
    assert ids == ranked
    total = math.fsum(scores[i] for i in ranked)
    for i, value in zip(ranked, weights):
        assert math.isclose(value, routing['route_scale']*scores[i]/total, rel_tol=1e-14)

mtp = report['mtp_positions']
assert mtp['teacher_tokens'] == [102,103,104,105,106]
assert mtp['mtp_targets'] == [103,104,105,106,107]
assert mtp['valid_count'] == 5 and mtp['report_equation_denominator'] == 6
budget = report['v3_cache_estimate']
expected_bytes = (512+64)*2*131072*61
assert budget['bytes'] == expected_bytes == 9210691584
assert budget['GiB'] == expected_bytes / 1024**3 == 8.578125

script = str(LAB/'mechanisms.py')
with tempfile.TemporaryDirectory(prefix='llm0-mechanisms-') as directory:
    temporary = Path(directory).resolve()
    default = subprocess.run([sys.executable,'-X','utf8',script],cwd=temporary,capture_output=True,text=True,encoding='utf-8',check=True,timeout=30)
    assert not list(temporary.iterdir())
    output = temporary/'new-output'
    command = [sys.executable,'-X','utf8',script,'--output-dir',str(output)]
    subprocess.run(command,cwd=temporary,capture_output=True,check=True,timeout=30)
    before = (output/'report.json').read_bytes()
    refused = subprocess.run(command,cwd=temporary,capture_output=True,text=True,encoding='utf-8',timeout=30)
    assert refused.returncode != 0 and 'FileExistsError' in refused.stderr
    assert (output/'report.json').read_bytes() == before

checks = subprocess.run([sys.executable,'-X','utf8',str(LAB/'check_examples.py')],cwd=ROOT,capture_output=True,text=True,encoding='utf-8',check=True,timeout=30)
assert 'Ran 18 tests' in checks.stderr and checks.stderr.rstrip().endswith('OK')
result = {'date':'2026-09-19','python':sys.version.split()[0],'numpy':np.__version__,
          'saved_report_sha256':hashlib.sha256(SAVED.read_bytes()).hexdigest(),
          'saved_MLA_outputs_checked_against_scalar_oracle':3,
          'routing_saved_rows_recomputed':2,'mtp_and_cache_arithmetic_checked':True,
          'default_cli_creates_no_output_files':True,'existing_output_refused_unchanged':True,
          'lab_checks':18,'check_output':checks.stdout+checks.stderr,
          'limits':'Original CPU algebra only; no official weights, training, GPUs, latency or throughput measurements.'}
(ROOT/'research/reading/deepseek-mechanisms-validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Verified 18 mechanism checks, saved outputs with scalar oracle, routing/MTP/cache arithmetic and CLI no-overwrite.')
