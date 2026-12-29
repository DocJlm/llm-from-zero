"""Check that the lesson points to the actual Lab61–63 replay and opening ZIP."""
from importlib import import_module
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
import json
from part11_proof import PREFIX,digest,pack,read,sha

replay=import_module('part11-replay-61-63-20261229')


def record(n):
    file=replay.SELF.with_suffix('.json')
    data=read(file)
    assert data['pin']==replay.PIN and data['driver']==digest(replay.SELF)
    assert data['helper']==digest(Path(__file__).with_name('part11_proof.py')) and data['released']
    archive,raw=pack(data['pin'])
    assert archive==data['archive']
    receipt=data['runs'][str(n)]
    assert all(receipt[key] for key in ('verifiedArchived','verifiedNew','refusedOverwrite','equalResults'))
    base='labs/'+replay.LABS[n]+'/'
    reading={61:'ppo',62:'grpo',63:'verifier'}[n]
    selected={k:v for k,v in data['sources'].items() if k.startswith((base,'research/reading/'+reading+'-course-'))}
    with ZipFile(BytesIO(raw)) as z:
        for path,value in selected.items():
            assert sha(z.read(PREFIX+path))==value
        raw_report=z.read(PREFIX+base+'outputs/cpu-formal-v1/report.json')
        report=json.loads(raw_report)
        assert sha(raw_report)==receipt['archivedReport'] and replay.key(report['results'])==receipt['results']
    return dict(archive=archive,sources=selected,replay=digest(file),results=receipt['results'],pin=data['pin']),report
