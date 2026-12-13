"""Measure fixture lengths using the pinned GLM-4 BPE table; never execute the remote Python."""
import ast
import base64
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform

import tiktoken

ROOT = Path('.references/self-glm-chat-20261214')
FILES = {
    'tokenizer.model': '5a493598071550244b2ee7f26118f3edec2150b9dfa967929a99052ac83fe716',
    'tokenizer_config.json': 'f891e4d4ebb4009b6996dea97befb77a60c0cef0e88ac1edd6c741b1367f9c62',
    'tokenization_chatglm.py': '90a9a1b739f834cdf7a2f40959f9eeff2a705b80acefb2cea9c19ff3958a9279',
}


def main():
    if not __debug__:
        raise RuntimeError('Enable assertions')
    for file, expected in FILES.items():
        assert sha256((ROOT/file).read_bytes()).hexdigest() == expected
    code = (ROOT/'tokenization_chatglm.py').read_text('utf8')
    node, = [n for n in ast.walk(ast.parse(code)) if isinstance(n, ast.Assign)
             and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'pat_str']
    assert 'self.tokenizer.encode(text)' in code and 'token_ids_0 = prefix_tokens + token_ids_0' in code
    cfg = json.loads((ROOT/'tokenizer_config.json').read_bytes())
    mapping = {v['content']: int(k) for k, v in cfg['added_tokens_decoder'].items()}
    prefix = [mapping[k] for k in ('[gMASK]', '<sop>')]
    lines = (ROOT/'tokenizer.model').read_bytes().splitlines()
    ranks = {base64.b64decode(s, validate=True): int(k) for s, k in (line.split() for line in lines)}
    assert prefix == [151331, 151333] and len(ranks) == len(lines) == 151329
    bpe = tiktoken.Encoding(name='glm-local-fixture', pat_str=ast.literal_eval(node.value),
                            mergeable_ranks=ranks, special_tokens={})
    counts = []
    for requested in (8, 16, 32, 64, 128, 256):
        sample = 'hi'*(requested-1)
        ids = bpe.encode(sample)
        assert bpe.decode(ids) == sample and ids == [6023]*(requested-1)
        # Explicit single-sequence prefix rule. No claim about the historical serving backend.
        counts.append(dict(requested=requested, raw=len(ids), with_prefix=len(prefix+ids)))
    result = dict(script=sha256(Path(__file__).read_bytes()).hexdigest(), files=FILES, prefix=prefix,
                  python=platform.python_version(), tiktoken=version('tiktoken'), repeated_id=6023,
                  lengths=counts, used_remote_code=False, loaded_weights=False)
    (ROOT/'lengths.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(result['tiktoken'], counts[3])


if __name__ == '__main__':
    main()
