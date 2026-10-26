"""Correct one mistyped source ID without changing its observation or scope."""
from pathlib import Path
import json, hashlib
D=Path(__file__).resolve().parent
wrong='ba2cbbf09d4978f416e0ebd091757518d5b54c67'
right='ba2cbbf09d4978f416e0ebd1fceeebc2c4138c05'
changes=[]
for name in ['reading-batch-04.json','reading-progress.jsonl']:
    p=D/name;raw=p.read_bytes();assert raw.count(wrong.encode())==1
    fixed=raw.replace(wrong.encode(),right.encode())
    p.write_bytes(fixed)
    changes.append({'file':name,'old_sha256':hashlib.sha256(raw).hexdigest(),'new_sha256':hashlib.sha256(fixed).hexdigest()})
(D/'reading-source-id-correction.json').write_text(json.dumps({
 'reason':'One source commit label was mistyped during manual transcription; fixed to cached commit.json identity. Observation unchanged.',
 'old_label':wrong,'correct_label':right,'files':changes},indent=2)+'\n',encoding='utf-8')
