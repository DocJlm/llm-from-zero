"""Unpack Lab166 as a reader would, then inspect and regenerate its native proof decisions."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LAB=ROOT/'labs/166-proof-contract'
ZIP=ROOT/'docs/public/labs/proof-contract/proof-contract.zip'


def call(folder,*args):
    proc=subprocess.run([sys.executable,'-B','-X','utf8',*map(str,args)],cwd=folder,
                        check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    return proc.stdout.decode('utf8').strip()


def check(lean,verifier):
    with tempfile.TemporaryDirectory(prefix='proof-reader-') as tmp:
        with ZipFile(ZIP) as archive:
            manifest=json.loads(archive.read('proof-contract/PACKAGE.json'))
            assert len(archive.namelist())==len(manifest)+1==39 and archive.testzip() is None
            assert set(archive.namelist())=={'proof-contract/'+n for n in [*manifest,'PACKAGE.json']}
            for n,digest in manifest.items():
                assert not Path(n).is_absolute() and '..' not in Path(n).parts
                raw=archive.read('proof-contract/'+n)
                p=ROOT/n if n in ('LICENSE.md','THIRD_PARTY_NOTICES.md') else LAB/n
                assert p.read_bytes()==raw and sha256(raw).hexdigest()==digest
            archive.extractall(tmp)
        folder=Path(tmp)/'proof-contract'
        original=json.loads(call(folder,'inspect_run.py','reference'))
        call(folder,'run.py','--lean',lean,'--verifier',verifier,'--out','my-run','--timeout-seconds','1200')
        replay=json.loads(call(folder,'inspect_run.py','my-run'))
        actual=json.loads((folder/'my-run/result.json').read_bytes())
        expected=json.loads((folder/'reference/result.json').read_bytes())
        for key in ('compiled','results','verifier_sha256'):
            assert actual[key]==expected[key]
        model=(ROOT/'docs/zh-cn/models/leanstral.md').read_text('utf8')
        snippet=re.search(r'~~~python\n(.*?)\n~~~',model,re.S).group(1)
        values=subprocess.check_output([sys.executable,'-I','-B','-c',snippet]).decode().strip()
        assert values=='25165824 115964116992 3623878656'
        result={'zip_sha256':sha256(ZIP.read_bytes()).hexdigest(),'bytes':ZIP.stat().st_size,
                'members':39,'original':original,'replay':replay,'all_comparisons_match':True,
                'identical_result_bytes':(folder/'reference/result.json').read_bytes()==(folder/'my-run/result.json').read_bytes(),
                'model_example_output':values}
        (HERE/'reader.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
        print(result)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--lean',required=True,type=Path)
    parser.add_argument('--verifier',required=True,type=Path)
    args=parser.parse_args()
    check(args.lean.resolve(),args.verifier.resolve())
