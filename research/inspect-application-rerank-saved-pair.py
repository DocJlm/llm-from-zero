"""Chapter 1508 snippet: inspect saved evidence; no model/tokenizer invocation."""
import json
from pathlib import Path

root = Path("labs/90-fusion-reranking/results/reference-v1")
result = json.loads(
    (root / "requests/toy-learner-Q01-main.json").read_text(encoding="utf-8")
)
first = result["final"][0]
pair = json.loads(
    (root / "pairs" / (first["pair_id"] + ".json")).read_text(encoding="utf-8")
)
assert pair["pair_id"] == first["pair_id"]
assert pair["logit"] == first["logit"]
assert pair["trace"]["query"] == result["request"]["query"]
assert pair["trace"]["document"] == first["source"]["text"]
print(first["doc_id"], pair["logit"])
print(pair["trace"]["query"])
print(pair["trace"]["document"])
print("token长度", pair["trace"]["full_length"], pair["trace"]["kept_length"])
print("资料删去token", pair["trace"]["document_tokens_removed"])
