from pathlib import Path
import json
import sys

R = Path(__file__).resolve().parents[2]
D = Path(__file__).parent
L = R / 'labs/156-reservation-translation'
sys.path.insert(0, str(L))
from reservation_pairs import build_pairs
from reservation_io import read_jsonl, prompt, Vocabulary
from reservation_score import score_dataset

out = L / 'interventions-v1'
manifest = build_pairs(L / 'data-v2/full', out)
inputs = read_jsonl(out / 'inputs.jsonl')
truth = read_jsonl(out / 'truth.jsonl')
pairs = read_jsonl(out / 'pairs.jsonl')
responses = [{k: t[k] for k in ['id', 'instruction_lang']} | {'response': t['reference']} for t in truth]
positive = score_dataset(inputs, truth, responses)
assert len(positive) == 32 and all(r['joint_pass'] for r in positive)
negative_responses = []
for i, pair in enumerate(pairs):
    before, after = truth[2*i:2*i+2]
    changed = [k for k in before['slots'] if before['slots'][k] != after['slots'][k]]
    assert changed == [pair['changed_slot']]
    assert before['semantic_group'] == after['semantic_group'] == pair['semantic_group']
    assert prompt(inputs[2*i]) != prompt(inputs[2*i+1])
    negative_responses.append({'id': after['id'], 'instruction_lang': after['instruction_lang'], 'response': before['reference']})
negatives = score_dataset(inputs[1::2], truth[1::2], negative_responses)
for pair, row in zip(pairs, negatives):
    assert row['semantic_known'] and not row['joint_pass']
    assert [k for k, v in row['slots'].items() if v is not True] == [pair['changed_slot']]
vocab = Vocabulary(json.loads((L/'prepared-v2/full/vocabulary.json').read_text('utf8'))['tokens'])
for x, y in zip(inputs, truth):
    for text, limit, bos in [(prompt(x),192,False),(y['reference'],128,True)]:
        ids=vocab.encode(text,limit,bos=bos)
        assert 3 not in ids and vocab.decode(ids)==text
result = {'passed': True, 'pairs': 16, 'rows': 32, 'positive_joint': 32, 'stale_translation_rejected': 16,
          'only_intervened_slot_wrong': True, 'groups_unchanged_within_pairs': True,
          'full_training_vocabulary_roundtrip': True, 'negative_results': negatives,
          'scope': 'constructed test-only interventions, not model robustness measurements',
          'model_forward': 0, 'autograd': 0, 'updates': 0}
(D/'pair-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({k:v for k,v in result.items() if k!='negative_results'}))
