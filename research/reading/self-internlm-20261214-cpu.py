"""Exercise only the hash-locked, reviewed slow tokenizer on CPU, offline."""
from hashlib import sha256
from importlib import util
import ast
import json
import os
from pathlib import Path
import platform

os.environ.update(USE_TORCH='0', USE_TF='0', USE_FLAX='0', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                  HF_HUB_DISABLE_TELEMETRY='1', TOKENIZERS_PARALLELISM='false')
import sentencepiece
import transformers

DATA = Path('.references/datawhalechina/self-llm')
OLD = Path('.references/self-historical-20261213/84c3486aeee22cd6585c21771924cd538a081295/datawhalechina/self-llm')
HERE = Path('.references/self-internlm-20261214')
PINS = {
    'tokenization_internlm3.py': 'e168823f9316389913a4e9562a28b46ba08994bd6fc34f9942359d14ec7b5513',
    'tokenizer.model': 'bcacff3229854f5103ee7a85473a30ca9a8b3a68f3aae9b7479574b23ac2256b',
    'tokenizer_config.json': '5700c8c5bc4dc5892b89b5c5bb7e7194c1683e1ee7124dc6d64d37116404c1a9',
    'special_tokens_map.json': '5614da48c591d1329e8e624f3947038b1d8aae7617ad727ef3009642391b3c17',
    'config.json': 'e1d88b33517b569d39ccb6730548f6eea9adb5dac892d5db74b78f670c0a7471',
}


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def tokenizer():
    for filename, expected in PINS.items():
        if digest(HERE/filename) != expected:
            raise ValueError(f'Unexpected tokenizer file: {filename}')
    assert not (HERE/'tokenizer.json').exists()
    path = HERE/'tokenization_internlm3.py'
    # Load only the exact reviewed source bytes. No AutoModel, custom model code or auto_map dispatch.
    spec = util.spec_from_file_location('reviewed_internlm3', path)
    module = util.module_from_spec(spec)
    source = path.read_bytes()
    assert sha256(source).hexdigest() == PINS[path.name]
    exec(compile(source, str(path), 'exec'), module.__dict__)
    return module.InternLM3Tokenizer.from_pretrained(str(HERE), local_files_only=True)


def output(c):
    return ''.join(''.join(o.get('text', [])) for o in c['outputs']).removesuffix('\n')


def probe(t, history):
    prompt = t.apply_chat_template(history, tokenize=False, add_generation_prompt=True)
    once = t.apply_chat_template(history, tokenize=True, add_generation_prompt=True)
    default = t([prompt])['input_ids'][0]
    plain = t([prompt], add_special_tokens=False)['input_ids'][0]
    assert once == plain and once[:2] == [1, 128132] and default == [1]+once
    return dict(messages=history, direct=once, default_second_pass=default, no_extra_tokens=plain)


def main():
    if not __debug__:
        raise RuntimeError('Enable assertions')
    tok = tokenizer()
    assert (tok.bos_token_id, tok.eos_token_id, tok.pad_token_id) == (1, 2, 2)
    assert tok.convert_tokens_to_ids('<|im_end|>') == 128131
    samples = [probe(tok, msgs) for msgs in [
        [{'role': 'user', 'content': '蓝色。'}],
        [{'role': 'system', 'content': '回答颜色。'}, {'role': 'user', 'content': '树叶通常是什么颜色？'}],
        [{'role': 'user', 'content': '第一行\n第二行'}, {'role': 'assistant', 'content': '共两行。'},
         {'role': 'user', 'content': '现在有几行？'}]]]
    sample = OLD/'dataset/huanhuan.json'
    rows = json.loads(sample.read_bytes())
    assert len(rows) == 3729
    notebook, = (DATA/'models/InternLM3').glob('04-*.ipynb')
    cells = json.loads(notebook.read_bytes())['cells']
    tok.pad_token_id = tok.eos_token_id = 128131
    contents = lambda i: ''.join(cells[i]['source'])
    messages = ast.literal_eval(ast.parse(contents(6)).body[0].value)
    assert tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True) == output(cells[6])
    instruction = ast.literal_eval(ast.parse(contents(7)).body[0].value)
    assert tok.pad_token_id == tok.eos_token_id == 128131
    lengths, valid_lengths, matches, end_counts = [], [], 0, 0
    for i, row in enumerate(rows):
        question, answer = row['instruction']+row['input'], row['output']
        prompt = f'<s><|im_start|>system\n{instruction}<|im_end|>\n<|im_start|>user\n{question}<|im_end|>\n<|im_start|>assistant\n'
        prefix = tok.encode(prompt, add_special_tokens=False)
        reply = tok.encode(answer, add_special_tokens=False)
        tokens = prefix + reply + [tok.pad_token_id]
        lengths.append(len(tokens))
        valid = ([-100]*len(prefix) + reply + [tok.pad_token_id])[:384]
        targets = [x for x in valid[1:] if x != -100]
        valid_lengths.append(len(targets))
        end_counts += bool(targets) and targets[-1] == 128131
        rendered = tok.apply_chat_template([{'role':'system', 'content':instruction},
                                            {'role':'user', 'content':question},
                                            {'role':'assistant', 'content':answer}],
                                           tokenize=True, add_generation_prompt=False)
        assert rendered[-1:] == tok.encode('\n', add_special_tokens=False)
        matches += rendered[:-1] == tokens
        if i == 1:
            assert tok.decode(tokens[:384]) == output(cells[9])
            assert tok.decode(targets) == output(cells[10])
    result = dict(script=digest(Path(__file__)), tokenizer_files=PINS, old=digest(sample), notebook=digest(notebook),
                  versions=dict(python=platform.python_version(), transformers=transformers.__version__,
                                sentencepiece=sentencepiece.__version__), examples=samples, rows=len(rows),
                  raw_lengths=[min(lengths), max(lengths)], valid_targets=[min(valid_lengths), max(valid_lengths)],
                  over_limit=sum(n>384 for n in lengths), retained_end=end_counts, same_before_trailing_lf=matches,
                  lf=rendered[-1], matched_output_cells=[6, 9, 10], model_loaded=False)
    (HERE/'ids.json').write_bytes((json.dumps(result, ensure_ascii=False, indent=2)+'\n').encode())
    print({k:v for k,v in result.items() if k not in ['examples','tokenizer_files']})
    print(samples[0])


if __name__ == '__main__':
    main()
