"""Probe the local chat format and slicing with controlled IDs. No custom model imports."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform

os.environ.update(USE_TORCH='1', USE_TF='0', USE_FLAX='0', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                  HF_HUB_DISABLE_TELEMETRY='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', TOKENIZERS_PARALLELISM='false')
import torch
import tempfile
import sentencepiece
import tokenizers
import transformers as tr

HERE = Path('.references/self-minicpm-20261214')
DATA = Path('.references/datawhalechina/self-llm/dataset/huanhuan.json')
INPUTS = {
    'config.json': '91d06cde9d85575f32b03e80aeb8e3c1806bfee36b8df5179b5a39adefebface',
    'generation_config.json': 'a022aa21060c3e0106edf2c9580e5d1878fa3ab01ad1fbe69a277cc847169e20',
    'modeling_minicpm.py': '22fb30892396f9ca74c5d924f7b04be56660363402c64dfa72c5eaf93eb14dda',
    'special_tokens_map.json': '6fa06efa2785e450051989a6f8fb4416b10149ded485ddd3f127a40734f5cfd0',
    'tokenizer_config.json': '9c87efade54e9b26d3374a42f294d266722cbf9e97c748a12183d8317da074c9',
    'tokenizer.model': 'c9aafcd7da1f5611dab6be545db74d5552a2ccc9c2a12c72ea7be63aac4a25d7',
    'tokenizer.json': '42f73d01995bd71c88647b13ac696b36d84d5126d0c7cbaef6f8d872d5c97dff',
    'configuration_minicpm.py': 'eca7460ace9a195a69ed9955e065bc3d6a6bf801bb15c1ed0a4c1356ad0fd590',
    'data': '1bbe8b09857274adc58186919622554df7f71dcee8655537f6a8b80993d6e6f3',
}


class Force(tr.LogitsProcessor):
    def __init__(self, prefix, plan):
        self.prefix, self.plan = prefix, plan

    def __call__(self, input_ids, scores):
        scores.fill_(-torch.inf)
        scores[:, self.plan[input_ids.shape[1]-self.prefix]] = 0
        return scores


def stop_cases(tok):
    question = [dict(role='user',content='请答四个字')]
    text = tok.apply_chat_template(question, tokenize=False, add_generation_prompt=False)
    assert text == '<用户>请答四个字<AI>'
    ids = tok(text, return_tensors='pt').input_ids
    size = ids.shape[1]
    assert ids[0,0] == 1
    plan = tok.encode('春夏秋冬',add_special_tokens=False)
    assert len(plan) > 1
    conf = tr.LlamaConfig(vocab_size=122753, hidden_size=16, intermediate_size=32, num_hidden_layers=1,
                          num_attention_heads=2, num_key_value_heads=2, bos_token_id=1, eos_token_id=2,
                          pad_token_id=2, max_position_embeddings=64)
    torch.manual_seed(29)
    model = tr.LlamaForCausalLM(conf).cpu().eval()
    cases = {}
    for k,limit in [('eos',size+len(plan)+2), ('cap',size+len(plan)), ('one',size+1)]:
        out = model.generate(ids,attention_mask=torch.ones_like(ids),max_length=limit,do_sample=False,
                             logits_processor=[Force(size,plan+[2])])[0].tolist()
        rest = out[size:]
        kept = rest[:-1] if rest[-1] == 2 else rest
        cases[k] = dict(cap=limit, generated=rest, sliced=tok.decode(out[size:-1]), checked=tok.decode(kept))
    assert cases['eos']['sliced'] == cases['cap']['checked'] == '春夏秋冬'
    assert cases['cap']['sliced'] != cases['cap']['checked'] and cases['one']['sliced'] == ''
    prompt = ids[0,1:].tolist()
    joint = tok.encode(text+'春夏秋冬',add_special_tokens=False)
    return dict(prefix=ids[0].tolist(), plan=plan, cases=cases, joint=joint,
                join_text=tok.decode(joint), split_text=tok.decode(prompt+plan))


def dataset(tok, rows):
    tok.pad_token = tok.eos_token
    prompts = ['<用户>'+r['instruction']+r['input']+'<AI>' for r in rows]
    answers = [r['output'] for r in rows]

    def batch(texts):
        return tok(texts, add_special_tokens=False, verbose=False).input_ids

    p, a = batch(prompts), batch(answers)
    joined = batch([x+y for x,y in zip(prompts,answers)])
    lengths = [len(x)+len(y)+1 for x,y in zip(p,a)]
    ids = [x+y+[tok.pad_token_id] for x,y in zip(p,a)]
    differences = [len(x)+len(y)-len(z) for x,y,z in zip(p,a,joined)]
    return dict(rows=len(rows), max_length=max(lengths), over512=sum(n>512 for n in lengths),
                split_extra={str(k):differences.count(k) for k in sorted(set(differences))},
                answer_first_space=sum(y[:1]==[95320] for y in a),
                answer_starts_marker=sum(tok.convert_ids_to_tokens(y[0]).startswith('▁') for y in a if y),
                split_diff=sum(x+y != z for x,y,z in zip(p,a,joined)),
                prompt_bos=sum(x[0]==tok.bos_token_id for x in p),
                targets=sum(len(y)+1 for y in a), eos=tok.eos_token_id,
                all_ids_sha256=sha256(json.dumps(ids,separators=(',',':')).encode()).hexdigest())


def main():
    torch.set_num_threads(1)
    report = dict(script=sha256(Path(__file__).read_bytes()).hexdigest(), inputs=INPUTS, torch=torch.__version__,
                  transformers=tr.__version__, python=platform.python_version(), tokenizers=tokenizers.__version__,
                  sentencepiece=sentencepiece.__version__)
    with tempfile.TemporaryDirectory() as folder:
        for name,h in INPUTS.items():
            data = (DATA if name == 'data' else HERE/name).read_bytes()
            assert sha256(data).hexdigest() == h
            if name.startswith('tokenizer') or name == 'special_tokens_map.json':
                (Path(folder)/name).write_bytes(data)
        report['auto_default'] = type(tr.AutoTokenizer.from_pretrained(folder, local_files_only=True,
                                                                      trust_remote_code=False)).__name__
        for name, cls in [('slow',tr.LlamaTokenizer),('fast',tr.LlamaTokenizerFast)]:
            tok = cls.from_pretrained(folder, local_files_only=True)
            result = dict(test=stop_cases(tok), data=dataset(tok,json.loads(DATA.read_bytes())))
            print(name,result)
            report[name] = result
    (HERE/'cpu.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())


if __name__ == '__main__':
    main()
