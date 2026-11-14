"""Verify each claimed matrix and the optimum costs using the fixed teaching cases."""
from itertools import permutations
import json
from pathlib import Path
from run import CASES, score

rows = json.loads((Path(__file__).resolve().parent/'reference.json').read_bytes())
assert [r['case'] for r in rows] == list(CASES)
assert [(r['plain_errors'],r['speaker_errors']) for r in rows] == [
    (0,0), (0,0), (0,4), (0,8), (0,4), (1,1), (2,2), (1,1)]
count = 0
for row in rows:
    assert json.loads(json.dumps(score(row['case']))) == row
    matrix = row['cost_matrix']
    costs = [sum(matrix[i][j] for i,j in enumerate(p)) for p in permutations(range(len(matrix)))]
    assert min(costs)==row['speaker_errors'] and costs.count(min(costs))==row['tied_best']
    count += len(costs)
assert rows[3]['tied_best']==rows[4]['tied_best']==2
assert rows[5]['target_types_recalled']==rows[7]['target_types_recalled']==['amber','jade']
assert rows[7]['distractor_types_present']==['opal']
print(f'{len(rows)} cases and {count} admissible speaker assignments checked.')
