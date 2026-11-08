"""Read an existing exercise run without executing Lean, verifying the recorded checks."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

from run import HERE, SCENARIOS, VERIFIER_SHA


def inspect(folder):
    record=json.loads((folder/'result.json').read_bytes())
    assert record['verifier_sha256']==VERIFIER_SHA
    sources={p.stem:p for p in (HERE/'examples').glob('*.lean')}
    assert record['compiled'].keys()==sources.keys()
    for name, source in sources.items():
        entry=record['compiled'][name]
        assert entry['sha256']==sha256(source.read_bytes()).hexdigest()
        assert (folder/'logs'/('compile-'+name+'.txt')).is_file()
    observed=record['results']
    assert len(observed)==len(SCENARIOS)
    for i,(row,scenario) in enumerate(zip(observed,SCENARIOS),1):
        target,candidate,negation,expected,marker=scenario
        assert (row['target'],row['candidate'],row['allow_negation'])==(target,candidate,negation)
        assert row['verdict']==expected and row['confirmed_output_fragment']==marker
        rc=record['compiled'][candidate]['exit']
        assert row['compile_exit']==rc and record['compiled'][target]['exit']==0
        assert (rc!=0)==(expected=='compile_error')
        if rc:
            assert row['verifier_exit'] is None
        else:
            assert (row['verifier_exit']==0)==(expected=='accepted') and row['verifier_exit'] is not None
        text=(folder/'logs'/f'{i:02d}-{candidate}.txt').read_text('utf8')
        assert marker.casefold() in text.casefold()
    return {'sources':len(sources),'compiled':sum(x['exit']==0 for x in record['compiled'].values()),
            'scenarios':len(observed),'decisions':dict(Counter(x['verdict'] for x in observed)),
            'lean':record['lean']}


if __name__=='__main__':
    folder=Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'reference'
    print(json.dumps(inspect(folder),ensure_ascii=False))
