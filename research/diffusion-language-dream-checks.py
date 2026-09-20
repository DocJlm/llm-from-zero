"""Original small mathematical checks for Dream reading; no upstream module is imported."""
import hashlib
import itertools
import json
import math
from pathlib import Path
import platform

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/reading/diffusion-language-dream-checks.json"
assert not OUT.exists()

# Eq5, with the geometric mass Geo(p,k)=p*(1-p)**k for k>=0.
p = .1
clean = [True, False, True, False, False, True]
matrix = [[0.0 if i == j else .5*p*(1-p)**(abs(i-j)-1) for j in range(6)] for i in range(6)]
weights = [sum(matrix[i][j] for i in range(6) if clean[i]) if not clean[j] else 0.0 for j in range(6)]
assert all(abs(a-b)<1e-14 for a,b in zip(weights,[0,.13645,0,.1355,.13145,0]))
assert all(sum(row) <= 1 for row in matrix)
all_mask_weights = [sum(matrix[i][j] for i in range(6) if False) for j in range(6)]
assert all_mask_weights == [0]*6

# Sum over all four masks: random-mask mean is a different objective.
t = .25
losses = [.7,1.3]
fixed_mean = random_mean_zero_for_empty = 0.0
mask_rows = []
for mask in itertools.product([False,True], repeat=2):
    k = sum(mask)
    probability = t**k * (1-t)**(2-k)
    weighted_sum = sum(v/t for v,m in zip(losses,mask) if m)
    fixed = weighted_sum/2
    random = weighted_sum/k if k else 0.0
    fixed_mean += probability*fixed
    random_mean_zero_for_empty += probability*random
    mask_rows.append({"mask":mask,"probability":probability,"fixed_denominator":fixed,"random_denominator_empty_set_to_zero":random})
assert abs(fixed_mean-1) < 1e-14
assert abs(random_mean_zero_for_empty-1.75) < 1e-14
assert abs(random_mean_zero_for_empty/(1-(1-t)**2)-4) < 1e-14

# The Dream alignment is a shift, independent of the attention visibility mask.
source_rows = [0] + list(range(4))
assert source_rows == [0,0,1,2,3]
# A two-position uniform attention counterexample: the right visible value matters.
assert (1+3)/2 == 2 and (1+7)/2 == 4

# Algebraic schedule illustration, with independently implemented floor counts.
steps,eps,remaining = 4,.001,7
times = [1+(eps-1)*i/steps for i in range(steps+1)]
transfers = []
for i,(now,nxt) in enumerate(zip(times,times[1:])):
    count = math.floor(remaining*(1-nxt/now)) if i<steps-1 else remaining
    transfers.append(count)
    remaining -= count
assert sum(transfers)==7 and remaining==0 and len(set(transfers))>1

# Fixed common top-k derived from batch-average masks is unsafe for unequal masks.
mask_id = 9
batch = [[1,2,3,9],[1,9,9,9]]
counts = [sum(v==mask_id for v in row) for row in batch]
common_k = int(sum(counts)/len(counts)) # last-step expression
selected_fixed_positions = []
for row in batch:
    ranking = sorted(range(len(row)), key=lambda i: (row[i]!=mask_id,i))
    selected_fixed_positions.append([i for i in ranking[:common_k] if row[i]!=mask_id])
assert len(selected_fixed_positions[0])==1
assert counts[1]-common_k==1

# Correct marginals do not make simultaneously sampled positions jointly correct.
parallel_invalid_probability = .5*.5 + .5*.5
assert parallel_invalid_probability == .5

# Count from the inspected model configuration and the inspected layer definitions.
config_path = ROOT / ".references/diffusion-language/hf-dream/05334cb9faaf763692dcf9d8737c642be2b2a6ae/config.json"
raw = config_path.read_bytes()
config = json.loads(raw)
d,m,l,v = (config[k] for k in ("hidden_size","intermediate_size","num_hidden_layers","vocab_size"))
h = d // config["num_attention_heads"]
kv = config["num_key_value_heads"]*h
attn_weights = 2*d*d + 2*d*kv
attn_bias = d+2*kv
ffn_weights = 3*d*m
norm_weights = 2*d
total = 2*v*d + l*(attn_weights+attn_bias+ffn_weights+norm_weights) + d
assert total == 7615616512

result = {"status":"passed","python":platform.python_version(),
          "scope":"Original standard-library mathematical reconstructions, not execution of upstream training or sampler code, not actual model inference; no optimizer/weights/GPU/network used.",
          "cart":{"p":p,"clean_positions":[i for i,c in enumerate(clean) if c],"masked_weights":weights,"all_mask_weights":all_mask_weights},
          "loss_denominator":{"t":t,"fixed_token_mean_expectation":fixed_mean,"random_mask_mean_empty_zero_expectation":random_mean_zero_for_empty,"random_mask_mean_conditional_nonempty_expectation":4,"enumeration":mask_rows},
          "shift_source_rows":source_rows,
          "schedule":{"timesteps":times,"transfer_counts":transfers,"scope":"Equal mask counts, non-MASK predictions, identity hooks; scalar arithmetic illustration, not wall clock or model quality"},
          "unequal_batch_counterexample":{"mask_counts":counts,"common_final_k":common_k,"selected_fixed_positions":selected_fixed_positions,"second_row_masks_remaining":1},
          "parallel_independent_marginals_invalid_probability":parallel_invalid_probability,
          "parameter_account":{"config_sha256":hashlib.sha256(raw).hexdigest(),"attention_weights_per_layer":attn_weights,"qkv_bias_per_layer":attn_bias,"ffn_weights_per_layer":ffn_weights,"norm_weights_per_layer":norm_weights,"total":total,"bf16_weight_bytes":total*2,"bf16_weight_gib":total*2/(2**30),"kind":"configuration-derived arithmetic, not allocated numel nor measured memory peak"}}
OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(json.dumps(result,ensure_ascii=False,indent=2))
