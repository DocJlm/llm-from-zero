"""Extract explicitly scoped tokenizer fields and README version deltas."""
from pathlib import Path
import json,difflib
R=Path(__file__).resolve().parents[2]/'.references/stable-diffcoder-primary-v1/hf'
for variant in ('Base','Instruct'):
    cfg=json.loads((R/variant/'tokenizer_config.json').read_text(encoding='utf-8'))
    decoder=cfg.pop('added_tokens_decoder')
    print(json.dumps({'variant':variant,'fields_except_added_tokens_decoder':cfg,'selected_ids':{k:v for k,v in decoder.items() if k in ['0','1','2','3','4','5','124','125','126']},'omitted_added_ids':len(decoder)-sum(k in ['0','1','2','3','4','5','124','125','126'] for k in decoder)},ensure_ascii=False,indent=2))
    a=(R/(variant+'-old')/'README.md').read_text(encoding='utf-8')
    b=(R/variant/'README.md').read_text(encoding='utf-8')
    print(''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile=variant+'-old',tofile=variant)))
