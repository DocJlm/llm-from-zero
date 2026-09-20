"""Check printed arithmetic/code and selection edge cases, without heldout forwards."""
import contextlib
import copy
import hashlib
import io
import json
import math
from pathlib import Path
import re
import sys
ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/54-small-sft'
sys.path.insert(0,str(LAB))
import train as lab
import protocol as p
chapter=ROOT/'research/reading/sft-drafts/small-sft-training.md'
raw=chapter.read_text(encoding='utf-8')
blocks=re.findall(r'```python\n(.*?)\n```',raw,re.S)
assert len(blocks)==2
outputs=[]
for index,block in enumerate(blocks,1):
    output=io.StringIO()
    with contextlib.redirect_stdout(output): exec(compile(block,f'1003-code-{index}','exec'),{})
    outputs.append({'block':index,'stdout':output.getvalue(),'sha256':hashlib.sha256(block.encode()).hexdigest()})
assert outputs[1]['stdout'].splitlines()[0]=='torch.Size([4, 18]) torch.Size([4, 18, 325]) 20'
loss,norm=map(float,outputs[1]['stdout'].splitlines()[1].split())
assert math.isclose(loss,5.248025509390634,abs_tol=2e-14)
assert math.isclose(norm,7.377941496826857,abs_tol=2e-14)
original_evaluate=p.evaluate
selection_cases=[]
try:
    for values,expected in [([5.,5.,6.],0),([5.,4.,4.],20)]:
        trainer=lab.Trainer('assistant_only')
        for step,value in zip([0,20,40],values):
            p.evaluate=lambda *args, value=value, **kwargs: {'mean_nll':value}
            trainer.step=step; trainer.record_evaluation()
        assert trainer.best['step']==expected
        saved=copy.deepcopy(trainer.best['model'])
        with lab.torch.no_grad(): next(trainer.model.parameters()).add_(1)
        assert lab.old.equal_state(saved,trainer.best['model'])
        selection_cases.append({'validation_values':values,'expected_step':expected,'actual_step':trainer.best['step'],'snapshot_not_alias':True})
finally: p.evaluate=original_evaluate
report=p.read_json(LAB/'outputs/comparison-v2/report.json')
section_numbers={}
for name,item in report['new_task'].items():
    metric=item['test']['assistant_NLL']
    values=[metric['content_nll_sum']/metric['content_targets'],metric['eot_nll_sum']/metric['eot_targets']]
    for value in values: assert f'{value:.6f}' in raw,(name,value)
    section_numbers[name]={'test_content_mean':values[0],'test_eot_mean':values[1]}
arith={'new_parameters':42*32*2,'extra_four_arrays_bytes':42*32*2*8*4,'total_four_arrays_bytes':47296*8*4,
       'softmax_example_delta':math.log(5/4),'input_presentations':526*40,'assistant_presentations':165*40,
       'supervision_ratio':526/165,'test_raw_EM_ceiling':6/12,'P29_cap':min(12,33-29),'uniform_NLL':math.log(325)}
assert arith['new_parameters']==2688 and arith['extra_four_arrays_bytes']==86016 and arith['total_four_arrays_bytes']==1513472
assert raw.count('<details>')==raw.count('</details>')==6
local_links=sorted(set(re.findall(r'(?:\]\(|link: )(/zh-cn/[^\s)]+)',raw)))
for link in local_links: assert (ROOT/'docs'/f'{link.lstrip("/")}.md').is_file(),link
dest=ROOT/'research/reading/sft-training-lab-author-check.json'
result={'schema':'lab54-author-check-v1','chapter_sha256':p.sha(chapter),'python_blocks':outputs,
        'synthetic_selection_not_heldout':selection_cases,'arithmetic':arith,'printed_content_EOT_means':section_numbers,
        'six_complete_answers':True,'existing_local_links':local_links,
        'scope':'Two exact chapter Python blocks (second is one separate mechanical update); synthetic selection, saved numeric arithmetic and link existence only. No heldout model scoring, no formal retraining.'}
lab.write_json(dest,result)
print(json.dumps(result,ensure_ascii=False,indent=2))
