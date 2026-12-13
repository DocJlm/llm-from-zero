"""Test tokenizer configuration and answer slicing on synthetic sequences, offline."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re

os.environ.update(USE_TORCH='0', USE_TF='0', USE_FLAX='0', TRANSFORMERS_OFFLINE='1',
                  HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1')
import tokenizers
import transformers

HERE = Path('.references/self-glm-v-20261214')
FILES = {
    'config.json': '141e15cb74afaca3d870970ed405c4bab0f93a3fa46cfab70782b91f5dd526f4',
    'tokenizer.json': '76ebeac0d8bd7879ead7b43c16b44981f277e47225de2bd7de9ae1a6cc664a8c',
    'tokenizer_config.json': '468e400c12d54be1b1b0e008fa5ee9382c8c9ef29a5dd0b5093421ef261935ed',
    'generation_config.json': 'e9527bdf03e7d4971f9cacdbcf81a5fe04b10b64fc478bba6bf389cc0e597b72',
}
PATTERN = re.compile(r'<answer>(.*?)</answer>', re.DOTALL)


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    assert (transformers.__version__, tokenizers.__version__) == ('4.57.3', '0.22.1')
    for file, expected in FILES.items():
        assert sha256((HERE/file).read_bytes()).hexdigest() == expected
    stops = json.loads((HERE/'generation_config.json').read_bytes())['eos_token_id']
    assert stops == [151329, 151336, 151338, 151348]
    raw = tokenizers.Tokenizer.from_file(str(HERE/'tokenizer.json'))
    wrapped = transformers.AutoTokenizer.from_pretrained(HERE, local_files_only=True, trust_remote_code=False)
    labels = wrapped.convert_ids_to_tokens(stops)
    assert labels == ['<|endoftext|>', '<|user|>', '<|observation|>', '</answer>']
    close = raw.encode('</answer>', add_special_tokens=False).ids
    assert close == [522, 9214, 29]
    pair = wrapped.encode('<answer>B</answer>', add_special_tokens=False)
    assert pair == [151347, 33, 151348]
    assert 151348 not in wrapped.all_special_ids

    def extract(seq):
        text = wrapped.decode(seq, skip_special_tokens=False)
        m = PATTERN.search(text)
        return m.group(1).strip() if m else ''

    tests = {}
    prompt = wrapped.encode('1+2=?', add_special_tokens=False)
    for name, tail, expected in [
        ('close_is_stop', pair, ('B', '')),
        ('extra_stop', pair+[151329], ('B', 'B')),
        ('truncated', pair[:-1], ('', '')),
        ('no_tag', [33], ('', '')),
    ]:
        full = prompt+tail
        keep, drop = extract(full[len(prompt):]), extract(full[len(prompt):-1])
        assert (keep, drop) == expected
        tests[name] = dict(continuation=tail, keep=keep, drop=drop)
    report = dict(files=FILES, script=sha256(Path(__file__).read_bytes()).hexdigest(),
                  versions=[platform.python_version(), transformers.__version__, tokenizers.__version__],
                  tokenizer=type(wrapped).__name__, config_stops=stops, labels=labels, close_raw=close,
                  close_wrapped=pair[-1], cases=tests, loaded_model=False)
    (HERE/'probe.json').write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())
    print(labels, close, tests)


if __name__ == '__main__':
    main()
