"""Reproduce only deterministic formatting, encoding, slicing and parser behavior."""
import hashlib
import json
import os
from pathlib import Path
import platform
import re

os.environ.update(USE_TORCH='0', USE_TF='0', USE_FLAX='0', TRANSFORMERS_OFFLINE='1',
                  HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1')
import jinja2
import tokenizers
import transformers
from transformers import AutoTokenizer

HERE = Path(__file__).resolve().parents[2]/'.references/r1-template-check-20261214'
FILES = {
    'tokenizer_config.json': '8ac8c85fb242563c2260baec0909debd69d718af6a0b3d90e6cab62b4d341cd5',
    'tokenizer.json': '88145e3c3249adc2546ede277e9819d6e405e19072456e4b521cbc724bd60773',
}
FLAGS = dict(local_files_only=True, trust_remote_code=False)
OPEN, CLOSE = '<think>', '</think>'
SPLIT = re.compile(r'<think>(.*?)</think>(.*)', re.DOTALL)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def encode(t, user):
    messages = [dict(role='user', content=user)]
    rendered = t.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    direct = t.apply_chat_template(messages, tokenize=True, add_generation_prompt=True)
    via_text = t([rendered]).input_ids[0]
    explicit = t([rendered], add_special_tokens=False).input_ids[0]
    assert direct == explicit and via_text == [151646] + direct
    assert direct[:2] == [151646, 151644] and direct[-3:] == [151645, 151648, 198]
    return dict(direct=direct, default_reencode=via_text, without_extra_specials=explicit)


def boundaries(t, prefix):
    # No model, just placeholder segments A and B. Keep the EOS to test decoding.
    trials = {}
    for name, text, match, pieces in [
        ('close_only', 'A</think>\nB', False, 2),
        ('pair', '<think>A</think>\nB', True, 2),
        ('no_close', '<think>A', False, 1),
        ('two_closes', 'A</think></think>B', False, 3),
        ('none', 'B', False, 1),
    ]:
        sequence = prefix + t.encode(text, add_special_tokens=False) + [t.eos_token_id]
        tail = sequence[len(prefix):]
        decoded, = t.batch_decode([tail], skip_special_tokens=True)
        assert decoded == text
        hit = SPLIT.search(decoded)
        assert bool(hit) == match and len(decoded.split(CLOSE)) == pieces
        answer = hit.group(2).strip() if hit else decoded.strip()
        if name == 'close_only':
            assert tail == [32, 151649, 198, 33, 151643] and answer != 'B'
        try:
            if CLOSE in decoded:
                _, right = decoded.split(CLOSE)
            else:
                right = decoded
        except ValueError:
            right = None
        assert (right is None) == (pieces > 2)
        trials[name] = dict(continuation_with_eos=tail, regex_hit=match, regex_field_equals_B=answer == 'B',
                            parts=pieces, unpack_error=right is None)
    return trials


def main():
    if not __debug__:
        raise RuntimeError('Enable assertions')
    versions = dict(transformers=transformers.__version__, tokenizers=tokenizers.__version__,
                    jinja2=jinja2.__version__)
    assert tuple(versions.values()) == ('4.48.2', '0.21.0', '3.1.6')
    for name, expected in FILES.items():
        assert sha(HERE/name) == expected
    t = AutoTokenizer.from_pretrained(HERE, **FLAGS)
    other = AutoTokenizer.from_pretrained(HERE, use_fast=False, **FLAGS)
    assert type(t) == type(other) and type(t).__name__ == 'LlamaTokenizerFast'
    assert (t.bos_token_id, t.eos_token_id) == (151646, 151643)
    assert len(t) == 151665 and set(t.all_special_ids) == {151643, 151646}
    stops = {}
    for i, cp in zip([151329, 151336, 151338], [0x1D543, 0x1D590, 0x1D59D], strict=True):
        assert t.decode([i], skip_special_tokens=True) == chr(cp)
        assert t.encode(chr(cp), add_special_tokens=False) == [i]
        stops[str(i)] = f'U+{cp:04X}'
    probes = ['1+2=?', '什么是深度学习？', '什么是深度学习？'+OPEN+'\n']
    cases = [encode(t, x) for x in probes]
    assert cases == [encode(other, x) for x in probes]
    assert [len(c['direct']) for c in cases] == [9, 9, 11]
    assert cases[2]['direct'].count(151648) == 2
    result = dict(files=FILES, script=sha(Path(__file__)), versions=versions, python=platform.python_version(),
                  tokenizer_class=type(t).__name__, same_with_use_fast_false=True, vocab=len(t),
                  bos=t.bos_token_id, eos=t.eos_token_id, manual_stops=stops, probes=probes,
                  cases=cases, tests=boundaries(t, cases[0]['default_reencode']),
                  model_loaded=False, remote_code=False)
    (HERE/'checks.json').write_bytes((json.dumps(result, ensure_ascii=False, indent=2)+'\n').encode())
    print(versions, len(cases), len(result['tests']), stops)


if __name__ == '__main__':
    main()
