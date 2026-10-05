"""Compute the precommitted two-document example; no model or tokenizer."""
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
source=ROOT/"research/reading/application-rag-hand-inputs.json"
raw=source.read_bytes()
data=json.loads(raw)
weights=list(map(F,data["retriever_weights"]))
conditional=[list(map(F,row)) for row in data["target_conditionals_by_document"]]
assert len(weights)==len(conditional)==2 and sum(weights)==1
assert all(len(row)==2 and all(0<v<1 for v in row) for row in conditional)
document_likelihoods=[math.prod(row) for row in conditional]
contributions=[w*likelihood for w,likelihood in zip(weights,document_likelihoods)]
sequence=sum(contributions)
mixtures=[sum(weights[j]*conditional[j][i] for j in range(2)) for i in range(2)]
token=math.prod(mixtures)
prefix_posterior=[weights[j]*conditional[j][0]/mixtures[0] for j in range(2)]
sequence_second=sum(prefix_posterior[j]*conditional[j][1] for j in range(2))
posterior=[v/sequence for v in contributions]
gradient=[w-r for w,r in zip(weights,posterior)]
assert sum(prefix_posterior)==sum(posterior)==1 and sum(gradient)==0
assert mixtures[0]*sequence_second==sequence and sequence!=token
assert sum(weights[j]*conditional[j][0] for j in range(2))==mixtures[0]

def fmt(value):
    if isinstance(value,list): return [fmt(v) for v in value]
    return {"fraction":str(value),"decimal":float(value)}
def nll(scores):
    largest=max(scores)
    exp=[math.exp(s-largest) for s in scores]
    normalized=[v/sum(exp) for v in exp]
    return -math.log(sum(normalized[j]*float(document_likelihoods[j]) for j in range(2)))

scores=[math.log(float(v)) for v in weights]
step=1e-5
finite_differences=[]
for j in range(2):
    left=scores.copy(); right=scores.copy()
    left[j]-=step; right[j]+=step
    numerical=(nll(right)-nll(left))/(2*step)
    error=abs(numerical-float(gradient[j]))
    assert error<1e-8
    finite_differences.append({"document":data["candidate_ids"][j],"step":step,
                               "analytic":float(gradient[j]),"central_difference":numerical,"absolute_error":error})
single_document=[{"document":name,"sequence":fmt(math.prod(row)),"token":fmt(math.prod(row))}
                 for name,row in zip(data["candidate_ids"],conditional)]
result={"computed_utc":datetime.now(timezone.utc).isoformat(),
 "scope":"Exact authored rational arithmetic and numerical derivative check only; not model probabilities or a Transformers loss execution.",
 "input":{"path":source.relative_to(ROOT).as_posix(),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()},
 "script_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
 "document_likelihoods":fmt(document_likelihoods),"weighted_document_contributions":fmt(contributions),
 "sequence_probability":fmt(sequence),"token_position_mixtures":fmt(mixtures),"token_probability":fmt(token),
 "prefix_posterior":fmt(prefix_posterior),"sequence_second_given_prefix":fmt(sequence_second),
 "full_target_posterior":fmt(posterior),"retrieval_logit_nll_gradient":fmt(gradient),
 "single_symbol":{"sequence":fmt(mixtures[0]),"token":fmt(mixtures[0])},
 "single_document":single_document,"gradient_finite_difference":finite_differences,
 "all_checks_passed":True,"model_execution":False,"tokenizer_execution":False}
with (ROOT/"research/results/application-rag-hand-v1.json").open("x",encoding="utf-8",newline="\n") as f:
    json.dump(result,f,ensure_ascii=False,indent=2); f.write("\n")
print(json.dumps(result,ensure_ascii=False,indent=2))
