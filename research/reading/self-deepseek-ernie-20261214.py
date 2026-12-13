"""Check saved table alignment, parameter arithmetic and tokenizer observations offline."""
import json
from pathlib import Path
import re
from statistics import mean, median

from PIL import Image
from systems_media_evidence import COOKBOOK, Corpus, D, MAN, ROOT, blob, digest, local, read

STEM = Path(__file__).stem
SELF = 'datawhalechina/self-llm'
CACHE = ROOT/'.references/self-chat-pairs-20261214'
PREVIOUS = COOKBOOK + ['self-atom-bge-20261213.jsonl', 'self-chat-outputs-20261213.jsonl',
                       'self-chatglm-20261214.jsonl', 'self-deepseek-pairs-20261214.jsonl',
                       'self-v4-flash-20261214.jsonl']
LIBS = [
    ('peft/v0.4.0/src/peft/peft_model.py', 'b88272ae757806a1e1d38a7d81f4cc4f72e5f544'),
    ('peft/v0.19.1/src/peft/peft_model.py', '3d9e28b557cb529207cc6656ff8e9c7af4cf588a'),
    ('transformers/v4.57.3/src/transformers/models/ernie4_5/modeling_ernie4_5.py',
     '8f4e6e36b0dd61bb98e40f1d162fbee8526e8a52'),
]
REVS = ['afbda8b347ec881666061fa67447046fc5164ec8', 'b565cf6caebdb7a1eadf00100857b1ed5e044f12']


def src(c):
    return ''.join(c['source'])


def text(cell):
    return ''.join(''.join(o.get('text', o.get('data', {}).get('text/plain', []))) for o in cell['outputs'])


def training_curves(chart, cell):
    tables = []
    for o in cell['outputs']:
        h = ''.join(o.get('data', {}).get('text/html', []))
        if '<td>' not in h:
            continue
        assert re.findall(r'<th>(.*?)</th>', h) == ['Step', 'Training Loss']
        pairs = [[float(s) for s in re.findall(r'<td>(.*?)</td>', row)]
                 for row in re.findall(r'<tr>(.*?)</tr>', h, re.S)]
        assert [x for x, _ in pairs] == list(range(10, 10*len(pairs)+1, 10))
        tables.append(pairs)
    assert [len(t) for t in tables] == [70, 69]
    assert re.findall(r'global_step=(\d+)', text(cell)) == ['702', '699']
    # Manually identified ticks in the original 1428 x 694 PNG. Use a single
    # calibration for both tables; no fitting to values from either notebook.
    im = Image.open(chart).convert('RGB')
    assert im.size == (1428, 694)

    def value(step):
        x = round(109 + 1270*step/700)
        ys = []
        for y in range(170, 608):
            r, g, b = im.getpixel((x, y))
            if g > max(r, b)+36:
                ys.append(y)
        return 3+(521-median(ys))*0.75/152.5

    scores = []
    for table in tables:
        differences = [abs(value(step)-y) for step, y in table]
        scores.append(dict(points=len(table), first=table[0], last=table[-1],
                           mean_abs_error=mean(differences), max_abs_error=max(differences),
                           mean_abs_at_shared_steps=mean(differences[:69])))
    assert scores[0]['max_abs_error'] < 0.03 and scores[1]['mean_abs_error'] > 0.59
    return dict(image=278, comparisons=scores, global_steps=[702, 699],
                summary_losses=list(map(float, re.findall(r'training_loss=([\d.]+)', text(cell)))),
                image_proves_run_identity=False)


def param_check(i, cells):
    cfg = read(CACHE/str(i)/'config.json')
    h, layers, middle = cfg['hidden_size'], cfg['num_hidden_layers'], cfg['intermediate_size']
    heads = cfg['num_attention_heads']
    dim = cfg.get('head_dim', h//heads)
    q, kv = heads*dim, cfg['num_key_value_heads']*dim
    linears = h*layers*(2*q+2*kv+3*middle)
    norm = (2*layers+1)*h
    embed = (2-int(cfg['tie_word_embeddings']))*cfg['vocab_size']*h
    base = linears+norm+embed
    targets = ['q_proj', 'k_proj', 'v_proj', 'o_proj']
    if i:
        targets += ['gate_proj', 'up_proj', 'down_proj']
    lora = src(cells[14+i])
    assert 'r=8,' in lora and json.loads(re.search(r'target_modules=(\[.*?\])', lora)[1]) == targets
    trainable = 8*layers*(2*(h+q)+2*(h+kv)+(3*(h+middle) if i else 0))
    printed = [int(x.replace(',', '')) for x in re.findall(r'params: ([0-9,]+)', text(cells[16+i]))]
    counted = (linears if i else linears//2)+norm+embed+trainable
    assert printed == [trainable, counted]
    assert (base, trainable, counted) == [(6910365696, 7864320, 3882602496), (360748032, 3022848, 363770880)][i]
    if not i:
        assert 'load_in_4bit=True' in src(cells[10])
        assert len(re.findall(r'Linear4bit\(in_features=', text(cells[10]))) == 7
    return dict(linears=linears, norms=norm, token_tables=embed, logical_base=base,
                adapter=trainable, including_adapter=base+trainable, printed=printed,
                fraction_by_printed=trainable/counted, fraction_by_logical=trainable/(base+trainable))


def check_tokens(i, book, data):
    file = CACHE/f'check-{i}.json'
    r = read(file)
    assert r['script'] == digest((D/(STEM+'-tokens.py')).read_bytes())
    assert (r['book'], r['data']) == (digest(book), digest(data))
    folder = CACHE/str(i)
    assert read(folder/'model.json')['sha'] == REVS[i]
    tree = {e['path']: e for e in read(folder/'tree.json')}
    for n, sha in r['files'].items():
        b = (folder/n).read_bytes()
        ent = tree[n]
        assert sha == digest(b) and len(b) == ent['size']
        assert (sha == ent['lfs']['oid'] if 'lfs' in ent else blob(b) == ent['oid'])
    if i:
        assert r['counts']['slow_ends_sep_then_zero'] == 3729
        for entry in read(CACHE/'paddle-list.json'):
            if entry['path'] == 'config.json':
                assert digest((CACHE/'paddle-config.json').read_bytes()) == entry['sha256']
                assert read(CACHE/'paddle-config.json') == read(folder/'config.json')
            else:
                assert entry['sha256'] == r['files'][entry['path']]
    assert r['counts']['split_differs_from_joint'] == [0, 1433][i]
    assert r['rows'] == r['counts']['two_last_as_expected'] == 3729
    assert r['last_two'] == [[100001, 100001], [100272, 2]][i]
    assert all(len(m) == 1 and m[0]['exact'] == (not i) for m in r['saved_match'])
    return dict(check=r, receipt=digest(file.read_bytes()), revision=REVS[i])


def main():
    c = Corpus()
    files = {p: c.document(repo, p) for repo, p in c.documents if repo == SELF
             and p.startswith(('models/DeepSeek/', 'models/ERNIE-4.5/')) and p.endswith(('.md', '.ipynb'))}
    assert len(files) == 13

    def one(prefix, ext):
        x, = [raw for p, raw in files.items() if Path(p).name.startswith(prefix) and p.endswith(ext)]
        return x

    data = c.document(SELF, 'dataset/huanhuan.json')
    old = ROOT/'.references/self-historical-20261213/84c3486aeee22cd6585c21771924cd538a081295'/SELF/'dataset/huanhuan.json'
    assert digest(old.read_bytes()) == '1a0172c731eee506fb58f888f5efd953f7bb183f416affecbe3f93dbb9596a34'
    assert [json.loads(data)[i] for i in [1234, 2426]] == read(old)[:2]
    books = [one('05-', '.ipynb'), one('01-ERNIE', '.ipynb')]
    q, e = [json.loads(x)['cells'] for x in books]
    full = json.loads(one('04-', '.ipynb'))['cells']
    assert src(full[6]) == src(q[5]) and not any(cell.get('outputs') for cell in full)
    assert not q[20]['outputs'] and 'trainer.train()' in src(q[20])
    for cells, j in [(q, 7), (e, 9)]:
        assert 'tokenized_id[0]' in src(cells[j]) and 'tokenized_id[1]' in src(cells[j+1])
    assert 'tokenizer.pad_token = tokenizer.eos_token' in src(e[5])
    assert 'apply_chat_template(st.session_state.messages' in one('03-', '.md').decode()
    assert 'decode(outputs[input_tensor.shape[1]:]' in one('06-DeepSeek-MoE-16b-chat FastApi', '.md').decode()
    assert 'decode(outputs[0][input_tensor.shape[1]:]' in one('06-DeepSeek-MoE-16b-chat Transformer', '.md').decode()
    synthetic = [[17, 18, 19, 20, 21]]
    assert synthetic[3:] == [] and synthetic[0][3:] == [20, 21]
    extended = ['q_proj', 'k_proj', 'v_proj', 'o_proj', 'gate_proj', 'up_proj', 'down_proj']
    md = one('05-', '.md').decode()
    for s in [md, src(full[15])]:
        assert json.loads(re.search(r'target_modules=(\[.*?\])', s)[1]) == extended and 'r=8,' in s
    wider = 30*8*(4*(4096+4096)+3*(4096+11008))
    assert wider == 18739200
    ernie_md = one('01-ERNIE', '.md').decode()
    assert 'use_fast=False' in ernie_md and 'tokenizer.pad_token_id' in ernie_md
    assert not re.search(r'tokenizer\.pad_token(?:_id)?\s*=', ernie_md)
    bnb = (CACHE/'bnb0411-functional.py').read_bytes()
    assert digest(bnb) == '021f9bc476905a4151e5c263b904a3c22e8047a506a5173f9d0ba2c62678ab4e'
    libs = {'bitsandbytes-0.41.1-py3-none-any.whl': dict(
        wheel_sha256='b25228c27636367f222232ed4d1e1502eedd2064be215633734fb8ea0c1c65f4',
        functional_py_sha256=digest(bnb))}
    for j, (lib, expected) in enumerate(LIBS):
        raw = (CACHE/f'library-{j}.py').read_bytes()
        assert blob(raw) == expected
        libs[lib] = dict(git=expected, sha256=digest(raw))
    rep = c.review(STEM+'.jsonl', PREVIOUS)
    assert [x['representative'] for x in rep['images']] == list(range(269, 279))
    loc = [p for x in rep['images'] for p in x['locations']]
    assert len(loc) == 15 and sum(len(r['refs']) for r in loc) == 24
    assert len(rep['sources']) == 26 and rep['progress']['paths'] == 361 and rep['progress']['outside'] == 1745
    rep.update(extended_adapter=wider, script=digest(Path(__file__).read_bytes()), libraries=libs, historical=digest(old.read_bytes()),
               paddle_files=read(CACHE/'paddle-list.json'), curves=training_curves(local(c.media[278]), e[22]),
               parameter_checks=[param_check(0, q), param_check(1, e)],
               probes=[check_tokens(j, b, data) for j, b in enumerate(books)],
               ran_training=False, loaded_weights=False, executed_notebooks=False, ran_service=False)
    (MAN/(STEM+'.json')).write_bytes((json.dumps(rep, ensure_ascii=False, indent=2)+'\n').encode())
    print(rep['curves'], rep['progress']['outside'])


if __name__ == '__main__':
    main()
