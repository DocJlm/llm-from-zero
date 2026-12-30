"""Exercise rejection paths in a throwaway copy of the signed-off input archive."""
if not __debug__:raise ValueError('Enable assertions')
from part11_proof import ROOT,git,sha
from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
from pathlib import Path
import re,sys
pin='ddc3efe667072978ebd6883cbdcc62be75e242ac'
raw=git(pin,'docs/public/labs/denoising-diagnostics/denoising-diagnostics.zip')
assert sha(raw)+'  labs/denoising-diagnostics/denoising-diagnostics.zip' in git(pin,'docs/public/labs/archive-checksums.txt').decode().splitlines()
lab='labs/109-latent-image-generation/'
prefix='research/first-edition-review/part16-conditional-diffusion/'
with TemporaryDirectory(prefix='negative-de-',dir=ROOT/'tmp') as folder:
 p=Path(folder)
 with ZipFile(BytesIO(raw)) as z:
    assert z.testzip() is None
    for n in z.namelist():
        assert n.startswith('denoising-diagnostics/') and '..' not in n
        q=p/n.split('/',1)[1]
        assert q.resolve().is_relative_to(p.resolve())
        q.parent.mkdir(parents=True,exist_ok=True)
        assert re.fullmatch('[-a-zA-Z0-9_./]+',n)
        q.write_bytes(z.read(n))
 (p/lab/'b_saved_diagnostics.py').write_bytes((ROOT/lab/'b_saved_diagnostics.py').read_bytes())
 sys.path.insert(0,str(p/lab))
 import b_saved_diagnostics as check
 args=(check.job_table()['DT-KL-101'],p/prefix,p/'research/first-edition-review/part16-first-stage')
 cases=[(prefix+'train/DT-KL-101/step-6000.pt','Final checkpoint changed'),
        (prefix+'train/DT-KL-101/trace.jsonl','Training trace changed'),
        (prefix+'gates/G-LAT-denoiser/report.json','Construction report changed'),
        (lab+'b_models.py','Source mismatch: b_models.py'),
        ('research/first-edition-review/part16-first-stage/evaluation/X-KL-101/latents.npz','Cache and final first-stage weights do not match their receipts')]
 for k,msg in cases:
    q=p/k
    old=q.read_bytes()
    try:
        q.write_bytes(old+b' ')
        check.verified_checkpoint(*args)
    except ValueError as e:
        assert str(e)==msg,(str(e),msg)
        print(str(e))
    else:raise AssertionError(k)
    finally:q.write_bytes(old)
assert not p.exists()
print('all rejected and released')
