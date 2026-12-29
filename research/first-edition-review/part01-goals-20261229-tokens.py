"""Replay the eight exported examples using a pinned tokenizer only. No weights or disk cache."""
from pathlib import Path
from hashlib import sha256
import json
import sys
import unicodedata
import urllib.request

import tokenizers

ROOT = Path(__file__).resolve().parents[2]
URL = 'https://huggingface.co/EleutherAI/pythia-70m/resolve/de3e4e2d6cbb3b1a51f90fe153ea51fcd8c7c852/tokenizer.json'
EXPORT = ROOT/'docs/.vitepress/theme/data/token-examples.json'


def replay():
    payload = json.loads(EXPORT.read_bytes())
    assert not payload['addSpecialTokens'] and URL.endswith('/'+payload['model']+'/resolve/'+payload['revision']+'/tokenizer.json')
    with urllib.request.urlopen(URL, timeout=40) as response:
        raw = response.read(4_000_000)
        assert response.status == 200 and not response.read(1)
    spec = json.loads(raw)
    assert spec['normalizer'] == payload['normalizer'] and spec['pre_tokenizer'] == payload['preTokenizer']
    tokenizer = tokenizers.Tokenizer.from_str(raw.decode('utf8'))
    examples = payload['examples']
    assert len(examples) == len({x['text'] for x in examples}) == 8
    counts = []
    for row in examples:
        text = row['text']
        ids = tokenizer.encode(text, add_special_tokens=False).ids
        assert ids == row['ids']
        assert [tokenizer.decode([i]) for i in ids] == row['pieces']
        assert tokenizer.decode(ids) == row['decodedTogether'] == row['normalized'] == unicodedata.normalize('NFC',text)
        assert len(text) == row['codepointCount'] and len(text.encode('utf8')) == row['byteCount']
        counts.append([len(text),row['byteCount'],len(ids)])
    return dict(url=URL,bytes=len(raw),sha256=sha256(raw).hexdigest(),export=sha256(EXPORT.read_bytes()).hexdigest(),
                replay=tokenizers.__version__,original=payload['tokenizers'],counts=counts)


if __name__ == '__main__':
    if not __debug__: raise RuntimeError('Enable assertions')
    result = json.dumps(replay(),ensure_ascii=False,indent=2)
    print(result)
    if '--record' in sys.argv:
        Path(__file__).with_suffix('.json').write_bytes((result+'\n').encode('utf8'))
