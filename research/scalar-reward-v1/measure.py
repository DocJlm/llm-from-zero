"""Score each Lab187 answer alone and in a padded batch with a fixed scalar reward head."""
import hashlib
import json
from pathlib import Path
import struct

import torch
import torch.nn.functional as F
import transformers
from transformers import AutoModelForSequenceClassification, AutoTokenizer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PROMPTS = ROOT / 'labs/187-answer-order/prompts.json'


@torch.inference_mode()
def main():
    torch.set_num_threads(2)
    manifest = json.loads((ROOT / 'research/manifests/openassistant-reward-base.json').read_bytes())
    snapshot = ROOT / manifest['snapshot']
    for entry in manifest['files']:
        with (snapshot / entry['path']).open('rb') as f:
            assert hashlib.file_digest(f, 'sha256').hexdigest() == entry['sha256']
    model, loading = AutoModelForSequenceClassification.from_pretrained(
        snapshot, local_files_only=True, weights_only=True, output_loading_info=True)
    assert not any(loading[k] for k in ('missing_keys','unexpected_keys','mismatched_keys','error_msgs')), loading
    model.eval()
    tokenizer = AutoTokenizer.from_pretrained(snapshot, local_files_only=True)
    cases = json.loads(PROMPTS.read_bytes())
    rows = []
    for case in cases:
        ids = list(case['answers'])
        answers = [case['answers'][id] for id in ids]
        arguments = dict(padding=True, return_tensors='pt')
        batched = tokenizer([case['instruction']]*len(ids), answers, **arguments)
        batch_scores = model(**batched).logits[:, 0].tolist()
        for i, id in enumerate(ids):
            inputs = tokenizer(case['instruction'], answers[i], return_tensors='pt')
            output = model(**inputs, output_hidden_states=True)
            first = output.hidden_states[-1][:, 0]
            pool = F.gelu(F.linear(first, model.pooler.dense.weight, model.pooler.dense.bias))
            independent = F.linear(pool, model.classifier.weight, model.classifier.bias).item()
            score = output.logits.item()
            tokens = inputs['input_ids'][0].tolist()
            assert tokens == batched['input_ids'][i][batched['attention_mask'][i].bool()].tolist()
            assert abs(independent - score) < 1e-5 and abs(batch_scores[i] - score) < 1e-4
            rows.append(dict(prompt=case['id'],answer=id,input_ids=tokens,
                             ids_sha256=hashlib.sha256(struct.pack('<'+'I'*len(tokens),*tokens)).hexdigest(),
                             score=score,batch_score=batch_scores[i],recomputed_score=independent))
    report = dict(revision=manifest['revision'], prompts_sha256=hashlib.sha256(PROMPTS.read_bytes()).hexdigest(),
                  torch=torch.__version__, transformers=transformers.__version__, loading=loading,
                  dtype=str(model.dtype),device=str(model.device),layers=model.config.num_hidden_layers,
                  hidden=model.config.hidden_size,rows=rows)
    (PROMPTS.parent / 'scalar.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print([(r['prompt'],r['answer'],round(r['score'],4)) for r in rows])


if __name__ == '__main__':
    main()
