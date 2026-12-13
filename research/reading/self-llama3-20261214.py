"""Bind the frozen illustrations, notebook outputs, model metadata and offline CPU traces."""
import json
from pathlib import Path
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
                       'self-chat-history-20261214.jsonl']



HERE = ROOT/'.references'/STEM
MODELS = ['LLM-Research/Meta-Llama-3-8B-Instruct', 'LLM-Research/Meta-Llama-3.1-8B-Instruct']
BOS, EOT = 128000, 128009


def notebook(raw, index, cases):
    cells = json.loads(raw)['cells']

    def source(i):
        return ''.join(cells[i]['source'])

    def output(i):
        return ''.join(''.join(o.get('text', o.get('data', {}).get('text/plain', [])))
                       for o in cells[i]['outputs']).strip()

    for t in ('MAX_LENGTH = 384', 'add_special_tokens=False', '<|eot_id|>', '[tokenizer.pad_token_id]',
              '[-100]', 'labels[:MAX_LENGTH]'):
        assert t in source(7)
    assert 'tokenizer.pad_token = tokenizer.eos_token' in source(5)
    assert 'DataCollatorForSeq2Seq' in source(21)
    for t in ['r=8', 'q_proj', 'k_proj', 'v_proj', 'o_proj', 'up_proj', 'gate_proj', 'down_proj']:
        assert t in source(16)
    for t in ('per_device_train_batch_size=4', 'gradient_accumulation_steps=4', 'num_train_epochs=3',
              'save_steps=100', 'logging_steps=10'):
        assert t in source(20)
    assert '20,971,520' in output(18) and '8,051,232,768' in output(18)
    prompt = output(9) if index == 0 else ast.literal_eval(output(9))
    target = ast.literal_eval(output(10))
    saved = dict(input0=digest(prompt.encode()), target1=digest(target.encode()))
    matched = {}
    for key, trial in cases.items():
        if not key.startswith(str(index)):
            continue
        labels = trial['labels']
        assert labels['target1'] == saved['target1'] or key == '0'
        assert (labels['input0'] == saved['input0']) == key.startswith('0/')
        assert (labels['without_dates'] == saved['input0']) == (key != '0')
        matched[key] = {name: value == labels[name] for name, value in saved.items()}
    if index:
        assert '26 Jul 2024' in source(7) and 'Today Date' not in prompt
        assert output(6).count('<|start_header_id|>assistant') == 2
        assert cells[24]['execution_count'] == 1 and 'checkpoint-100' in source(24)
    else:
        assert '128001' in output(6)
        assert all(cells[i]['execution_count'] is None for i in [24, 26])
    html = ''.join(''.join(o.get('data', {}).get('text/html', [])) for o in cells[22]['outputs'])
    now, planned = map(int, re.search(r"<progress value='(\d+)' max='(\d+)'", html).groups())
    assert re.findall(r'<th>(.*?)</th>', html) == ['Step', 'Training Loss']
    loss = [(int(step), float(value)) for step, value in
            (re.findall('<td>(.*?)</td>', row) for row in re.findall('<tr>(.*?)</tr>', html, re.S))]
    assert [k for k,v in loss] == list(range(10, now+1, 10))
    assert planned == ((3729+3)//4)//4*3 == 699 and now == [608,113][index]
    assert 'TrainOutput' not in output(22)
    return dict(saved=saved, equality=matched, progress=[now,planned], loss_rows=len(loss), first=loss[0],
                last=loss[-1], lowest=min(loss, key=lambda x:x[1]), train_count=cells[22]['execution_count'],
                later_count=cells[24]['execution_count'])


def cpu():
    reports = {}
    for v in ('4.40.0','4.43.2'):
        path = HERE/(v+'.json')
        trace = read(path)
        assert trace['script'] == digest((D/(STEM+'-cpu.py')).read_bytes())
        assert trace['transformers'] == v and trace['torch'] == '2.4.1+cpu'
        assert trace['tokenizers'] == '0.19.1' and len(trace['cases']) == 4
        for key, case in trace['cases'].items():
            early = '/' in key
            i = int(key[0])
            assert case['encoded_eot'] == ([EOT] if early else [BOS, EOT])
            assert case['direct'] == case['retokenized'][int(not early):]
            assert case['direct'][-4:] == [128006,78191,128007,271]
            assert case['closed_has_extra_header'] == early and case['date'] == (not early and i == 1)
            short, long = [EOT], [EOT,42,BOS]
            assert case['stop_tests'] == dict(first=short if early else long, eot=short,
                                              generation_file=long if early and i == 0 else short)
            labels = case['labels']
            assert labels['max_length'] == [299,342][i] and labels['intact_pairs'] == 3729
            assert labels['last_pair'] == [EOT,case['tokenizer_eos']]
            assert labels['lost_eot_id_mask'] == (3729 if case['tokenizer_eos'] == EOT else 0)
            assert len(case['warnings']) == 10
            for name,test in case['warnings'].items():
                expected = name == 'real_right' or name.startswith('eot_2') or (
                    name.startswith('eot_1') and v == '4.40.0')
                assert test == dict(new=short, right_warning=expected)
        trace['sha256'] = digest(path.read_bytes())
        reports[v] = trace
    a, b = [r['cases'] for r in reports.values()]
    for key in a:
        assert all(a[key][k] == b[key][k] for k in a[key] if k != 'warnings')
    return reports


def dimensions(i):
    root = HERE/str(i)
    cfg = read(root/'config.json')
    index = read(root/'model.safetensors.index.json')
    h, mid, depth = cfg['hidden_size'], cfg['intermediate_size'], cfg['num_hidden_layers']
    kv = h // cfg['num_attention_heads'] * cfg['num_key_value_heads']
    assert not cfg['tie_word_embeddings'] and not cfg['attention_bias'] and not cfg.get('mlp_bias', False)
    base = h * (2*cfg['vocab_size'] + depth*(2*h + 2*kv + 3*mid + 2) + 1)
    lora = 8*depth*(4*h + 2*(h+kv) + 3*(h+mid))
    assert len(index['weight_map']) == 291 and index['metadata']['total_size'] == base*2
    assert lora == 20971520 and base+lora == 8051232768
    return dict(base=base, lora=lora, kv_bf16_bytes=2*depth*kv*2*cfg['max_position_embeddings'])


def main():
    c = Corpus()
    cpu_results = cpu()
    info = {}
    for i, model in enumerate(('LLaMA3','Llama3_1')):
        docs = {Path(p).name:c.document(repo, p) for repo,p in c.documents
                if repo == SELF and p.startswith('models/'+model+'/') and p.endswith(('.md','.ipynb'))}
        nb, = [b for name,b in docs.items() if name.endswith('.ipynb')]
        for j in (1,2,3):
            page, = [b.decode() for name,b in docs.items() if name.startswith(f'{j:02}-')]
            if i == 0:
                assert "tokenizer.encode('<|eot_id|>')[0]" in page and 'add_special_tokens=False' in page
                assert ("return prompt_str + '<|start_header_id|>assistant" in page) == (j == 3)
            else:
                assert 'tokenize=False,add_generation_prompt=True' in page and 'tokenizer([input_ids]' in page
                assert 'generate(model_inputs.input_ids,' in page
        info[model] = dict(directory=str(i), metadata=MODELS[i], dimensions=dimensions(i),
                           notebook=notebook(nb, i, cpu_results['4.43.2']['cases']))
    report = c.review(STEM+'.jsonl', PREVIOUS)
    assert len(report['images']) == 24 and len(report['sources']) == 16
    assert sum(len(k['refs']) for t in report['images'] for k in t['locations']) == 32
    assert report['progress']['paths'] == 595 and report['progress']['outside'] == 1511
    report.update(script=digest(Path(__file__).read_bytes()), comparison=info, offline=cpu_results)
    (MAN/(STEM+'.json')).write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())
    print(info, report['progress']['by_repository'])


if __name__ == '__main__':
    main()
