"""Export measured, fixed-tokenizer examples. No model weights or API calls."""
from pathlib import Path
import hashlib
import json
import unicodedata

import tokenizers
import transformers
from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
REVISION = 'de3e4e2d6cbb3b1a51f90fe153ea51fcd8c7c852'
MODEL = 'EleutherAI/pythia-70m'
SAMPLES = [
    ('中文', '你好，世界。'), ('英文', 'Hello, world!'),
    ('中英混排', '今天学习 Python。'), ('无前置空格', 'hello'),
    ('有前置空格', ' hello'), ('组合表情', '👩‍💻'),
    ('一个码点的 é', 'é'), ('两个码点的 e 加重音', 'e\u0301'),
]


def main():
    tokenizer = AutoTokenizer.from_pretrained(
        MODEL, revision=REVISION, trust_remote_code=False, local_files_only=True,
        cache_dir=str(ROOT / 'labs/data/downloads/huggingface'),
    )
    config = json.loads(tokenizer.backend_tokenizer.to_str())
    assert config['normalizer'] == {'type': 'NFC'}
    assert config['pre_tokenizer']['type'] == 'ByteLevel'
    assert config['model']['type'] == 'BPE'
    examples = []
    for label, text in SAMPLES:
        ids = tokenizer.encode(text, add_special_tokens=False)
        decoded = tokenizer.decode(ids, clean_up_tokenization_spaces=False)
        normalized = unicodedata.normalize('NFC', text)
        assert decoded == normalized
        examples.append({
            'label': label, 'text': text, 'normalized': normalized,
            'codepointCount': len(text), 'byteCount': len(text.encode('utf-8')),
            'ids': ids,
            'pieces': [tokenizer.decode([id], clean_up_tokenization_spaces=False) for id in ids],
            'decodedTogether': decoded,
        })
    assert examples[3]['ids'] != examples[4]['ids']
    assert examples[6]['ids'] == examples[7]['ids']
    payload = {
        'model': MODEL, 'revision': REVISION, 'addSpecialTokens': False,
        'transformers': transformers.__version__, 'tokenizers': tokenizers.__version__,
        'normalizer': config['normalizer'], 'preTokenizer': config['pre_tokenizer'],
        'scriptSha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'examples': examples,
    }
    target = ROOT / 'docs/.vitepress/theme/data/token-examples.json'
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'{len(examples)} measured examples exported; NFC round trips and contrasts checked.')


if __name__ == '__main__':
    main()
