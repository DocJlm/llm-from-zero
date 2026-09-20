"""Pin official API snapshots; downloading does not establish a reading status."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT=Path(__file__).resolve().parents[2]
DEST=ROOT/'.references/pretraining-stability'
SOURCES={
 'clip-grad-norm-2.8.html':'https://docs.pytorch.org/docs/2.8/generated/torch.nn.utils.clip_grad_norm_.html',
 'adamw-2.8.html':'https://docs.pytorch.org/docs/2.8/generated/torch.optim.AdamW.html',
 'clip_grad-a1cb3cc.py':'https://raw.githubusercontent.com/pytorch/pytorch/a1cb3cc05d46d198467bebbb6e8fba50a325d4e7/torch/nn/utils/clip_grad.py',
}


def acquire():
    DEST.mkdir(parents=True,exist_ok=True)
    records=[]
    for name,url in SOURCES.items():
        path=DEST/name
        if path.exists():
            raise FileExistsError(path)
        with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-research/1.0'}),timeout=60) as response:
            payload=response.read()
        with path.open('xb') as stream:
            stream.write(payload)
        records.append(dict(path=path.relative_to(ROOT).as_posix(),url=url,bytes=len(payload),
                            sha256=hashlib.sha256(payload).hexdigest(),
                            status='snapshot_acquired; reading scope recorded separately'))
    local_clip=ROOT/'.venv/Lib/site-packages/torch/nn/utils/clip_grad.py'
    local_sha=hashlib.sha256(local_clip.read_bytes()).hexdigest()
    result=dict(captured_utc=datetime.now(timezone.utc).isoformat(),sources=records,
                installed_clip_grad_sha256=local_sha,
                raw_matches_installed=local_sha==records[-1]['sha256'])
    output=ROOT/'research/reading/pretraining-stability-source-snapshots.json'
    with output.open('x',encoding='utf8') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2);stream.write('\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':
    acquire()
