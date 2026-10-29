from pathlib import Path
import hashlib, json

D = Path(__file__).resolve().parent
R = D.parents[1]
S = R / '.references' / D.name
out = []
for version in ['2506', '2507', '2509']:
    p = S / 'hf' / ('Magistral-Small-' + version) / 'tekken.json'
    obj = json.loads(p.read_bytes())
    selected = [x for x in obj['special_tokens'] if any(s in str(x) for s in ['THINK', 'think', 'IMG', 'SYSTEM_PROMPT'])]
    row = dict(version=version, top_level_keys=list(obj), config=obj['config'],
               image=obj.get('image'), selected_special_tokens=selected,
               ordinary_vocabulary_entries=len(obj['vocab']),
               ordinary_vocabulary_read=False, asset_sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    out.append(row)
with (D / 'tokenizer-selected.json').open('x', encoding='utf8', newline='\n') as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
    f.write('\n')
print(json.dumps(out, ensure_ascii=False, indent=2))
