"""Verify the four Gemma 3/4 notebooks, reused figures and saved metrics without running them."""
from fractions import Fraction
import json
from pathlib import Path
import re

from systems_media_evidence import COOKBOOK, Corpus, D, MAN, ROOT, digest, read

STEM = Path(__file__).stem
SELF = 'datawhalechina/self-llm'
PREVIOUS = COOKBOOK + ['self-atom-bge-20261213.jsonl', 'self-chat-outputs-20261213.jsonl',
                       'self-chatglm-20261214.jsonl', 'self-deepseek-pairs-20261214.jsonl',
                       'self-v4-flash-20261214.jsonl', 'self-deepseek-ernie-20261214.jsonl',
                       'self-glm-vision-20261214-video.jsonl', 'self-glm-vision-20261214.jsonl',
                       'self-glm-throughput-20261214.jsonl', 'self-glm52-20261214.jsonl',
                       'self-gemma-masks-20261214.jsonl']
REV = 'ee0ef6023621cff504d758262d4e04895a5af4a2'
CONFIG = ROOT/'.references/google-primary/gemma-4/configs/gemma-4-E4B-it'/REV/'config.json'


def src(c):
    return ''.join(c['source'])


def text(cell):
    return ''.join(''.join(o.get('text', o.get('data', {}).get('text/plain', []))) for o in cell['outputs'])


def compare(left, right, n):
    assert len(left) == len(right) == [26, 39][n]
    source_diff, output_diff, filled = [], [], []
    for k, (a, b) in enumerate(zip(left, right)):
        if src(a) != src(b):
            source_diff.append(k)
        x, y = (json.dumps(c.get('outputs', []), ensure_ascii=False, sort_keys=True) for c in [a, b])
        if a.get('outputs'):
            filled.append(k)
        if x != y:
            output_diff.append(k)
        assert x.replace('Gemma3', 'Gemma4') == y
    assert source_diff == [[5, 12, 20, 24], [2, 3, 32, 34, 36, 38]][n]
    assert output_diff == [[12, 17, 22], [3]][n]
    assert len(filled) == [12, 11][n]
    return dict(source_diff=source_diff, cells_with_output=filled, output_diff=output_diff,
                identical_after_class_rename=True)


def table(cell):
    # Read only the table, without rendering external frames or attached JavaScript.
    h, = [s for o in cell['outputs'] if '<td>' in (s := ''.join(o.get('data', {}).get('text/html', [])))]
    cols = re.findall(r'<th>(.*?)</th>', h)
    data = [dict(zip(cols, map(float, re.findall(r'<td>(.*?)</td>', row)), strict=True))
            for row in re.findall(r'<tr>(.*?)</tr>', h, re.S)]
    return h, data


def lora(a, b):
    result = compare(a, b, 0)
    html, t = table(a[22])
    assert (html, t) == table(b[22])
    assert '2796/2796 ' in html and [r['Step'] for r in t] == list(range(10, 2791, 10))
    assert 'global_step=2796, training_loss=12.025420244841786' in text(a[22])
    lowest = min(t, key=lambda x: x['Training Loss'])
    assert lowest == {'Step': 2340, 'Training Loss': 8.8626}
    assert t[-1]['Training Loss'] == 11.2708
    assert 'AutoModelForCausalLM.from_pretrained' in src(b[12])
    assert 'Gemma4ForConditionalGeneration(' in text(b[12])
    assert 'r=8,' in src(b[16]) and re.findall(r'(\w+)_proj', src(b[16])) == ['q', 'k', 'v', 'o']
    assert 'Embedding(262208, 2560,' in text(b[12])
    visual, lang = text(b[17]).split('Gemma4TextModel(')
    assert '27 x SiglipEncoderLayer' in visual and '34 x Gemma4DecoderLayer' in lang
    assert '(out_proj): Linear(' in visual
    branches = []
    for branch, count, dims in [(visual, 27, dict(q=(1152, 1152), k=(1152, 1152), v=(1152, 1152))),
                                (lang, 34, dict(q=(2560, 2048), k=(2560, 1024), v=(2560, 1024), o=(2048, 2560)))]:
        actual = re.findall(r'\((\w+)_proj\): lora.Linear\(\s*\(base_layer\): Linear\(in_features=(\d+), out_features=(\d+)', branch)
        assert {name: (int(x), int(y)) for name, x, y in actual} == dims
        branches.append(8*count*sum(x+y for x, y in dims.values()))
    assert branches == [1492992, 4456448]
    assert f'trainable params: {sum(branches):,} || all params: 4,306,028,912' in text(b[18])
    return dict(**result, table_sha256=digest(html.encode()), rows=len(t), lowest=lowest, last=t[-1],
                printed_vision_lora=branches[0], printed_language_lora=branches[1], printed_total=sum(branches))


def grpo(a, b):
    result = compare(a, b, 1)
    html, t = table(a[30])
    assert (html, t) == table(b[30]) and '16/50 ' in html
    assert [r['Step'] for r in t] == list(range(1, 15))
    assert 'max_seq_length = 1024' in ''.join(map(src, a))
    assert all(expr in src(a[28]) for expr in [
        'max_prompt_length = 256', 'max_completion_length = max_seq_length - max_prompt_length',
        'max_steps = 50', 'num_generations = 4'])
    for r in t:
        components = [v for k, v in r.items() if k.startswith('rewards / ') and k.endswith(' / mean')]
        assert len(r) == 20 and len(components) == 4 and sum(components) == r['reward']
        assert r['Training Loss'] == 0 and r['completions / clipped_ratio'] == 1
        for op in ('mean', 'min', 'max'):
            assert r[f'completions / {op}_length'] == 768
            assert r[f'completions / {op}_terminated_length'] == 0
    assert min(t, key=lambda r: r['reward'])['Step'] == 2 and t[1]['reward'] == -0.625
    assert max(t, key=lambda r: r['reward'])['Step'] == 6 and t[5]['reward'] == 5
    return dict(**result, table_sha256=digest(html.encode()), rows=len(t), cols=len(t[0]),
                progress=[16, 50], all_lengths=768, clipped_ratio=1, component_sums_match=True,
                saved_rewards=[r['reward'] for r in t])


def architecture():
    assert digest(CONFIG.read_bytes()) == '33b10c02df3c2e8536cf323d29d53262aaa2f4d11dbe19bc729373fbe90295d4'
    f = read(CONFIG)
    t, v = f['text_config'], f['vision_config']
    assert t['num_hidden_layers'] == len(t['layer_types']) == 42 and t['vocab_size'] == 262144
    assert t['hidden_size'] == 2560 and t['num_kv_shared_layers'] == 18
    assert v['num_hidden_layers'] == 16 and v['hidden_size'] == 768
    return dict(revision=REV, sha256=digest(CONFIG.read_bytes()), text_layers=42, vision_layers=16,
                text_width=2560, vision_width=768, vocabulary=262144, shared_kv_tail=18)


def observations(docs):
    api = docs['models/Gemma4/api.py'].decode('utf-8-sig')
    positions = [api.index(term) for term in ('start_time = time.time()', 'processor.apply_chat_template(',
                 'model.generate(', 'response_ids = generation[0][input_len:]', 'processor.decode(response_ids',
                 'ntok = int(response_ids.numel())', 'processing_time=time.time() - start_time', 'tokens_generated=ntok')]
    assert positions == sorted(positions)
    for prefix, term in [('03-', 'gemma4:e4b'), ('04-', 'outputs/Gemma4-E4B-it'),
                         ('8-', 'model="gemma-4-E4B-it-GGUF"')]:
        doc, = [b.decode('utf-8-sig') for p, b in docs.items() if p.startswith('models/Gemma4/'+prefix)]
        assert term in doc
    for folder in ('Gemma3', 'Gemma4'):
        doc, = [b.decode('utf-8-sig') for p, b in docs.items() if p.startswith('models/'+folder+'/6-') and p.endswith('.md')]
        assert 'max_steps = 50' in doc and '400个step' in doc
    # Manual transcription of the two lines in 357 and three visible reviews in 360.
    groups = [(40, Fraction('0.425')), (80, Fraction('0.45'))]
    hits = [n*f for n, f in groups]
    assert hits == [17, 36]
    pairs = [('C', 'A'), ('D', 'B'), ('B', 'B')]
    assert [int(a == b) for a, b in pairs] == [0, 0, 1]
    return dict(figure_357=dict(hits_if_binary=list(map(int, hits)), equal_group_mean=str(sum(f for n, f in groups)/2),
                                pooled=str(sum(hits)/sum(n for n, f in groups))),
                figure_360=dict(gold_pred=pairs), figure_371=dict(ids=19, seconds=62.47, whole_handler_ratio=19/62.47))


def main():
    c = Corpus()
    docs = {p: c.document(repo, p) for repo, p in c.documents if repo == SELF
            and p.startswith(('models/Gemma3/', 'models/Gemma4/')) and p.endswith(('.md', '.ipynb', '.py'))}
    assert len(docs) == 20
    books = [json.loads(docs[p])['cells'] for p in sorted(docs) if p.endswith('.ipynb')]
    a, b, d, e = books
    r = c.review(STEM+'.jsonl', PREVIOUS)
    assert [t['representative'] for t in r['images']] == [j for j in range(350, 372) if j not in (361, 362)]
    points = [loc for t in r['images'] for loc in t['locations']]
    assert len(r['sources']) == 21 and len(points) == 38 and sum(len(k['refs']) for k in points) == 32
    assert sorted(k['row'] for k in points if not k['refs']) == [352, 353, 354, 372, 373, 374]
    assert r['progress']['paths'] == 486 and r['progress']['outside'] == 1620 and r['progress']['by_repository'][SELF] == 489
    r.update(script=digest(Path(__file__).read_bytes()), official_e4b=architecture(), lora=lora(a, d), grpo=grpo(b, e),
             manual_and_derived=observations(docs), executed_upstream=False, sent_requests=False, loaded_weights=False)
    (MAN/(STEM+'.json')).write_bytes((json.dumps(r, ensure_ascii=False, indent=2)+'\n').encode())
    print(r['lora'], r['grpo'], r['progress']['outside'])


if __name__ == '__main__':
    main()
