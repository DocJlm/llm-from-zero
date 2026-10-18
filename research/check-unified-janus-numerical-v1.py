"""Check published arithmetic and independent toy derivations with standard-library fractions."""
from pathlib import Path
from fractions import Fraction as F
from itertools import product
import hashlib
import json
import math
import platform

ROOT=Path(__file__).resolve().parents[1]
INPUT=ROOT/'research/unified-janus-numerical-inputs-v1.json'
OUT=ROOT/'research/unified-janus-numerical-check-v1.json'
assert not OUT.exists()
cfg=json.loads(INPUT.read_text(encoding='utf8'));p=cfg['paper'];t=cfg['original_toy'];expected=cfg['precomputed_expectations']
pdf=ROOT/'.references/multimodal-unified/janus-v1/paper.pdf'
assert hashlib.sha256(pdf.read_bytes()).hexdigest()==p['sha256']
relative=(F(p['gqa_new'])-F(p['gqa_old']))/F(p['gqa_old'])
assert relative==F(expected['gqa_relative_change'])
assert relative*100!=F(p['gqa_claimed_relative_percent'])
macro=sum(map(F,p['gen_eval_table3']))/len(p['gen_eval_table3'])
assert macro==F(expected['gen_eval_macro_from_rounded_rows'])
delta={k:F(v)-F(p['table5_understanding_only'][k]) for k,v in p['table5_joint'].items()}
assert delta['MMB']==F(expected['table5_mmb_delta']) and delta['SEED']==F(expected['table5_seed_delta'])
images=[[F(b) if i in t['foreground_indices'] else F(0) for i in range(t['side']**2)] for b in t['brightness_values']]
mean=[sum(x)/len(images) for x in zip(*images)]
loss=sum(sum((a-b)**2 for a,b in zip(image,mean))/len(mean) for image in images)/len(images)
assert loss==F(expected['best_deterministic_reconstruction_mse'])
# Under the specified equiprobable two-image source, one fixed decoded image identifies at most one input.
success=max(sum(prediction==image for image in images) for prediction in images)/len(images)
assert F(success)==F(expected['best_exact_reconstruction_probability'])
type_prob=F(t['joint_modality_probability']);conditional=F(t['within_modality_target_probability'])
joint=type_prob*conditional;assert joint==F(expected['full_distribution_target_probability'])
loss_joint=-math.log(float(joint));loss_routed=-math.log(float(conditional));loss_type=-math.log(float(type_prob))
assert math.isclose(loss_joint,loss_routed+loss_type,rel_tol=1e-14)
def identity(path):
 b=path.read_bytes();return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
report=dict(passed=True,scope=cfg['scope'],python=platform.python_version(),input=identity(INPUT),script=identity(Path(__file__)),paper_sha256=p['sha256'],
 gqa=dict(relative_fraction=str(relative),relative_percent=float(relative*100),percentage_points=float(F(p['gqa_new'])-F(p['gqa_old'])),printed_relative_percent=p['gqa_claimed_relative_percent'],printed_claim_matches=False),
 gen_eval=dict(mean_from_rounded_category_numbers=str(macro),decimal=float(macro),printed=p['gen_eval_reported'],original_unrounded_scores_unknown=True),
 table5_joint_minus_understanding_only={k:str(v) for k,v in delta.items()},
 toy=dict(source_images=[[str(v) for v in x] for x in images],optimal_mean=[str(v) for v in mean],mse=str(loss),exact_identity_success=str(F(success)),scope='coarse synthetic class representation; does not prove all semantic encoders lose brightness or that sampling a correct conditional distribution is failure'),
 output_spaces=dict(joint_target_probability=str(joint),joint_nll=loss_joint,routed_nll=loss_routed,modality_nll=loss_type),
 model_runs=0,optimizer_calls=0,GPU_used=False)
OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(report,ensure_ascii=False))
