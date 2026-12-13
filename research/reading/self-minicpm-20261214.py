"""Verify MiniCPM examples, parameter budgets and two tokenizer paths."""
import json
from pathlib import Path
from decimal import Decimal
import ast
import re

from systems_media_evidence import COOKBOOK, Corpus, D, MAN, ROOT, digest, read

STEM = Path(__file__).stem
SELF = 'datawhalechina/self-llm'
PREVIOUS = COOKBOOK + ['self-atom-bge-20261213.jsonl', 'self-chat-outputs-20261213.jsonl',
                       'self-chatglm-20261214.jsonl', 'self-deepseek-pairs-20261214.jsonl',
                       'self-v4-flash-20261214.jsonl', 'self-deepseek-ernie-20261214.jsonl',
                       'self-glm-vision-20261214-video.jsonl', 'self-glm-vision-20261214.jsonl',
                       'self-glm-throughput-20261214.jsonl', 'self-glm52-20261214.jsonl',
                       'self-gemma-masks-20261214.jsonl', 'self-gemma34-20261214.jsonl',
                       'self-hunyuan-a13b-20261214.jsonl', 'self-hunyuan3d-20261214-gif.jsonl',
                       'self-hunyuan3d-20261214.jsonl', 'self-internlm-20261214.jsonl',
                       'self-chat-history-20261214.jsonl', 'self-llama3-20261214.jsonl',
                       'self-minicpmo-20261214-video.jsonl', 'self-minicpmo-20261214.jsonl',
                       'self-minicpmo-lora-20261214.jsonl']



HERE = ROOT/'.references'/STEM
MODEL = 'OpenBMB/MiniCPM-2B-sft-fp32'


def check_docs(c, dataset_hash):
    docs = {Path(p).name:c.document(repo,p).decode('utf-8-sig') for repo,p in c.documents
            if repo == SELF and p.startswith('models/MiniCPM/') and p.endswith(('.sh','.py','.json','.md'))}
    assert len(docs) == 8
    assert digest(c.document(SELF,'dataset/huanhuan.json')) == dataset_hash
    api, = [v for k,v in docs.items() if 'FastApi' in k]
    assert all(MODEL in v for k,v in docs.items() if k.endswith('.md'))
    script = ast.parse('\n'.join(api.splitlines()[50:111]))
    method, = [f for f in script.body if isinstance(f, ast.AsyncFunctionDef) and f.name == 'create_item']
    calls = [n for n in ast.walk(method) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)]
    query, = [n for n in calls if n.func.attr == 'get']
    chat, = [n for n in calls if n.func.attr == 'chat']
    assert ast.unparse(query) == "json_post_list.get('prompt')"
    assert [ast.unparse(a) for a in chat.args] == ['tokenizer','prompt']
    params = {x.arg:ast.literal_eval(x.value) for x in chat.keywords}
    assert params == dict(temperature=.5,top_p=.8,repetition_penalty=1.02)
    assert 'max_length' not in ast.unparse(method) and '"max_length":512' in api
    train = docs['train.py']
    node = ast.parse(train)
    calls = [n for n in ast.walk(node) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)]
    assert not any(x.func.id == 'get_peft_model' for x in calls)
    lora, = [n for n in calls if n.func.id == 'LoraConfig']
    targets, = [ast.literal_eval(k.value) for k in lora.keywords if k.arg == 'target_modules']
    assert targets == ['q_proj','v_proj'] and '# model = get_peft_model' in train
    assert 'use_fast=False' in train and 'tokenizer.pad_token_id = tokenizer.eos_token_id' in train
    assert './OpenBMB/miniCPM-bf32' in train and '--model_path' not in docs['train.sh']
    assert json.loads(docs['ds_config.json'])['zero_optimization']['stage'] == 2
    assert any('["q_proj", "k_proj", "v_proj", "o_proj"]' in d for d in docs.values())
    return dict(read_key='prompt', forwarded=params, train_targets=targets, default_lora_call=False)


def budget():
    cfg = read(HERE/'config.json')
    code = (HERE/'configuration_minicpm.py').read_text('utf8')
    model = (HERE/'modeling_minicpm.py').read_text('utf8')
    assert 'tie_word_embeddings' not in cfg and 'tie_word_embeddings=True,' in code and 'attention_bias=False' in code
    assert '_tied_weights_keys = ["lm_head.weight"]' in model
    assert 'shift_labels = labels[..., 1:]' in model and 'max_length: int = 4096' in model
    assert 'outputs.tolist()[0][len(inputs["input_ids"][0]):-1]' in model
    h, v, d, m = [cfg[k] for k in ('hidden_size','vocab_size','num_hidden_layers','intermediate_size')]
    assert cfg['num_attention_heads'] == cfg['num_key_value_heads'] == 36
    core = d*h*(4*h+3*m+2)+h
    tied = v*h
    lora = 2*8*(2*h)*d
    assert (core,tied,lora) == (2442057984,282822912,2949120)
    return dict(non_embedding=core, embedding=tied, if_tied=core+tied, fp32_bytes=4*(core+tied),
                rank8_qv=lora, rank8_qkvo=2*lora)


def main():
    trace = read(HERE/'cpu.json')
    assert trace['script'] == digest((D/(STEM+'-cpu.py')).read_bytes())
    assert trace['auto_default'] == 'LlamaTokenizerFast'
    assert trace['transformers'] == '4.44.2' and trace['sentencepiece'] == '0.2.0'
    for k in ['slow','fast']:
        data, test = trace[k]['data'], trace[k]['test']
        assert data['rows'] == 3729 and data['max_length'] == 223
        assert data['prompt_bos'] == data['over512'] == 0
        assert test['prefix'][0] == 1 and len(test['prefix']) == 11
        assert test['cases']['eos']['sliced'] == test['cases']['cap']['checked'] == '春夏秋冬'
        assert test['cases']['cap']['sliced'] == '春夏' and test['cases']['one']['sliced'] == ''
    assert trace['slow']['data']['split_diff'] == 0
    assert trace['fast']['data']['split_diff'] == trace['fast']['data']['answer_starts_marker'] == 3729
    assert trace['fast']['data']['split_extra'] == {'0':1301,'1':2428}
    assert trace['fast']['data']['targets']-trace['slow']['data']['targets'] == 2428
    assert trace['fast']['test']['split_text'] == '<用户>请答四个字<AI> 春夏秋冬'
    tree = {r['Path']:r for r in read(HERE/'tree.json')['Data']['Files']}
    files = {}
    for name,pin in trace['inputs'].items():
        if name == 'data':
            continue
        row = tree[name]
        raw = (HERE/name).read_bytes()
        assert pin == digest(raw) == row['Sha256'] and len(raw) == row['Size']
        files[name] = dict(url='https://modelscope.cn/models/'+MODEL+'/resolve/'+row['Revision']+'/'+name,
                           bytes=len(raw), sha256=pin)
    c = Corpus()
    docs = check_docs(c, trace['inputs']['data'])
    report = c.review(STEM+'.jsonl', PREVIOUS)
    assert len(report['images']) == 6 and len(report['sources']) == 9
    assert report['progress']['paths'] == 638 and report['progress']['outside'] == 1468
    assert Decimal('1864.8')-Decimal('1532.7') == Decimal('332.1') and 1864-1545 == 319
    report.update(script=digest(Path(__file__).read_bytes()), files=files, cpu=trace,
                  cpu_sha256=digest((HERE/'cpu.json').read_bytes()), code=docs, parameters=budget(),
                  listed_bytes_only=tree['pytorch_model.bin']['Size'])
    (MAN/(STEM+'.json')).write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())
    print(report['parameters'],report['progress']['by_repository'][SELF])


if __name__ == '__main__':
    main()
