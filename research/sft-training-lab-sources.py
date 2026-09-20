"""Materialize source scope; read-only verification of approved inherited files."""
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
design=ROOT/'research/reading/sft-training-design-freeze.json'
assert sha(design)=='627429e95c63271e851a799c1a41c439f9ba529f2d3fd79dcd75ddfacc08b47b'
frozen=read(design)
for row in frozen['artifacts']+frozen['inherited_sources']:
    assert sha(ROOT/row['path'])==row['sha256'],row['path']
audit=read(ROOT/'research/reading/sft-training-design-protocol-audit.json')
result={'schema':'lab54-sources-v1',
 'scope_timestamp':'sources preserve actual design-stage reading records; implementation execution is recorded separately below',
 'implementation_scope_update':'Base checkpoint subsequently used for actual forward and SFT; fixed manual_forward extracted and executed. Old verify module body and old full suite were not run.',
 'design_freeze':{'path':str(design.relative_to(ROOT)).replace('\\','/'),'sha256':sha(design)},
 'sources':audit['sources_read_or_inspected'],
 'reuse':{'decoder':'Lab28 TinyDecoder, whole source read before design',
         'lab30':'Fixed training module for decoder import/BatchStream/evaluation helpers; not the old optimization trajectory',
         'independent_forward':'AST extract only Lab30 verify_saved_run.py manual_forward lines28-53; old file read lines1-84, not old full test suite',
         'new_work':'Original chat compilation/target aggregation; fresh-stage expansion, two-mask training, complete resume, generations and source checking'},
 'data':{'path':'labs/54-small-sft/data/dialogues.json','sha256':sha(ROOT/'labs/54-small-sft/data/dialogues.json'),
         'scope':'40 original manually grouped dialogues, frozen before training; exact-byte copy preserves historical design status'},
 'not_claimed':['new whole-model independent derivation','old complete test suite rerun','external model training','general knowledge quality or universal forgetting']}
path=ROOT/'labs/54-small-sft/sources.json'
with path.open('x',encoding='utf-8',newline='\n') as stream:json.dump(result,stream,ensure_ascii=False,indent=2);stream.write('\n')
print(json.dumps({'fixed_design_artifacts_verified':len(frozen['artifacts']),'fixed_inherited_sources_verified':len(frozen['inherited_sources']),'sources_json_sha256':sha(path)},ensure_ascii=False))
