"""Tie the GLM 4.1V media, saved observations and isolated tokenizer probe together."""
import json
from math import factorial
from pathlib import Path

from systems_av_evidence import av_links, inspect_av
from systems_media_evidence import COOKBOOK, Corpus, D, MAN, ROOT, blob, digest, read, rows

STEM = Path(__file__).stem
CACHE = ROOT/'.references/self-glm-v-20261214'
REPO = 'datawhalechina/self-llm'
IMAGE, VIDEO = STEM+'.jsonl', STEM+'-video.jsonl'
PREVIOUS = COOKBOOK + ['self-atom-bge-20261213.jsonl', 'self-chat-outputs-20261213.jsonl',
                       'self-chatglm-20261214.jsonl', 'self-deepseek-pairs-20261214.jsonl',
                       'self-v4-flash-20261214.jsonl', 'self-deepseek-ernie-20261214.jsonl']


def tokenizer():
    meta = read(CACHE/'model.json')
    assert meta['id'] == 'zai-org/GLM-4.1V-9B-Thinking'
    assert meta['sha'] == '3c1471e51dc811b589d4d12b1c1c7c1c941267c2'
    tree = {entry['path']: entry for entry in read(CACHE/'tree.json')}
    probe = read(CACHE/'probe.json')
    assert digest((D/(STEM+'-tokens.py')).read_bytes()) == probe['script']
    for file, sha in probe['files'].items():
        b = (CACHE/file).read_bytes()
        ent = tree[file]
        assert digest(b) == sha and len(b) == ent['size']
        assert (sha == ent['lfs']['oid'] if 'lfs' in ent else blob(b) == ent['oid'])
    assert 151348 in read(CACHE/'generation_config.json')['eos_token_id']
    assert probe['cases']['close_is_stop']['drop'] == '' and probe['cases']['extra_stop']['drop'] == 'B'
    assert probe['cases']['truncated']['keep'] == probe['cases']['no_tag']['keep'] == ''
    earlier = read(MAN/'self-deepseek-pairs-20261214.json')['tokenizer']['manual_stops']
    assert [int(k) for k in earlier] == probe['config_stops'][:3]
    return dict(model=meta['id'], revision=meta['sha'], test=probe, prior_distill_symbols=earlier,
                receipt=digest((CACHE/'probe.json').read_bytes()))


def main():
    c = Corpus()
    names = sorted(p for repo, p in c.documents if repo == REPO and
                   p.startswith('models/GLM-4.1V-Thinking/') and p.endswith('.md'))
    paths = [c.document(REPO, p) for p in names]
    first, ui, train = [raw.decode('utf-8-sig') for raw in paths]
    assert '/media/demo3.mp4' in first and 'output[0][inputs["input_ids"].shape[1] : -1]' in first
    assert 're.search(r"<answer>(.*?)</answer>", raw, re.DOTALL)' in first
    assert 'print(f"Assistant: {raw}")' in first
    assert 'Qwen/Qwen3-8B' in first and '--max_model_len 25000' in first
    assert '"max_model_len":8192' in first and '"10/23"' in first
    assert 'trans_infer_gradio.py' in ui and 'checkpoint-180' in train
    assert 'logging_steps=2' in train and 'trainer.train(' not in train and 'Trainer(' not in train
    assert 456*123 == 56088 and 9+869 == 878 and factorial(5) == 120
    assert round(75547*16/8192, 2) == 147.55
    note, = rows(D/VIDEO)
    assert note['row'] == 294 and not c.media[294].get('source_references')
    clip = inspect_av(c.media[294])
    links = list(av_links(names[0], paths[0], clip['path']))
    assert links == [dict(path=names[0], line=129)]
    assert clip['video']['frames'] == 123 and clip['audio']['samples'] == 65736
    assert clip['sha256'] == '5b5c2980ec6d7f2ce3843810324f83319d6b1d825c588955ae6f49e7945f934d'
    clip.update(ordinary_links=links, viewed_ranges_inclusive=[[0, 24], [25, 49], [50, 74], [75, 99], [100, 122]],
                listened_full=True, identical_to_runtime_input_unknown=True)
    rep = c.review(IMAGE, PREVIOUS+[VIDEO])
    assert [x['representative'] for x in rep['images']] == list(range(279, 294))
    assert [a['line'] for im in rep['images'] for loc in im['locations'] for a in loc['refs']] == [
        5, 19, 21, 23, 25, 155, 252, 133, 194, 227, 285, 352, 356, 382, 383]
    assert rep['progress']['paths'] == 377 and rep['progress']['outside'] == 1729
    rep.update(script=digest(Path(__file__).read_bytes()), av_helper=digest((D/'systems_av_evidence.py').read_bytes()),
               av=[clip], tokenizer=tokenizer(), trained=False, loaded_weights=False, ran_upstream=False,
               capacity_example=dict(blocks=75547, assumed_block_size=16, positions=8192, measured=False))
    (MAN/(STEM+'.json')).write_bytes((json.dumps(rep, ensure_ascii=False, indent=2)+'\n').encode())
    print(rep['progress']['outside'], len(rep['images']), len(links), clip['video']['frames'])


if __name__ == '__main__':
    main()
