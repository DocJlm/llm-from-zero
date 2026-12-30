"""Run the local input checks for both tag policies against the very same staged records."""
from importlib import import_module
from pathlib import Path
import json
import subprocess
import sys

from part17_reader_zip import ROOT,HERE,read,write,digest
site=import_module('reader-integrated-20261230-site')
SELF=Path(__file__).resolve()

PROBE="""import json,sys
from pathlib import Path
sys.path.insert(0,str(Path('publishing').resolve(strict=True)))
from record_sets import inspect_records
from site_release import contract
pin,folder=sys.argv[1:3]
def result(rehearsal):
    return inspect_records(pin,Path(folder),contract()['release'],rehearsal)
a=result(True)
try:
    b=result(False)
except ValueError as error:
    if str(error)!='A release tag requires the reader copies':
        raise
    b='reader-required'
print(json.dumps(dict(rehearsal=a,release=b)))
"""


def validate(work):
    repo,mark,stage=site.locate(work,True)
    proof=mark['transport']['prepared']
    outputs={}
    for version,where,pin in (('author',ROOT,mark['private']),('reader',repo,mark['source'])):
        for name in ('publishing/record_sets.py','scripts/verify-records.py','scripts/verify-profile-copies.py',
                     'publishing/site_release.py','scripts/pages-downloads.json','docs/public/labs/archive-checksums.txt'):
            assert (where/name).read_bytes()==site.git(where,'show',pin+':'+name)
        cmd=[sys.executable,'-I','-B','-X','utf8','-c',PROBE,pin,str(stage)]
        result=json.loads(subprocess.check_output(cmd,cwd=where,env=site.driver.prev.clean_env(),timeout=360))
        assert result['rehearsal']==dict(proof['records'],version=version)
        assert result['release']==('reader-required' if version=='author' else proof['records'])
        outputs[version]=result
    assert proof['records']['version']=='reader' and not proof['uploaded'] and proof['rehearsal']
    assert digest(stage/'manifest.json')==mark['manifest']
    write(work/'policies.json',dict(script=digest(SELF),manifest=mark['manifest'],commit=mark['source'],
                                     private=mark['private'],uploaded=False,checks=outputs))
    print('actual rehearsal inputs accepted on both sides, release inputs only on the reader side')


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    view,_=site.build.change.base.reopen(sys.argv[1])
    validate(view.parent)
