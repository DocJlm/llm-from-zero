"""Derive one versioned oracle amendment from frozen inputs and read C arithmetic.

Standard library only. Does not import the processor, Pillow or NumPy, and never
reads run outputs. The original declaration and its failed run stay immutable.
"""
from copy import deepcopy
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT/'labs/97-image-inputs'
OUT = ROOT/'research/image-input-boundary-v1'
COMMIT = 'bb1d8e8ab8d29048624d96e3ee53cecf7c13d13d'


def sha(raw): return hashlib.sha256(raw).hexdigest()


def identity(path):
    raw = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(raw),sha256=sha(raw))


def write(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:
        f.write((json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8'))


def axis(source, output):
    # _imaging.c creates scale once; ImagingScaleAffine adds it each iteration.
    step = float(source)/output
    coordinate = step*0.5
    records = []
    for i in range(output):
        ideal = Fraction((2*i+1)*source,2*output)
        records.append(dict(output_index=i,coordinate=coordinate,hex=coordinate.hex(),
                            ideal_rational=str(ideal),selected_index=int(coordinate),
                            ideal_floor=ideal.numerator//ideal.denominator))
        coordinate += step
    return dict(source_length=source,output_length=output,step=step,step_hex=step.hex(),points=records)


def main():
    if OUT.exists() or (LAB/'expectations-amendment-v2.json').exists():
        raise RuntimeError('new outputs required; do not replace an existing derivation')
    assert sys.float_info.radix==2 and sys.float_info.mant_dig==53
    freeze=json.loads((LAB/'input-freeze.json').read_bytes())
    for row in freeze['files']:
        raw=(LAB/row['path']).read_bytes()
        assert len(raw)==row['bytes'] and sha(raw)==row['sha256'],row['path']
    grid=next(x for x in json.loads((LAB/'source-specs.json').read_bytes())['images'] if x['id']=='grid')['pixels']
    case=next(x for x in json.loads((LAB/'cases.json').read_bytes()) if x['case_id']=='G09')
    base=next(x for x in json.loads((LAB/'expectations.json').read_bytes())['cases'] if x['case_id']=='G09')
    config=json.loads((LAB/'config.json').read_bytes())
    assert case['geometry']==dict(kind='pad',size=[7,7],method='nearest',centering=[0.5,0.5],pad_color=[17,17,17])
    assert case['tensor']==dict(channel_order='RGB',mean=[0,0,0],std=[1,1,1])
    horizontal,vertical=axis(4,7),axis(3,5)
    xs=[p['selected_index'] for p in horizontal['points']]
    ys=[p['selected_index'] for p in vertical['points']]
    assert xs==[0,0,1,1,2,3,3] and ys==[0,0,1,2,2]
    canvas=[[list(case['geometry']['pad_color']) for x in range(7)] for y in range(7)]
    for y,iy in enumerate(ys):
        for x,ix in enumerate(xs): canvas[y+1][x]=list(grid[iy][ix])
    revised=deepcopy(base)
    revised['rgb_pixels']=canvas
    raw=bytes(c for row in canvas for pixel in row for c in pixel)
    revised['raw_rgb_bytes_sha256']=sha(raw)
    revised['rgb_identity_sha256']=sha((config['rgb_identity_prefix']+'7,7\n').encode('utf-8')+raw)
    revised['tensor_values_rational']=[[[str(Fraction(pixel[c],255)) for pixel in row] for row in canvas] for c in range(3)]
    differences=[dict(x=x,y=y,before=base['rgb_pixels'][y][x],after=canvas[y][x])
                 for y in range(7) for x in range(7) if base['rgb_pixels'][y][x]!=canvas[y][x]]
    assert len(differences)==5 and all(p['x']==3 for p in differences)
    fields=[k for k in base if base[k]!=revised[k]]
    assert set(fields)=={'rgb_pixels','raw_rgb_bytes_sha256','rgb_identity_sha256','tensor_values_rational'}
    probe=dict(status='derived_from_source_arithmetic',python=sys.version,script=identity(Path(__file__)),
               source_commit=COMMIT,source_formula='xo=box_left+step*0.5; select COORD(xo); xo+=step; similarly y',
               source_ranges={'_imaging.c':[[1936,2001]],'Geometry.c':[[11,11],[832,919],[1010,1046]],'Storage.c':[[58,62],[134,141]],'Imaging.h':[[69,73]]},
               binary64_environment=dict(radix=sys.float_info.radix,mant_dig=sys.float_info.mant_dig),
               horizontal=horizontal,vertical=vertical,changed_pixels=differences,changed_fields=fields,
               input_identities=[identity(LAB/n) for n in ['input-freeze.json','source-specs.json','cases.json','expectations.json','config.json']],
               result_outputs_read=False,image_libraries_imported=False,processor_imported=False,
               scope='source-guided arithmetic model for this RGB nearest route; not proof of wheel compiler options or universal nearest semantics')
    write(OUT/'arithmetic-probe.json',probe)
    amendment=dict(revision='image-input-expectations-v2',base_revision='image-input-expectations-v1',
                   base_freeze_sha256=sha((LAB/'input-freeze.json').read_bytes()),
                   base_expectations_sha256=sha((LAB/'expectations.json').read_bytes()),
                   reason='G09: original exact-rational center floor differs from pinned Pillow RGB nearest repeated binary64 addition at x=3. Replace only derived pixel/tensor values and their identities; geometry and all other cases remain unchanged.',
                   probe=identity(OUT/'arithmetic-probe.json'),source_commit=COMMIT,
                   derivation_inputs='frozen authored grid and route; original expected row for unchanged geometry fields',
                   actual_results_used_as_oracle=False,changed_fields=fields,changed_pixels=differences,
                   replacements=[revised])
    write(LAB/'expectations-amendment-v2.json',amendment)
    print(json.dumps(dict(probe=identity(OUT/'arithmetic-probe.json'),amendment=identity(LAB/'expectations-amendment-v2.json'),
                          changed_pixels=differences,horizontal=horizontal),ensure_ascii=False))


if __name__=='__main__': main()
