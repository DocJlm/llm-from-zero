from pathlib import Path
import datetime, hashlib, json
import requests

D = Path(__file__).resolve().parent
R = D.parents[1]
S = R / '.references' / D.name
rows, tokenizer_details = [], []
for row in json.loads((D / 'hf-inventory.json').read_bytes()):
    if 'model.safetensors.index.json' not in row['inventory']:
        continue
    repo, sha = row['repository'], row['revision']
    p = S / 'hf' / repo.split('/')[1] / 'model.safetensors.index.json'
    url = f'https://huggingface.co/{repo}/resolve/{sha}/model.safetensors.index.json'
    s = requests.Session()
    s.trust_env = False
    s.proxies = dict(http='http://127.0.0.1:7897', https='http://127.0.0.1:7897')
    response = s.get(url, timeout=55)
    response.raise_for_status()
    b = response.content
    assert len(b) < 2 * 1024 * 1024
    with p.open('xb') as f:
        f.write(b)
    index = json.loads(b)
    rows.append(dict(path=p.relative_to(R).as_posix(), url=url, revision=sha, bytes=len(b),
                     sha256=hashlib.sha256(b).hexdigest(),
                     retrieved_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                     scope='metadata and selected tensor-key inventory; no weight data read',
                     metadata=index['metadata'], tensor_key_count=len(index['weight_map']),
                     io_keys=[k for k in index['weight_map'] if 'embed_tokens' in k or 'lm_head' in k]))
    tok = json.loads((p.parent / 'tekken.json').read_bytes())
    tokenizer_details.append(dict(repository=repo, legacy_multimodal=tok.get('multimodal'),
                                  effective_regular_vocabulary=tok['config']['default_vocab_size'] - tok['config']['default_num_special_tokens'],
                                  asset_regular_vocabulary=len(tok['vocab']), ordinary_entries_read=False))
for name, obj in [('checkpoint-indices.json', rows), ('tokenizer-legacy-detail.json', tokenizer_details)]:
    with (D / name).open('x', encoding='utf8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write('\n')
print(json.dumps(dict(indices=rows, tokenizer=tokenizer_details), ensure_ascii=False))
