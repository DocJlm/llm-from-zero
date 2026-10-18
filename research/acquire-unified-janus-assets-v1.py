"""Pin original Janus config/tokenizer assets, without model weights."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import requests

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / '.references/multimodal-unified/janus-original-assets'
OUT = ROOT / 'research/manifests/multimodal-unified-janus-assets-v1.json'
REV = '2cf2f4092e27d56c18860bb21ff910fb54cd77cb'
OLD = '08b9a5dafcb70d2acef7c0c4d6589efa1721dae4'
CURRENT = '56c70f4d34ca802c96254aea598b7d8e58e73840'
assert not OUT.exists()
def identity(path):
    raw = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(raw),
                sha256=hashlib.sha256(raw).hexdigest())
record = dict(repository='deepseek-ai/Janus-1.3B', revision=REV,
              revision_date='2024-10-20', earlier_revision=OLD,
              current_observed_revision=CURRENT,
              started_at=datetime.now(timezone.utc).isoformat(), state='acquiring',
              reading_state='not_read', weights_downloaded=False,
              discovery=[identity(DEST/n) for n in ['model-metadata.json','commits.json']], files=[])
tasks = [(REV,n,'pinned') for n in ['README.md','config.json','preprocessor_config.json',
          'processor_config.json','special_tokens_map.json','tokenizer_config.json','tokenizer.json']]
tasks += [(OLD,n,'before_pad_fix') for n in ['tokenizer_config.json','special_tokens_map.json']]
tasks += [(CURRENT,n,'current_config_comparison') for n in ['config.json','preprocessor_config.json','processor_config.json','tokenizer_config.json']]
try:
    for rev,name,purpose in tasks:
        path=DEST/rev/name
        assert not path.exists()
        url=f'https://huggingface.co/deepseek-ai/Janus-1.3B/resolve/{rev}/{name}'
        response=requests.get(url,timeout=45)
        response.raise_for_status()
        assert len(response.content)<15_000_000
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(response.content)
        record['files'].append(dict(**identity(path),name=name,revision=rev,purpose=purpose,url=url,
                                     reading_state='not_read'))
    record.update(state='acquired',finished_at=datetime.now(timezone.utc).isoformat())
except Exception as error:
    record.update(state='failed',error=repr(error));raise
finally:
    OUT.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(state=record['state'],files=len(record['files']),weights_downloaded=False)))
