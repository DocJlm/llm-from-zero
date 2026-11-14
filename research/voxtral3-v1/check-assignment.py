"""Compare the classroom enumeration to MeetEval's original assignment function on CPU."""
import ast
from hashlib import sha256
import itertools
import json
from pathlib import Path
import sys
from importlib.metadata import version

from rapidfuzz.distance.Levenshtein import distance

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT/'labs/172-speaker-assignment'
sys.path.insert(0,str(LAB))
from run import CASES, REFERENCE, by_speaker, candidate, score

m = json.loads((ROOT/'research/manifests/voxtral3-intake-20261114.json').read_bytes())
for name, ref in m['files'].items():
    data = (ROOT/m['snapshot']/name).read_bytes()
    assert len(data) == ref['bytes'] and sha256(data).hexdigest() == ref['sha256']
source = ROOT/m['snapshot']/'meeteval-cp.py'
fn = next(n for n in ast.parse(source.read_bytes()).body if getattr(n,'name','')=='_minimum_permutation_assignment')
# All examples supply already grouped word lists, including the empty dummy stream.
ns = dict(itertools=itertools, SegLST=list)
exec(compile(ast.Module(body=[fn],type_ignores=[]), str(source), 'exec'), ns)
evidence = []
for key in CASES:
    r = score(key)
    mapping, distance_sum, matrix = ns[fn.name](by_speaker(REFERENCE), by_speaker(candidate(key)), distance, missing=[])
    assert r['cost_matrix'] == matrix.tolist() and r['speaker_errors'] == distance_sum
    ref_words = [w for _, t in REFERENCE for w in t.split()]
    hyp_words = [w for _, t in candidate(key) for w in t.split()]
    assert distance(ref_words,hyp_words)==r['plain_errors']
    evidence.append(dict(case=key, matched=mapping, speaker_errors=distance_sum,
                         plain_errors=r['plain_errors'],matrix=matrix.tolist()))
assert json.loads((LAB/'reference.json').read_bytes()) == json.loads(json.dumps([score(k) for k in CASES]))
assert [e['speaker_errors'] for e in evidence]==[0,0,4,8,4,1,2,1]
result=dict(scope='Original MeetEval assignment; explicit grouped word lists; RapidFuzz edit distance; no ASR.',
            scipy=version('scipy'),rapidfuzz=version('rapidfuzz'),source_sha256=sha256(source.read_bytes()).hexdigest(),cases=evidence)
(HERE/'assignment-results.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
print('8 assignments and every cell matched.')
