"""Check LoRA call sites, frozen model metadata, figures and the tiny checkpoint round trip."""
import json
from pathlib import Path
import warnings
import ast
import re

from systems_media_evidence import COOKBOOK, Corpus, D, MAN, ROOT, digest, read, verified, anchors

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
                       'self-minicpmo-20261214-video.jsonl', 'self-minicpmo-20261214.jsonl']



HERE = ROOT/'.references'/STEM
MODEL = 'OpenBMB/MiniCPM-o-2_6'


def sources(c, pattern):
    docs = {Path(p).name:(p,c.document(repo,p)) for repo,p in c.documents
            if repo == SELF and p.startswith('models/MiniCPM-o/04') and p.endswith(('.md','.py'))}
    assert len(docs) == 7
    path, raw = next(value for key,value in docs.items() if key.endswith('.md'))
    article = raw.decode('utf-8-sig')
    py = {k:b.decode('utf-8-sig') for k,(p,b) in docs.items() if k.endswith('.py')}
    train = py['train.py']
    assert train.strip() in article and '0.05' in article and '2个epoch' in article
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', SyntaxWarning)
        syntax = ast.parse(train)
    consts = {n.target.id:ast.literal_eval(n.value) for n in syntax.body if isinstance(n, ast.AnnAssign)
              and isinstance(n.value, ast.Constant)}
    for key,value in dict(tune_vision=True,tune_llm=False,use_lora=True,max_steps=1000,llm_type='qwen',
                          lora_rank=64,lora_alpha=16,lora_dropout=.1).items():
        assert consts[key] == value

    def kwargs(name):
        call, = [n for n in ast.walk(syntax) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)
                 and n.func.id == name]
        return {k.arg:k.value for k in call.keywords}

    config = kwargs('LoraConfig')
    assert set(config) == {'r','lora_alpha','lora_dropout','target_modules'}
    assert ast.literal_eval(config['target_modules']) == pattern
    args = kwargs('TrainingArguments')
    assert ast.unparse(args['max_steps']) == 'max_steps'
    assert all(ast.literal_eval(args[k]) == 1 for k in ('per_device_train_batch_size','gradient_accumulation_steps'))
    for token in ("modules_to_save = ['embed_tokens','resampler']", "modules_to_save.append('vpm')",
                  'get_peft_model(model, lora_config)', 'model.enable_input_require_grads()', 'eval_dataset=None',
                  'caption=answer', 'revision="master"'):
        assert token in train
    assert 'MAX_DATA_NUMBER = 1000' in py['data2csv.py'] and '{i}.jpg' in py['data2csv.py']
    assert 'conversations[:-4]' in py['csv2json.py'] and 'conversations[-4:]' in py['csv2json.py']
    assert '/0.jpg' in py['inference.py'] and '/998.jpg' in article
    assert 'target[i - 1] = ids[i]' in py['minicpm_datasets.py']
    assert 'context[st: end_idx + 1] = 0' in py['minicpm_datasets.py']
    assert 'target[i - 1] = tokenizer.eos_id' in py['minicpm_datasets.py']
    assert 'loss_fct(logits, labels)' in py['trainer.py'] and 'self.model.save_pretrained(' in py['trainer.py']
    earlier = []
    for i in [545,546]:
        r = c.media[i]
        a, = anchors(raw,path,r['path'])
        assert r['reading_status'] == 'full_text_read'
        earlier.append(dict(row=i, path=r['path'], sha256=digest(verified(r)), location=a))
    assert [e['location']['line'] for e in earlier] == [513,542]
    lines = article.splitlines()
    assert r'\mathcal{L}_{YM}' in lines[520] and r'F^\mu_{\mu\nu}F^a_{\mu\nu}' in lines[520]
    assert r'\bar{\Phi' in lines[534] and 'YM' not in lines[534]
    return dict(earlier=earlier, keywords=sorted(config), settings=consts,
                assumed_train_ids=[0,995], assumed_holdout=list(range(996,1000)),
                full_two_pass_steps=2*996, snippet_lines=[521,535])


def inputs(cpu):
    files = {r['Path']:r for r in read(ROOT/'.references/self-minicpmo-20261214/tree.json')['Data']['Files']}
    result = {}
    for name,pin in cpu['inputs'].items():
        info = files[name]
        raw = (HERE/name).read_bytes()
        assert digest(raw) == info['Sha256'] == pin and len(raw) == info['Size']
        result[name] = dict(bytes=len(raw), sha256=pin, url='https://modelscope.cn/models/'+MODEL+
                            '/resolve/'+info['Revision']+'/'+name)
    cfg = read(HERE/'config.json')
    h, d = cfg['hidden_size'], cfg['num_hidden_layers']
    kv = h//cfg['num_attention_heads']*cfg['num_key_value_heads']
    assert (h,d,kv) == (3584,28,512)
    keys = read(HERE/'model.safetensors.index.json')['weight_map']
    selected = {k for k in keys if k.endswith('.weight') and re.fullmatch(cpu['pattern'],k[:-7])}
    assert selected == {f'llm.model.layers.{i}.self_attn.{s}_proj.weight' for i in range(d) for s in 'qkvo'}
    assert len(selected) == cpu['matched'] == 112
    assert 64*d*(4*h+2*(h+kv)) == 40370176
    tok = (HERE/'tokenization_minicpmo_fast.py').read_text('utf-8-sig')
    assert 'return self.eos_token_id' in tok and 'def eot_id' not in tok
    return result


def verify_results(cpu):
    assert cpu['script'] == digest((D/(STEM+'-cpu.py')).read_bytes())
    assert (cpu['peft'],cpu['transformers'],cpu['accelerate']) == ('0.12.0','4.44.2','1.0.1')
    assert cpu['boundary']['pre_shifted'] == [[31,198],[32,87],[33,10],[34,16],[35,151645],[36,151645]]
    a, b, c, d, e = cpu['cases']
    assert a['active'] == b['active'] == {'lora_A':8,'lora_B':8}
    assert 'vpm' in b['before'] and 'vpm' not in a['before']
    assert a['keys'] == b['keys'] == e['keys'] and a['steps'] == b['steps']
    assert [q['trainable'] for q in cpu['cases']] == [14336,14336,15248,15312,14400]
    assert [len(q['keys']) for q in cpu['cases']] == [16,16,19,21,16]
    assert [q['changed'].get('vpm',0) for q in cpu['cases']] == [0,0,0,2,2]
    assert [q['saved'].get('vpm',0) for q in cpu['cases']] == [0,0,0,2,0]
    assert d['steps'][1]['nonzero']['lora_A'] == 8 and d['steps'][1]['changed']['lora_A'] == 5
    assert all(q['max_error'] == 0 for q in [a,b,c,d])
    assert e['max_error'] > 0 and e['after_vpm_restore'] == 0


def main():
    c = Corpus()
    cpu = read(HERE/'result.json')
    verify_results(cpu)
    source = sources(c,cpu['pattern'])
    files = inputs(cpu)
    report = c.review(STEM+'.jsonl', PREVIOUS)
    assert len(report['images']) == 11 and len(report['sources']) == 10
    assert sum(len(k['refs']) for t in report['images'] for k in t['locations']) == 14
    assert report['progress']['paths'] == 632 and report['progress']['outside'] == 1474
    report.update(script=digest(Path(__file__).read_bytes()), source=source, files=files, cpu=cpu,
                  cpu_sha256=digest((HERE/'result.json').read_bytes()))
    (MAN/(STEM+'.json')).write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())
    print(report['cpu_sha256'], report['progress']['by_repository'][SELF])


if __name__ == '__main__':
    main()
