"""Compare the saved A13B run, image coordinates, token IDs and module dimensions."""
from math import ceil
from PIL import Image
import json
from pathlib import Path
import re

from systems_media_evidence import COOKBOOK, Corpus, D, MAN, ROOT, blob, digest, local, read

STEM = Path(__file__).stem
SELF = 'datawhalechina/self-llm'
PREVIOUS = COOKBOOK + ['self-atom-bge-20261213.jsonl', 'self-chat-outputs-20261213.jsonl',
                       'self-chatglm-20261214.jsonl', 'self-deepseek-pairs-20261214.jsonl',
                       'self-v4-flash-20261214.jsonl', 'self-deepseek-ernie-20261214.jsonl',
                       'self-glm-vision-20261214-video.jsonl', 'self-glm-vision-20261214.jsonl',
                       'self-glm-throughput-20261214.jsonl', 'self-glm52-20261214.jsonl',
                       'self-gemma-masks-20261214.jsonl', 'self-gemma34-20261214.jsonl']
REV = '290ddb9a56ed23c2c83a1c8081533e58925df952'
CACHE = ROOT/'.references'/STEM
HF = ROOT/'.references/hunyuan-dense-a13b-intake-v1/hf/Hunyuan-A13B-Instruct'
CODE = ROOT/'.references/hunyuan-dense-a13b-code-v1/tencent/Hunyuan-A13B-Instruct'
OLD = ROOT/'.references/self-historical-20261213/84c3486aeee22cd6585c21771924cd538a081295'/SELF/'dataset/huanhuan.json'
VL = {
    "vllm/entrypoints/openai/tool_parsers/__init__.py": "88c8aa929b78d589db87fe3431bee5e8d2947246",
    "vllm/reasoning/__init__.py": "d61e4f11dfa29a16dde708155de44c06b233af9c",
    "vllm/entrypoints/openai/tool_parsers/hunyuan_a13b_tool_parser.py": "2b65f2579fb43a6c8b6fdbfc3a6b51476726ab63",
    "vllm/reasoning/hunyuan_a13b_reasoning_parser.py": "b2452b95c1c67c58e3390e3e94372ca8890d76ca"
}


def src(c):
    return ''.join(c['source'])


def text(cell):
    return ''.join(''.join(o.get('text', o.get('data', {}).get('text/plain', []))) for o in cell['outputs'])


def check_ids(nb, data):
    f = CACHE/'ids.json'
    proof = read(f)
    assert proof['script'] == digest((D/(STEM+'-cpu.py')).read_bytes())
    assert proof['vocabulary'] == digest((CODE/'tokenizer.json').read_bytes())
    assert proof['settings'] == digest((HF/'tokenizer_config.json').read_bytes())
    assert proof['notebook'] == digest(nb) and proof['current'] == digest(data)
    assert proof['old'] == digest(OLD.read_bytes()) and blob(OLD.read_bytes()) == '693c2525698149c6a5288c71642627eff98c01c8'
    assert proof['rows'] == 3729 and proof['rows_with_multiplicity_equal']
    assert proof['counts'] == dict(hand_over_1024=0, template_over_1024=0, empty_hand_target=0,
                                   last_hand_target_pad=3729, all_hand_pad_targets=3729,
                                   last_template_id_eos=3729, full_sequence_same=0, same_reply_before_last_id=3729)
    assert proof['hand_lengths'] == [56, 274] and proof['template_lengths'] == [17, 235]
    assert proof['hand_targets_after_shift'] == [3, 153]
    pair = proof['example']
    assert len(pair['hand']) == 54 and len(pair['template']) == 15
    assert pair['hand'][-3:] == [107385, 1811, 127961] and pair['template'][-3:] == [107385, 1811, 127960]
    return dict(**proof, result_sha256=digest(f.read_bytes()))


def architecture(cs):
    assert read(HF/'metadata.json')['sha'] == REV
    cfg, gen = read(HF/'config.json'), read(HF/'generation_config.json')
    assert cfg['tie_word_embeddings'] and cfg['use_qk_norm'] and cfg['vocab_size'] == 128167
    assert cfg['num_hidden_layers'] == 32 and cfg['num_experts'] == 64 and cfg['hidden_size'] == 4096
    assert cfg['num_shared_expert'] == [1]*32 and cfg['moe_topk'] == [8]*32
    assert cfg['moe_intermediate_size'] == [3072]*32 and cfg['attention_head_dim'] == 128
    assert (cfg['num_attention_heads'], cfg['num_key_value_heads']) == (32, 8)
    assert gen['eos_token_id'] == [127960, 127967] and cfg['pad_token_id'] == gen['pad_token_id'] == 127961
    model = text(cs[14])
    assert '32 x HunYuanDecoderLayer' in model and '64 x HunYuanMLP' in model and '(shared_mlp)' in model
    assert '(wg): Linear(in_features=4096, out_features=64, bias=False)' in model
    assert 'r=8,' in src(cs[18]) and re.findall(r'(\w+)_proj', src(cs[18])) == ['q', 'k', 'v', 'o', 'gate', 'up', 'down']
    att = dict(q=(4096, 4096), k=(4096, 1024), v=(4096, 1024), o=(4096, 4096))
    ff = dict(gate=(4096, 3072), up=(4096, 3072), down=(3072, 4096))
    for op, (a, b) in (att | ff).items():
        assert model.count(f'({op}_proj): Linear(in_features={a}, out_features={b}, bias=False)') == (1 if op in att else 2)
    assert 'from .modeling_hunyuan import HunYuanDecoderLayer' in (CODE/'hunyuan.py').read_text('utf8')
    module = (CODE/'modeling_hunyuan.py').read_text('utf8')
    assert all(f'self.{q}_layernorm = HunYuanRMSNorm(self.head_dim,' in module for q in ('query', 'key'))
    h = 4096
    base = h*128167 + 32*(sum(a*b for a, b in att.values()) + 65*sum(a*b for a, b in ff.values())
                          + h*64 + 2*h + 2*128) + h
    a32, one32 = [32*8*sum(a+b for a, b in group.values()) for group in [att, ff]]
    lora = a32 + 65*one32
    assert base == 80393183232 and lora == 364642304
    assert f'trainable params: {lora:,} || all params: {base+lora:,}' in text(cs[20])
    files = [HF/'config.json', HF/'generation_config.json', CODE/'modeling_hunyuan.py', CODE/'hunyuan.py']
    return dict(revision=REV, source_sha256={p.name: digest(p.read_bytes()) for p in files},
                base=base, attention_lora=a32, one_expert_per_layer_lora=one32, total_lora=lora,
                all_parameters=base+lora, hypothetical_nine=a32+9*one32)


def chart(cs, image):
    h = ''.join(''.join(o.get('data', {}).get('text/html', [])) for o in cs[25]['outputs'])
    assert '233/233 ' in h and re.findall(r'<th>(.*?)</th>', h) == ['Step', 'Training Loss']
    pairs = [[float(s) for s in re.findall(r'<td>(.*?)</td>', row)]
             for row in re.findall(r'<tr>(.*?)</tr>', h, re.S)]
    assert [x for x, _ in pairs] == list(range(10, 231, 10))
    assert min(pairs, key=lambda p: p[1]) == [180, 3.0541] and pairs[-1] == [230, 3.1394]
    assert all(x in src(cs[22]) for x in ['per_device_train_batch_size=4', 'gradient_accumulation_steps=4',
                                         'logging_steps=10', 'num_train_epochs=1'])
    micro = ceil(3729/4)
    assert micro//4 == 233 and f"'epoch': {233*4/micro}" in text(cs[25])
    assert 'global_step=233, training_loss=3.3132195984345136' in text(cs[25])
    assert 'checkpoint-233' in src(cs[27]) and 'PeftModel.from_pretrained' in src(cs[27])
    assert 'who are you?' in src(cs[28]) and "answer_content:I'm HunYuan" in text(cs[28])
    im = Image.open(image).convert('RGB')
    assert im.size == (690, 300)
    # Pixel axes from the original PNG. Keep the calibration independent of the table.
    distances = []
    for step, loss in pairs:
        x = round(31.5 + step*646.5/250)
        expect = 236.5 - (loss-3)*178/2.25
        ys = [y for y in range(40, 270) if (rgb := im.getpixel((x, y)))[1] > rgb[0]+12]
        distances.append(min(abs(y-expect) for y in ys))
    assert max(distances) <= 1
    return dict(table_sha256=digest(h.encode()), logged_rows=len(pairs), first=pairs[0], lowest=[180, 3.0541],
                last=pairs[-1], steps=233, training_loss=3.3132195984345136,
                maximum_vertical_distance_px=round(max(distances), 4))


def decoding():
    # 401 and 402, integer counts and printed hundredths. Check all plausible denominators.
    counts = [1964, 2004, 2044] + list(range(30, 791, 40))
    usage = [54, 55, 56, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 22]
    def matches(n):
        return all(abs(200*k - 2*q*n) <= n for k, q in zip(counts, usage, strict=True))
    candidates = [n for n in range(max(counts), 200*counts[0]//(2*usage[0]-1)+1) if matches(n)]
    assert candidates == list(range(3659, 3672)) and 3661 in candidates
    return dict(counts=counts, displayed_hundredths=usage, possible_pool_sizes=candidates, reported_pool_size=3661)


def parsers(vl):
    assert 'vllm==0.10.0' in vl
    for f, oid in VL.items():
        data = (CACHE/'v0.10.0'/f).read_bytes()
        assert blob(data) == oid
        kind = 'Tool' if '/tool_parsers/' in f else 'Reasoning'
        if f.endswith('__init__.py'):
            assert f'import HunyuanA13B{kind}Parser'.encode() in data
        else:
            assert f'@{kind}ParserManager.register_module("hunyuan_a13b")'.encode() in data
    assert all(x in vl for x in ['--tool-call-parser hunyuan_a13b', '--reasoning-parser hunyuan_a13b'])
    return dict(version='v0.10.0', files=VL)


def main():
    c = Corpus()
    data = c.document(SELF, 'dataset/huanhuan.json')
    docs = {p: c.document(repo, p) for repo, p in c.documents if repo == SELF
            and p.startswith('models/Hunyuan-A13B-Instruct/') and p.endswith(('.md', '.ipynb'))}
    assert len(docs) == 6
    info, vl, _, _, nb, md = [docs[p] for p in sorted(docs)]
    assert 'Top-1' in info.decode() and '64' in info.decode()
    cs = json.loads(nb)['cells']
    assert len(cs) == 29 and src(cs[9]).count('+ [tokenizer.pad_token_id]') == 2
    assert md.decode().count('+ [tokenizer.pad_token_id]') == 2 and 'MAX_LENGTH = 1024' in src(cs[9])
    report = c.review(STEM+'.jsonl', PREVIOUS)
    assert [p['representative'] for p in report['images']] == [*range(390, 398), 401, 402, 403, 405, 406]
    assert len(report['sources']) == 8 and sum(len(k['refs']) for t in report['images'] for k in t['locations']) == 9
    assert report['progress']['paths'] == 499 and report['progress']['outside'] == 1607
    report.update(script=digest(Path(__file__).read_bytes()), ids=check_ids(nb, data), architecture=architecture(cs),
                  chart=chart(cs, local(c.media[403])), usage=decoding(), parsers=parsers(vl.decode()),
                  executed_upstream=False, loaded_weights=False, sent_requests=False)
    (MAN/(STEM+'.json')).write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())
    print(report['chart'], report['progress']['by_repository'])


if __name__ == '__main__':
    main()
