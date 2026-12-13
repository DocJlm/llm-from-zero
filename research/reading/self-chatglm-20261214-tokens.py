"""CPU-only, offline tokenizer probe. Run from the checkout root, without -O.

Use only the reviewed wrapper whose hash is pinned below. Do not load model weights,
dynamic Auto classes, notebooks, dataset code, or any other files from the remote repo.
"""
import ast
from collections import Counter
import hashlib
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import platform
import re

os.environ.update(TRANSFORMERS_OFFLINE='1', HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
                  USE_TORCH='0', USE_TF='0', USE_FLAX='0')
BASE = Path('.references')
SNAP = BASE/'chatglm-primary-v1/hf/chatglm3-6b'
LOCAL = BASE/'chatglm-check-20261214'
CODE = SNAP/'tokenization_chatglm.py'
HF = 'e9e0406d062cdb887444fe5bd546833920abd4ac'
MS = '44b792683ee4eb9dc23716a5060527fa142a7ec6'
SELF = BASE/'datawhalechina/self-llm'
LESSON = SELF/'models/ChatGLM'
OLD = BASE/'self-historical-20261213/84c3486aeee22cd6585c21771924cd538a081295/datawhalechina/self-llm/dataset/huanhuan.json'
TAGS = ['<|system|>', '<|user|>', '<|assistant|>', '<|observation|>']


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify():
    if not __debug__:
        raise ValueError('Run without -O')
    checks = {
        CODE: 'aa92d89aaa950bb3339ffe515ce6e8da7631fffb11319574f42093457baef660',
        LOCAL/'tokenizer.model': 'e7dc4c393423b76e4373e5157ddc34803a0189ba96b21ddbb40269d31468a6f2',
        SNAP/'tokenizer_config.json': '0100d73f46e943ce29f031a83d17cfe5189ecf55137fab3550d3799ffb4b4f12',
        SNAP/'config.json': '415b51f6043ef388860b093fad9c52f4898c426af733871f45e2e0c8b6e1d61e',
        OLD: '1a0172c731eee506fb58f888f5efd953f7bb183f416affecbe3f93dbb9596a34',
        SELF/'dataset/huanhuan.json': '1bbe8b09857274adc58186919622554df7f71dcee8655537f6a8b80993d6e6f3',
        next(LESSON.glob('06*.ipynb')): '9ed878163c1096373a2380f074dcec123f632fb544d3e9a4d913e3f217c156c5',
        next(LESSON.glob('06*.md')): '047f9258a50e4ea978b4faed493d0723ae4b6110f3463f5857dc877736ce6a6e',
        next(LESSON.glob('06*.py')): '15a330c27a1115b02e3923906f361d512444e2aebfe632c52323a1e2991d7673',
        LESSON/'Extra-ChatGLM3-6B-Pipeline.md': '389e24e7dcdb6eb2bea1e6b1b94d0d17263c532302334819237a33dffd4d7fdb'
    }
    for p, expected in checks.items():
        assert sha(p) == expected, p
    assert read(SNAP/'metadata.json')['sha'] == HF
    for p in (CODE, SNAP/'tokenizer_config.json', LOCAL/'tokenizer.model'):
        assert p.read_bytes() == (LOCAL/'modelscope'/p.name).read_bytes()
    assert sha(LOCAL/'tokenizer_config.json') == sha(SNAP/'tokenizer_config.json')
    assert not any((LOCAL/f).exists() for f in ('added_tokens.json', 'tokenizer.json', 'special_tokens_map.json'))
    return {p.relative_to(BASE).as_posix(): h for p, h in checks.items()}


def load():
    spec = importlib.util.spec_from_file_location('fixed_glm', CODE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    cls = module.ChatGLMTokenizer
    # A relative ASCII path also works with SentencePiece builds that reject a Unicode absolute path.
    default = cls.from_pretrained(str(LOCAL), local_files_only=True)
    enabled = cls.from_pretrained(str(LOCAL), local_files_only=True, encode_special_tokens=True)
    bare = cls(str(LOCAL/'tokenizer.model'))
    return default, enabled, bare


def raw(t, s):
    return t.encode(s, add_special_tokens=False)


def examples(t, enabled, bare):
    result = []
    for tag, text in zip(TAGS, ['只答数字。', '还剩几页？', '三页。', '剩 3 页。'], strict=True):
        role = tag[2:-2]
        command = t.get_command(tag)
        literal = raw(t, tag)
        direct = raw(bare, tag)
        on = raw(enabled, tag)
        message = t.build_single_message(role, '', text)
        boundary = [command] + t.tokenizer.encode('\n')
        assert on == [command] and command not in direct
        assert (literal == on) == (role in ('user', 'assistant'))
        assert message == boundary + t.tokenizer.encode(text)
        assert t.decode(literal) == t.decode(on) == t.decode(direct) == tag
        joined = tag+'\n'+text
        samples = [raw(x, joined) for x in (bare, t, enabled)] + [message]
        assert all(command in seq for seq in samples[2:])
        result.append(dict(role=role, command=command, content=text, marker=[direct, literal, on],
                           routes=samples, decoded=[t.decode(path) for path in samples]))
    return result


def vocabulary(t):
    vocab = t.get_vocab()
    holes = sorted(set(range(t.vocab_size))-set(vocab.values()))
    assert holes == [0, 1] and all(t._convert_id_to_token(i) == '' for i in range(3))
    assert vocab[''] == 2
    assert [t.pad_token_id, t.eos_token_id, t.vocab_size, len(t)] == [0, 2, 64798, 64796]
    assert max(vocab.values()) == 64797 < read(SNAP/'config.json')['padded_vocab_size']
    word = 'soprano'
    assert raw(t, word)[0] == t.get_command('sop') and t.tokenizer.encode(word)[0] != t.get_command('sop')
    return dict(vocab_size=t.vocab_size, length=len(t), missing_keys_for_ids=holes, added=t.get_added_vocab(),
                prefix=t.get_prefix_tokens(), pad=t.pad_token_id, eos=t.eos_token_id,
                word=word, wrapped=raw(t, word), sentencepiece=t.tokenizer.encode(word),
                padded_vocab_size=read(SNAP/'config.json')['padded_vocab_size'])


def source_and_output(t):
    cells = read(next(LESSON.glob('06*.ipynb')))['cells']
    def src(j):
        return ''.join(cells[j]['source'])
    def out(j):
        o = cells[j]['outputs'][0]
        return ast.literal_eval(''.join(o.get('text', o.get('data', {}).get('text/plain', []))))
    old = read(OLD)
    latest = read(SELF/'dataset/huanhuan.json')
    assert len(old) == len(latest) == 3729
    def triples(rows):
        return Counter(tuple(x[k] for k in ('instruction', 'input', 'output')) for x in rows)
    assert triples(old) == triples(latest)
    assert out(5) == {k: [r[k] for r in old[:3]] for k in old[0]}
    assert t.encode(old[0]['instruction']) == out(8) != t.encode(latest[0]['instruction'])
    call = ast.parse(src(9)).body[0].value
    assert call.func.attr == 'build_single_message'
    system = ast.literal_eval(call.args[2])
    assert t.build_single_message('system', '', system) == out(9)[0]
    assert (t.get_command('[gMASK]'), t._convert_id_to_token(t.eos_token_id)) == out(10)
    assert 'tokenizer.encode(prompt + instruction_)' in src(15) and 'get_command' in src(15)
    assert system in src(15) and system in src(36) and not cells[34]['outputs']
    for end in ['py', 'md']:
        code = next(LESSON.glob('06*.'+end)).read_text('utf-8-sig')
        assert system in code and 'truncation=True' in code and 'MAX_LENGTH - len(input_ids)' in code
    pipeline = (LESSON/'Extra-ChatGLM3-6B-Pipeline.md').read_text('utf-8-sig')
    assert system in pipeline and 'input_ids = input_ids[:MAX_LENGTH]' in pipeline
    assert all(not r['input'] for r in latest)
    assert all(tag not in r[k] for tag in TAGS for r in latest for k in ('instruction', 'output'))
    return system, latest, dict(cells=len(cells), first_preview=3, saved_question_ids=len(out(8)),
                                saved_system_ids=len(out(9)[0]), training_outputs=len(cells[34]['outputs']))


def probe(t, system, rows):
    sys_id, usr_id, answer_id = map(t.get_command, TAGS[:3])
    sent = [sys_id] + raw(t, system+'\n ')
    def notebook(q, a):
        piece = [usr_id] + t.encode('\n '+q.strip(), add_special_tokens=False, max_length=512) + [answer_id]
        return t.encode(sent+piece), raw(t, '\n'+a)
    def literal(q, a):
        text = '\n'.join([TAGS[0], system, TAGS[1], q+TAGS[2]]).strip()+'\n'
        return (t.encode(text, truncation=True, max_length=512),
                t.encode(a, add_special_tokens=False, truncation=True, max_length=512))
    def test_prefix(q):
        return t.encode('\n'.join([TAGS[0], system, TAGS[1], q, TAGS[2]])+'\n')
    def summarize(key, fn):
        counts = Counter()
        max_n = max_q = 0
        digest = hashlib.sha256()
        for r in rows:
            prompt, reply = fn(r['instruction'], r['output'])
            seq = prompt+reply+[t.eos_token_id]
            labels = [t.pad_token_id]*len(prompt)+reply+[t.eos_token_id]
            max_n, max_q = max(max_n, len(seq)), max(max_q, len(prompt))
            counts['over_512'] += len(seq) > 512
            counts['no_answer_in_first_512'] += len(prompt) >= 512
            counts['eos_cut_at_512'] += len(seq) > 512
            counts['prompt_at_least_128'] += len(prompt) >= 128
            counts['system_id'] += sys_id in prompt
            counts['user_id'] += usr_id in prompt
            counts['assistant_id'] += answer_id in prompt
            counts['masked_response_ids'] += reply.count(t.pad_token_id)
            if key == 'literal':
                at_test = test_prefix(r['instruction'])
                counts['evaluation_differs'] += at_test != prompt
                counts['test_prompt_at_least_128'] += len(at_test) >= 128
            labels = [-100 if x == t.pad_token_id else x for x in labels]
            digest.update(json.dumps([seq, labels], separators=(',', ':')).encode()+b'\n')
        assert counts['user_id'] == counts['assistant_id'] == len(rows)
        assert counts['system_id'] == (len(rows) if key == 'notebook' else 0)
        return dict(counts=dict(counts), max_combined=max_n, max_prompt=max_q,
                    unpadded_sha256=digest.hexdigest())
    long_q = '统计这页的字数。'*120
    p, a = literal(long_q, '三个字。')
    assert len(p) == 512 and len(a) > 0 and answer_id not in p
    # Reproduce the two length policies with a synthetic overlong prompt.
    seq = p+a+[t.eos_token_id]
    script = seq+[t.pad_token_id]*(512-len(seq))
    extra_labels = ([-100]*len(p)+a+[t.eos_token_id])[:512]
    assert len(script) > 512 and set(extra_labels) == {-100}
    return dict(rows=len(rows), notebook=summarize('notebook', notebook),
                literal=summarize('literal', literal),
                synthetic=dict(question_repeats=120, prompt=len(p), reply=len(a),
                               script_length=len(script), pipeline_length=len(extra_labels),
                               retained_targets=sum(x != -100 for x in extra_labels)))


def main():
    hashes = verify()
    versions = {k: importlib.metadata.version(k) for k in ('transformers', 'tokenizers', 'sentencepiece')}
    assert list(versions.values()) == ['4.37.2', '0.15.2', '0.2.1']
    t, enabled, bare = load()
    assert not t.encode_special_tokens and enabled.encode_special_tokens
    system, data, replay = source_and_output(t)
    report = dict(huggingface=HF, modelscope=MS, files=hashes, python=platform.python_version(),
                  packages=versions, replay=replay, vocab=vocabulary(t), examples=examples(t, enabled, bare),
                  lengths=probe(t, system, data), script=sha(Path(__file__)), model_run=False)
    (LOCAL/'checks.json').write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())
    print(replay)
    print(report['lengths'])


if __name__ == '__main__':
    main()
