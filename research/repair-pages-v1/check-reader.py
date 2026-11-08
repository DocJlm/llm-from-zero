"""Run the commands and both reader modifications using the shipped archive."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT/'labs/165-repair-submissions'
BUNDLE = ROOT/'docs/public/labs/repair-submissions/repair-submissions.zip'
SCRATCH = ROOT/'.references/repair-pages-v1'


def run(folder, program, *args):
    result = subprocess.run([sys.executable,'-B',program,*args],cwd=folder,check=True,stdout=subprocess.PIPE)
    return result.stdout.decode('utf8').strip()


with tempfile.TemporaryDirectory(prefix='reader-',dir=SCRATCH) as tmp:
    with ZipFile(BUNDLE) as package:
        members = package.namelist()
        manifest = json.loads(package.read('repair-submissions/PACKAGE.json'))
        assert set(members) == {'repair-submissions/'+s for s in [*manifest,'PACKAGE.json']}
        assert len(members) == len(set(members)) == 9 and package.testzip() is None
        for name, checksum in manifest.items():
            assert Path(name).name == name
            raw = package.read('repair-submissions/'+name)
            source = ROOT/name if name in ('LICENSE.md','THIRD_PARTY_NOTICES.md') else LAB/name
            assert raw == source.read_bytes() and sha256(raw).hexdigest() == checksum
        package.extractall(tmp)
    folder = Path(tmp)/'repair-submissions'
    run(folder,'run.py','--out','my-run.json')
    original = json.loads(run(folder,'verify.py','my-run.json').splitlines()[-1])
    assert original['replay_equal'] and (folder/'my-run.json').read_bytes()==(folder/'reference.json').read_bytes()
    raw_cases = (folder/'cases.json').read_bytes()
    experiments = []
    for change in ('finish','empty'):
        cases = json.loads(raw_cases)
        row = next(c for c in cases if c['key']=='ticket-order')
        if change=='finish':
            row['attempts'][0][1] = 'finish'
        else:
            row['attempts'][1][0] = None
        (folder/'cases.json').write_bytes((json.dumps(cases,ensure_ascii=False)+'\n').encode())
        run(folder,'run.py','--out','changed.json')
        run(folder,'verify.py','changed.json')
        changed=json.loads((folder/'changed.json').read_bytes())
        assert changed['counts']=={'first_resolved':2,'delivered_resolved':4,'any_in_consumed':4,'any_of_three':5}
        assert changed['selected_protocol_runs']==(11 if change=='finish' else 13)
        experiments.append({'change':change,'consumed':changed['selected_protocol_runs'],'counts':changed['counts']})
page = (ROOT/'docs/zh-cn/models/devstral.md').read_text('utf8')
code = re.search(r'~~~python\n(.*?)\n~~~',page,re.S).group(1)
numbers = subprocess.check_output([sys.executable,'-I','-B','-c',code]).decode().splitlines()
assert numbers==['1','40 88']
record={'package_bytes':BUNDLE.stat().st_size,'zip_sha256':sha256(BUNDLE.read_bytes()).hexdigest(),
        'members':len(members),'original':original,'modifications':experiments,'kv_example':numbers}
(HERE/'reader.json').write_bytes((json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode())
print(record)
