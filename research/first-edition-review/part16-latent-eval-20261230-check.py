"""Validate all seven Lab109 CPU replay receipts and the scoped DE page check offline."""
from part11_proof import HERE,ROOT,read,digest,git,sha
from io import BytesIO
from zipfile import ZipFile
import json
if not __debug__:raise ValueError('Enable assertions')
pin='ddc3efe667072978ebd6883cbdcc62be75e242ac'
inputs={}
jobs={}
for suite,keys in [('replay',['gates','first','conditional']),('measures',['steps','repeats','sample']),('eval',['noise'])]:
    file=HERE/f'part16-latent-{suite}-20261230.py'
    for key in keys:
        record=read(file.with_name(file.stem+'-'+key+'.json'))
        assert record['released'] and record['pin']==pin
        assert record['driver']==digest(file) and record['helper']==digest(HERE/'part11_proof.py')
        data=record['archive']
        path=data['path']
        assert path not in inputs
        raw=git(pin,path)
        assert len(raw)==data['bytes'] and sha(raw)==data['sha256']
        assert data['sha256']+'  '+path[12:] in git(pin,'docs/public/labs/archive-checksums.txt').decode().splitlines()
        with ZipFile(BytesIO(raw)) as z:
            names=z.namelist()
            assert len(names)==len(set(names))==data.get('entries',len(record.get('sources',{})))
            blobs={k.split('/',1)[1]:sha(z.read(k)) for k in names}
            assert len(blobs)==len(names)
            if suite=='replay':
                assert record['sources']==blobs and record['wheels_verified']==13 and not record['full_training']
            else:
                assert record['inputs']==sha(json.dumps(blobs,sort_keys=True).encode()) and not record['training']
        inputs[path]=data
        jobs[key]=record['results']
assert len(inputs)==7
assert sum(v['checked_parameter_tensors'] for v in jobs['gates'].values())==345
assert sum(v['checked_reconstructions'] for v in jobs['first']['reference_checks'])==2688
runs=[r for k in ['first','conditional'] for name,r in jobs[k].items() if name.startswith('R-')]
assert len(runs)==7 and all(r['passed'] and r['matched_steps']==20 and r['actual_optimizer_updates']==40 for r in runs)
assert len(jobs['repeats']['cells'])==9 and jobs['steps']['paired_slots']==49152
assert len(jobs['sample']['conditions'])==24 and jobs['sample']['check']['slots']==3072
for k in ['PIX','AE','KL','VQ']:
    d=jobs['noise'][k]
    assert d==dict(verified_train_steps=6000,verified_prediction_images=12288,verified_per_image_errors_including_zero=15360)
assert len(set(jobs['noise']['baseline']['receipts']))==2
browser=read(HERE/'part16-latent-panel-20261230.json')
assert record['supplement']==browser['script']['sha256']==digest(ROOT/'labs/109-latent-image-generation/b_saved_diagnostics.py')
assert browser['released'] and not browser['errors'] and browser['pin']==pin
# The diagnostic section was tested before the VQ comparison was added elsewhere.
page='docs/zh-cn/course/16-multimodal/latent-image-generation.md'
original=git('655b7638b5d2c2c6d7dd746c420040c63e52b1e6',page)
assert sha(original)==browser['inputs'][page]
def section(text):
    start=text.index('<DenoisingDiagnostics />')
    return text[start:text.index('#### 同一张图，给了条件',start)]
assert section(original.decode('utf8'))==section((ROOT/page).read_text('utf8'))
assert all(digest(ROOT/k)==h for k,h in browser['inputs'].items() if k!=page)
assert all(record['archive'][k]==v for k,v in browser['archive'].items())
table=read(ROOT/'docs/.vitepress/theme/data/denoising-diagnostics.json')
expected=set()
for width in (320,1280):
    for px in (17,22):
        for split,group in table.items():
            for route,values in group.items():
                for t,row in zip(values['times'],values['rows'],strict=True):
                    expected.add((width,px,split,route,t,format(row['ema_null']-row['ema_given'],'.7f')))
assert len(browser['checks'])==len(expected)==384 and set(map(tuple,browser['checks']))==expected
assert len(browser['links'])==4
for width in (320,1280):
    assert {(n,h) for w,_,n,h in browser['links'] if w==width}=={(r['bytes'],r['sha256']) for r in [browser['archive'],browser['script']]}
print(len(inputs),'archives;',len(runs),'resume checks;',len(expected),'browser comparisons')
