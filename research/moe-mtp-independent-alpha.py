"""Execute the frozen run.py grouped expression under one changed alpha, not a full rerun."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT/'labs/49-moe-mtp'
OUT = ROOT/'research/reading/moe-mtp-independent-alpha-v1.json'
if OUT.exists():
    raise FileExistsError(OUT)
sys.path.insert(0,str(LAB))
import torch
import common
import moe
common.setup()
source_path = LAB/'run.py'
source = source_path.read_text(encoding='utf8')
function = next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='moe_report')
statement = next(n for n in function.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='grouped' for t in n.targets))
expression = compile(ast.Expression(body=statement.value),str(source_path),'eval')
config = copy.deepcopy(common.load_config())
config['moe']['auxiliary_alpha'] = .03
p = moe.make_parameters(config)
probability = torch.softmax(p['x']@p['router'],dim=-1)
observed_grouped = eval(expression,{'moe':moe,'probability':probability})
expected_grouped = (moe.auxiliary(probability[:3],alpha=.03)[0]+moe.auxiliary(probability[3:],alpha=.03)[0])/2
configured_whole = moe.auxiliary(probability,alpha=config['moe']['auxiliary_alpha'])[0]
assert torch.allclose(expected_grouped,observed_grouped*3,atol=1e-15,rtol=0)
assert not torch.isclose(observed_grouped,expected_grouped,atol=1e-6,rtol=0)
result={'config_on_disk_unchanged_alpha':common.load_config()['moe']['auxiliary_alpha'],
        'in_memory_alpha':.03,'source':str(source_path.relative_to(ROOT)),
        'source_sha256':hashlib.sha256(source_path.read_bytes()).hexdigest(),
        'actual_executed_expression_line':statement.lineno,
        'actual_executed_expression':ast.get_source_segment(source,statement.value),
        'whole_group_with_config_alpha':float(configured_whole.detach()),
        'grouped_as_frozen_run_expression':float(observed_grouped.detach()),
        'grouped_with_matching_alpha':float(expected_grouped.detach()),
        'ratio_expected_to_observed':float((expected_grouped/observed_grouped).detach()),
        'scope':'Execute only AST-extracted exact grouped expression with actual fixed probabilities and changed in-memory alpha. No old full MoE suite, no MTP suite, no saved report rewrite, no optimizer update.'}
with OUT.open('x',encoding='utf8') as handle:
    json.dump(result,handle,ensure_ascii=False,indent=2);handle.write('\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
