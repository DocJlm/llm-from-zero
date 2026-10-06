"""Check declared encoded materials only; no orientation/resize/normalization pipeline."""
import hashlib
import json
from pathlib import Path
import PIL
from PIL import Image, ImageFile
import numpy as np

LAB=Path('labs/97-image-inputs');OUT=Path('research/image-input-materials-check-v1.json')
assert not OUT.exists() and not (LAB/'pipeline.py').exists() and not (LAB/'input-freeze.json').exists()
assert PIL.__version__=='12.3.0' and np.__version__=='2.3.5' and not ImageFile.LOAD_TRUNCATED_IMAGES
specs=json.loads((LAB/'source-specs.json').read_bytes())['images']; by_id={s['id']:s for s in specs}
files=json.loads((LAB/'source-files.json').read_bytes())['files']; rows=[];decoded={}
for record in files:
    spec=by_id[record['id']]; p=LAB/record['file']['path']; raw=p.read_bytes()
    assert len(raw)==record['file']['bytes'] and hashlib.sha256(raw).hexdigest()==record['file']['sha256']
    row={'id':spec['id'],'file_identity_matches':True}
    if spec['id']=='over-bytes':
        assert raw==b'\0'*32769;row['material_bytes']=len(raw)
    elif spec['id'] in ['invalid','truncated']:
        stage='identify'
        try:
            with Image.open(p) as im: stage='load';im.load()
        except (OSError,ValueError,SyntaxError) as exc:
            row.update(corruption_observed=True,stage=stage,exception_type=type(exc).__name__,reason=str(exc))
        else: raise AssertionError('declared corrupt material decoded: '+spec['id'])
    else:
        reference=spec
        if 'copy_pixels_from' in spec: reference=by_id[spec['copy_pixels_from']]
        if 'exact_file_copy_of' in spec: reference=by_id[spec['exact_file_copy_of']]
        if spec['id']=='animated': reference=by_id[spec['first_frame_from']]
        with Image.open(p) as im:
            assert im.format=='PNG';frames=im.n_frames;im.load()
            array=np.asarray(im)
            assert im.size==tuple(reference['size']) and im.mode==reference['mode']
            if 'uniform_rgb' in reference: assert (array==np.asarray(reference['uniform_rgb'],dtype=np.uint8)).all()
            else: assert array.tolist()==reference['pixels'],spec['id']
            orientation=im.getexif().get(274)
            assert orientation==spec.get('exif_orientation')
            assert frames==(2 if spec['id']=='animated' else 1)
            if spec['id'].startswith('palette'):
                assert im.getpalette('RGB')[:6]==[c for color in spec['palette_prefix'] for c in color]
                assert im.info['transparency']==1
            if spec['id']=='icc': assert im.info['icc_profile']==spec['icc_profile_utf8'].encode('utf-8')
            if spec['id']=='grid-meta': assert im.text['note']==spec['text']['note']
            decoded[spec['id']]=array.tobytes()
            row.update(mode=im.mode,size=list(im.size),frames=frames,orientation=orientation,
                       raw_samples_sha256=hashlib.sha256(array.tobytes()).hexdigest(),declared_samples_match=True)
            if spec['id']=='animated':
                im.seek(1);im.load();assert np.asarray(im).tolist()==[[[255,255,255]]*4]*3
                row['second_frame_uniform_white']=True
    rows.append(row)
assert decoded['grid']==decoded['grid-meta']==decoded['grid-extension']
assert (LAB/'fixtures/grid.png').read_bytes()==(LAB/'fixtures/grid.data').read_bytes()
assert (LAB/'fixtures/grid.png').read_bytes()!=(LAB/'fixtures/grid-meta.png').read_bytes()
assert decoded['palette-rb']==decoded['palette-gy']
report={'passed':True,'scope':'encoded fixture identity/metadata/decoder roundtrip only; no exif_transpose/convert/resize/normalization/model calls',
        'pillow':PIL.__version__,'numpy':np.__version__,'files':rows,
        'relationships':{'I_files_1_3_same_2_different':True,'I_samples_all_same':True,'P_index_samples_same':True},
        'preprocessor_exists':False,'encoded_files':len(rows),'expected_outputs_not_read':True,
        'checker_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':True,'materials':len(rows),'scope':report['scope']}))
