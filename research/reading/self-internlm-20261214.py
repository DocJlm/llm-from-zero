"""Bind three InternLM tutorial generations to the saved outputs and the CPU checks."""
import json
from pathlib import Path
import re

from systems_media_evidence import COOKBOOK, Corpus, D, MAN, ROOT, blob, digest, picture, read

STEM = Path(__file__).stem
SELF = 'datawhalechina/self-llm'
PREVIOUS = COOKBOOK + ['self-atom-bge-20261213.jsonl', 'self-chat-outputs-20261213.jsonl',
                       'self-chatglm-20261214.jsonl', 'self-deepseek-pairs-20261214.jsonl',
                       'self-v4-flash-20261214.jsonl', 'self-deepseek-ernie-20261214.jsonl',
                       'self-glm-vision-20261214-video.jsonl', 'self-glm-vision-20261214.jsonl',
                       'self-glm-throughput-20261214.jsonl', 'self-glm52-20261214.jsonl',
                       'self-gemma-masks-20261214.jsonl', 'self-gemma34-20261214.jsonl',
                       'self-hunyuan-a13b-20261214.jsonl', 'self-hunyuan3d-20261214-gif.jsonl',
                       'self-hunyuan3d-20261214.jsonl']
REV = '28c99415adaf61767bd1c619f4f99f308fdfd223'
FORK = '415fdedf63421487f39d39a3b416f76a3c8a66f6'
CACHE = ROOT/'.references'/STEM
OLD = ROOT/'.references/self-historical-20261213/84c3486aeee22cd6585c21771924cd538a081295'/SELF/'dataset/huanhuan.json'


def src(c):
    return ''.join(c['source'])


def output(c):
    return ''.join(''.join(o.get('text', o.get('data', {}).get('text/plain', []))) for o in c['outputs'])


def model_files():
    meta = read(CACHE/'model.json')
    assert meta['sha'] == REV and meta['id'] == 'internlm/internlm3-8b-instruct'
    blobs = {f['rfilename']:f for f in meta['siblings']}
    files = {}
    for name in ['config.json', 'generation_config.json', 'special_tokens_map.json', 'tokenizer_config.json',
                 'tokenization_internlm3.py', 'tokenizer.model', 'model.safetensors.index.json', 'modeling_internlm3.py']:
        data, declared = (CACHE/name).read_bytes(), blobs[name]
        assert declared['size'] == len(data)
        if 'lfs' in declared:
            assert declared['lfs']['sha256'] == digest(data)
        else:
            assert declared['blobId'] == blob(data)
        files[name] = digest(data)
    return dict(repo=meta['id'], revision=REV, license_reported=meta['cardData'].get('license'), files=files)


def tokens(nb, texts, cells, files):
    cfg = read(CACHE/'tokenizer_config.json')
    gen = read(CACHE/'generation_config.json')
    assert cfg['add_bos_token'] and not cfg['add_eos_token'] and cfg['chat_template'].startswith('{{ bos_token }}')
    assert cfg['added_tokens_decoder']['128131']['content'] == '<|im_end|>'
    assert gen['eos_token_id'] == [2, 128131] and gen['pad_token_id'] == 2
    assert 'tokenize=True, add_generation_prompt=True' in texts['01']
    for p in ('02', '03'):
        assert 'tokenize=False' in texts[p] and 'tokenizer([input_ids], return_tensors="pt")' in texts[p]
    assert "'max_new_tokens': max_length" in texts['03']
    assert 'tokenizer.pad_token_id = tokenizer.eos_token_id = 128131' in src(cells[5])
    assert src(cells[7]).count('add_special_tokens=False') == 2
    ids = read(CACHE/'ids.json')
    assert ids['script'] == digest((D/(STEM+'-cpu.py')).read_bytes())
    assert ids['old'] == digest(OLD.read_bytes()) and ids['notebook'] == digest(nb)
    assert all(files[p] == d for p,d in ids['tokenizer_files'].items())
    assert ids['matched_output_cells'] == [6, 9, 10] and ids['rows'] == 3729 and ids['retained_end'] == 3729
    assert ids['same_before_trailing_lf'] == 3729 and ids['lf'] == 27965 and ids['over_limit'] == 0
    assert ids['raw_lengths'] == [34, 281] and ids['valid_targets'] == [3, 172]
    assert [len(r['direct']) for r in ids['examples']] == [12, 24, 34]
    for row in ids['examples']:
        assert row['direct'] == row['no_extra_tokens'] and row['direct'][:2] == [1, 128132]
        assert row['default_second_pass'] == [1]+row['direct']
    return ids


def parameters(cells):
    config = read(CACHE/'config.json')
    index = read(CACHE/'model.safetensors.index.json')
    weights = index['weight_map']
    assert len(weights) == 435 and len(set(weights.values())) == 2
    assert not any(config[k] for k in ('tie_word_embeddings', 'bias', 'qkv_bias'))
    d, h, n, ff, q, k, vocab = [config[key] for key in ('head_dim','hidden_size','num_hidden_layers',
        'intermediate_size','num_attention_heads','num_key_value_heads','vocab_size')]
    assert (d, h, n, ff, q, k, vocab) == (128, 4096, 48, 10240, 32, 2, 128512)
    assert config['pad_token_id'] == config['eos_token_id'] == 2
    shapes = dict(q=(h, q*d), k=(h, k*d), v=(h, k*d), o=(q*d, h))
    assert 'r=8,' in src(cells[17]) and re.findall(r'(\w+)_proj', src(cells[17])) == list(shapes)
    for name, (a, b) in shapes.items():
        assert f'({name}_proj): Linear(in_features={a}, out_features={b}, bias=False)' in output(cells[12])
        assert all(f'model.layers.{i}.self_attn.{name}_proj.weight' in weights for i in range(n))
    base = 2*vocab*h + n*(sum(a*b for a,b in shapes.values()) + 3*h*ff + 2*h) + h
    increment = 8*n*sum(a+b for a,b in shapes.values())
    assert base*2 == index['metadata']['total_size'] == 17608482816
    assert increment == 9633792
    assert f'trainable params: {increment:,} || all params: {base+increment:,}' in output(cells[19])
    assert src(cells[18]).count('get_peft_model(') == 1 and output(cells[18]).count('PeftModelForCausalLM(') == 2
    positions = [17, 18, 19, 21, 22, 23, 25]
    execution = {i:cells[i]['execution_count'] for i in positions}
    assert list(execution.values()) == [19, 20, 15, 16, 17, 18, 1]
    experiment = read(CACHE/'optimizer.json')
    assert experiment['script'] == digest((D/(STEM+'-optimizer.py')).read_bytes())
    a, b = experiment['control'], experiment['repeated']
    assert a['matched'] == 16 and b['matched'] == 0 and a['before'] == a['after'] == b['before']
    assert a['after']['trainable'] == b['after']['trainable'] == 6272
    assert a['original_optimizer']['active_changed'] == 16
    assert b['original_optimizer'] == dict(active_with_nonzero_grad=8, active_changed=0)
    assert b['fresh_optimizer']['active_changed'] == 8
    return dict(base=base, lora=increment, total=base+increment, execution=execution, optimizer_experiment=experiment)


def logs(cells):
    for s in ['per_device_train_batch_size=1,', 'gradient_accumulation_steps=4,', 'num_train_epochs=3,', 'logging_steps=10,']:
        assert s in src(cells[21])
    cell = cells[23]
    h = ''.join(''.join(o.get('data', {}).get('text/html', [])) for o in cell['outputs'])
    assert '2796/2796 ' in h and re.findall(r'<th>(.*?)</th>', h) == ['Step', 'Training Loss']
    pairs = [[float(v) for v in re.findall(r'<td>(.*?)</td>', row)]
             for row in re.findall(r'<tr>(.*?)</tr>', h, re.S)]
    assert [int(i) for i,v in pairs] == list(range(10, 2791, 10))
    assert min(pairs,key=lambda x:x[1]) == [2680, 2.0849] and pairs[-1] == [2790, 2.3804]
    assert 'global_step=2796, training_loss=2.428081802032536' in output(cell)
    assert 'checkpoint-2796' in src(cells[25])
    # Manual transcription of all visible rows in figures 451 and 460.
    x = [2.0068, 1.9980, 1.9975, 1.9214, 2.0157]
    y = [2.8599, 2.8313, 2.5172]
    assert [v for _,v in pairs[:3]] == [3.0571, 2.8311, 2.4968]
    assert all(a != b for a, (_,b) in zip(y, pairs[:3]))
    schedule = read(CACHE/'schedule.json')
    assert schedule['script'] == digest((D/(STEM+'-schedule.py')).read_bytes())
    assert schedule['synthetic'] and schedule['parameters'] == 1 and schedule['rows'] == 11178
    assert [(r['steps'],r['rows']) for r in schedule['per_epoch']] == [(933,3729), (933,3729), (930,3720)]
    assert str(schedule['per_epoch'][-1]['progress']) in output(cell)
    return dict(image451_steps_10_to_50=x, image460_steps_10_to_30=y, image460_progress=[791,2796],
                html_sha256=digest(h.encode()), rows=len(pairs), first_three=pairs[:3],
                lowest=[2680, 2.0849], last=pairs[-1], training_loss=2.428081802032536, schedule=schedule)


def linked(c, text):
    matches = re.findall(r'https://github.com/riannyway/self-llm/blob/patch-1/(.*?)\?raw=true', text)
    assert len(matches) == 3
    assets = []
    for name, local in zip(matches, (462, None, 463)):
        path = CACHE/'fork'/FORK/name
        assert path.resolve().is_relative_to((CACHE/'fork'/FORK).resolve())
        data = path.read_bytes()
        if local is None:
            assert blob(data) == '246f5b8e40788fb7be9b190036b6a49d61604afa'
            assert all(row['blob_sha'] != blob(data) for row in c.media.values())
        else:
            assert blob(data) == c.media[local]['blob_sha']
        assets.append(dict(path=name, row=local, git_blob=blob(data), **picture(data)))
    return dict(repo='riannyway/self-llm', revision=FORK, assets=assets)


def main():
    c = Corpus()
    docs = {p:c.document(repo,p) for repo,p in c.documents if repo == SELF and
            p.startswith(('models/InternLM/', 'models/InternLM2/', 'models/InternLM3/')) and p.endswith(('.md','.ipynb','.py'))}
    assert len(docs) == 20
    nb, = [b for p,b in docs.items() if p.endswith('.ipynb')]
    cells = json.loads(nb)['cells']
    assert len(cells) == 26
    texts = {Path(p).name[:2]:b.decode('utf-8-sig') for p,b in docs.items() if p.startswith('models/InternLM3/') and p.endswith('.md')}
    report = c.review(STEM+'.jsonl', PREVIOUS)
    assert len(report['sources']) == 22 and len(report['images']) == 40
    assert sum(len(t['refs']) for im in report['images'] for t in im['locations']) == 47
    assert report['progress']['paths'] == 557 and report['progress']['outside'] == 1549
    meta = model_files()
    report.update(script=digest(Path(__file__).read_bytes()), model=meta, links=linked(c,texts['05']),
                  tokenizer=tokens(nb, texts, cells, meta['files']), parameters=parameters(cells), logs=logs(cells),
                  executed_tutorial=False, loaded_pretrained_weights=False)
    (MAN/(STEM+'.json')).write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())
    print(report['parameters']['total'], report['logs']['rows'], report['progress']['by_repository'])


if __name__ == '__main__':
    main()
