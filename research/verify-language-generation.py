"""Independent Decimal replay of Lab23 report and actual installed causal-loss boundary."""
from decimal import Decimal as D, getcontext
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

import torch
import transformers
from transformers.loss.loss_utils import ForCausalLMLoss

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT/'labs/23-language-generation/validation/default/report.json'
PROGRAM = ROOT/'labs/23-language-generation/language_generation.py'
getcontext().prec = 60
NAMES = ['我','学','用','AI','。','你','<EOS>']


def reference_row(prefix):
    last = prefix[-1]
    if last == '<BOS>': numbers = [65,2,2,5,1,20,5]
    elif last in ['我','你']: numbers = [1,60,25,5,1,1,7]
    elif last in ['学','用']: numbers = [3,3,2,75,5,2,10]
    elif last == '。': numbers = [2,1,1,2,1,3,90]
    elif last == 'AI':
        probability = F(9,10) if '我' in prefix[-3:] else F(2,5)
        base = [2,4,2,10,72,2,8]
        return [probability if i == 4 else F(x,28)*(1-probability) for i,x in enumerate(base)]
    else: raise AssertionError(prefix)
    return [F(x,100) for x in numbers]


def decimal(value):
    return D(value.numerator)/D(value.denominator)


def close(actual, expected):
    assert abs(D(str(actual))-expected) < D('1e-12'), (actual, str(expected))


report = json.loads(REPORT.read_text(encoding='utf-8'))
assert report['reproduction']['script_sha256'] == hashlib.sha256(PROGRAM.read_bytes()).hexdigest()
steps = 0
for sample in report['sampling'].values():
    prefix = ['<BOS>', *sample['prompt']]
    ids = []
    for row in sample['trace']:
        steps += 1
        assert prefix == row['prefix']
        p = [decimal(x) for x in reference_row(prefix)]
        for actual, expected in zip(row['probabilities']['raw'],p): close(actual,expected)
        if sample['greedy']:
            selected = max(range(len(p)), key=lambda i:p[i])
        else:
            q = [x ** (D(1)/D(str(sample['temperature']))) for x in p]
            q = [x/sum(q) for x in q]
            k = sample['top_k']
            if k:
                threshold = sorted(q, reverse=True)[min(k,len(q))-1]
                q = [x if x >= threshold else D(0) for x in q]
                q = [x/sum(q) for x in q]
            cutoff = D(str(sample['top_p']))
            if cutoff < 1:
                indices = sorted(range(len(q)), key=lambda i:(-q[i],i))
                cumulative = D(0); kept = []
                for i in indices:
                    cumulative += q[i]; kept.append(i)
                    if cumulative >= cutoff: break
                q = [x if i in kept else D(0) for i,x in enumerate(q)]
                q = [x/sum(q) for x in q]
            for actual, expected in zip(row['probabilities']['final'],q): close(actual,expected)
            draw = D(str(row['uniform_draw']))
            cumulative = D(0)
            for i,x in enumerate(q):
                cumulative += x
                if draw < cumulative: selected = i; break
        assert selected == row['selected_id']
        assert NAMES[selected] == row['selected_token']
        ids.append(selected); prefix.append(NAMES[selected])
    assert ids == sample['generated_ids']
    assert sample['stop_reason'] == ('eos' if ids and ids[-1] == 6 else 'max_new_tokens')

window_count = 0
for name, result in {**report['windows'],'no_bos':report['no_bos'],'with_eos':report['with_eos']}.items():
    total = D(0)
    for row in result['rows']:
        probability = reference_row(row['context'])[NAMES.index(row['target'])]
        expected = -decimal(probability).ln()
        close(row['nll'],expected); total += expected
    count = len(result['rows'])
    assert result['stats']['valid_tokens'] == count
    close(result['stats']['nll_sum'],total)
    close(result['stats']['perplexity'],(total/count).exp())
    window_count += 1

# Use the installed fixed-version implementation, with no pretrained weights or network.
assert transformers.__version__ == '4.57.6'
labels = torch.tensor([[0,1,2,3],[-100,-100,2,3]])
logits = torch.arange(32,dtype=torch.float32).reshape(2,4,4)/10
loss = ForCausalLMLoss(logits,labels,vocab_size=4)
expected_nlls = []
for batch in range(2):
    for position in range(3):
        target = labels[batch,position+1].item()
        if target == -100: continue
        scores = [D(str(x)) for x in logits[batch,position].tolist()]
        expected_nlls.append(sum(x.exp() for x in scores).ln()-scores[target])
assert len(expected_nlls) == 5
assert abs(D(str(loss.item()))-sum(expected_nlls)/5) < D('2e-7')
original_valid = (labels != -100).sum().item()
assert original_valid-2 == 4 != len(expected_nlls)
record = {'sampling_steps_replayed':steps,'window_protocols':window_count,
          'method':'60-digit Decimal using independently transcribed rational conditional table',
          'actual_causal_loss':{'transformers':transformers.__version__,'torch':torch.__version__,
              'valid_shifted_targets':5,'incorrect_original_count_minus_batch':4,
              'loss':loss.item(),'decimal_expected':str(sum(expected_nlls)/5)},
          'report_sha256':hashlib.sha256(REPORT.read_bytes()).hexdigest(),
          'program_sha256':hashlib.sha256(PROGRAM.read_bytes()).hexdigest(),
          'limits':'No pretrained model, training, or language benchmark.'}
(ROOT/'research/reading/language-generation-root-validation.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(record,ensure_ascii=False))
