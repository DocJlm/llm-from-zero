from pathlib import Path
import json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/161-shop-count';sys.path.insert(0,str(L))
from run import run
from verify_saved import verify
from common import read,save,identity,canonical
from mechanisms import report
out=D/'tmp/bootstrap-v2';run(out);result=verify(out,freeze=False)
assert read(out/'mechanisms.json')==report()
assert len(report()['groups'])==11 and report()['groups'][8]['invalid_zero_dimension_rejected'] is True
fixture={'schema':'shop-count-expected-v1','data_files':{n:identity(out/n) for n in ['problems.jsonl','answers.jsonl','worlds.jsonl','generation.json']},'mechanisms':read(out/'mechanisms.json')}
assert read(L/'expected.json')=={}
(L/'expected.json').write_text(canonical(fixture)+'\n',encoding='utf8',newline='\n')
save(D/'fixture-freeze.json',{'passed':True,'independent_corpus_rule_check':result,'mechanism_groups':11,'fixture':identity(L/'expected.json'),
 'mechanism_scope':'Analytically reviewed original finite examples; behavior tests separately cover ordering, pruning, soft gradient, image layout, geometry rejection and resource totals.'})
reference=L/'reference-run';run(reference);accepted=verify(reference)
save(D/'reference-check.json',accepted)
print(json.dumps(accepted))
