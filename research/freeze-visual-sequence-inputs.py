"""Check Lab98 declaration consistency and freeze it before implementation."""
import ast
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/98-visual-sequence'


def sha(raw):return hashlib.sha256(raw).hexdigest()
def identity(path,relative=ROOT):
    raw=path.read_bytes();return dict(path=path.relative_to(relative).as_posix(),bytes=len(raw),sha256=sha(raw))
def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8')
def write(path,value):
    with path.open('xb') as f:f.write(encoded(value))


def finite_tree(value):
    if isinstance(value,dict):
        for v in value.values():finite_tree(v)
    elif isinstance(value,list):
        for v in value:finite_tree(v)
    elif isinstance(value,float):assert math.isfinite(value)


def main():
    freeze=LAB/'input-freeze.json'
    assert not freeze.exists() and not (LAB/'pipeline.py').exists() and not (LAB/'run.py').exists()
    assert not (LAB/'results').exists()
    cases=json.loads((LAB/'cases.json').read_bytes());expectations=json.loads((LAB/'expectations.json').read_bytes())['cases']
    spatial=json.loads((LAB/'spatial-expectations.json').read_bytes())['cases']
    assert len(cases)==len(expectations)==63
    assert [r['case_id'] for r in cases]==[r['case_id'] for r in expectations]
    by_case={r['case_id']:r for r in cases};by_space={r['case_id']:r for r in spatial}
    assert len(by_case)==63 and len(by_space)==33
    successful=[r for r in expectations if r['status']=='completed'];rejected=[r for r in expectations if r['status']=='rejected']
    assert len(successful)==43 and len(rejected)==20
    finite_tree(expectations);finite_tree(spatial)
    source_entries=json.loads((LAB/'sources.json').read_bytes());assert len(source_entries)==15
    for row in source_entries:
        info=identity(LAB/row['path'],LAB);assert info=={k:row[k] for k in ['path','bytes','sha256']}
    nf=next(r for r in source_entries if r['id']=='nonfinite')
    parsed=json.loads((LAB/nf['path']).read_bytes())
    assert math.isinf(parsed['images'][0][0][0][0]) and b'1e400' in (LAB/nf['path']).read_bytes()
    checked_images=0;attention_rows=0;position_values=0
    for answer in successful:
        case=by_case[answer['case_id']]
        if case['kind']=='position':
            h,w=case['params']['target'];assert len(answer['grid_rational'])==h
            for y,row in enumerate(answer['grid_rational']):
                assert len(row)==w
                sy=Fraction(y,h-1) if h>1 else Fraction(1,2)
                for x,values in enumerate(row):
                    sx=Fraction(2*x,w-1) if w>1 else Fraction(1)
                    assert list(map(Fraction,values))==[8*sy,8*sx,8*sy*sx,4*(sy-sx)]
                    position_values+=4
            assert answer['cls_rational']==['1/8','-1/8','1/4','-1/4']
        if case['kind']!='vision':continue
        p=case['params'];ph,pw=p['patch'];geometry=by_space[case['case_id']]['images']
        assert len(answer['images'])==len(geometry)
        for image,space in zip(answer['images'],geometry):
            checked_images+=1;gh,gw=image['grid_size'];count=gh*gw
            assert space['patch_matrix_shape']==[count,ph*pw*3]
            assert space['structured_patch_shape']==[gh,gw,ph,pw,3]
            assert len(image['patches_rational'])==len(image['projection_rational'])==count
            assert all(len(row)==ph*pw*3 for row in image['patches_rational'])
            assert all(len(row)==4 for row in image['projection_rational'])
            assert len(space['pixel_valid'])==gh*ph and all(len(row)==gw*pw for row in space['pixel_valid'])
            for i,valid in enumerate(image['patch_valid']):
                gy,gx=divmod(i,gw)
                real=sum(space['pixel_valid'][gy*ph+dy][gx*pw+dx] for dy in range(ph) for dx in range(pw))
                assert Fraction(image['coverage_rational'][i])==Fraction(real,ph*pw)
                assert valid==(real>0)
            if p['stop_after']=='projection':continue
            length=count+int(p['sequence']['cls'])
            for name in ['content_rational','positions_rational','sequence_rational']:
                assert len(image[name])==length and all(len(row)==4 for row in image[name])
            for c,pos,out in zip(image['content_rational'],image['positions_rational'],image['sequence_rational']):
                assert [Fraction(a)+Fraction(b) for a,b in zip(c,pos)]==list(map(Fraction,out))
            patch_ids=image['sequence_patch_indices'];validity=image['sequence_valid']
            assert len(patch_ids)==len(validity)==length
            for index,valid in zip(patch_ids,validity):assert valid==(True if index is None else image['patch_valid'][index])
            if p['stop_after']!='encoder':continue
            assert len(image['encoder'])==2 and len(image['encoded'])==length
            for layer in image['encoder']:
                assert len(layer['heads'])==p['encoder']['heads']
                for head in layer['heads']:
                    assert len(head['scores'])==len(head['probabilities'])==length
                    for i,row in enumerate(head['probabilities']):
                        attention_rows+=1;assert len(row)==length and abs(math.fsum(row)-1)<1e-12
                        for j,value in enumerate(row):
                            assert 0<=value<=1
                            allowed=image['attention_key_valid'][j] and (not p['encoder']['causal'] or j<=i)
                            if not allowed:assert value==0
            assert len(image['pooled'])==4 and len(image['logits'])==3
    author=ROOT/'research/author-visual-sequence-inputs.py';reference=ROOT/'research/visual_sequence_scalar_reference.py';spatial_author=ROOT/'research/author-visual-sequence-spatial.py'
    declarations=json.loads((ROOT/'research/visual-sequence-declaration-check-v1.json').read_bytes())
    assert declarations['author_source_sha256']==identity(author)['sha256']
    assert declarations['reference_source_sha256']==identity(reference)['sha256']
    imports={}
    for path in [author,reference,spatial_author]:
        names=[]
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
            if isinstance(node,ast.Import):names.extend(a.name for a in node.names)
            elif isinstance(node,ast.ImportFrom):names.append(node.module)
        assert not any(n.split('.')[0] in ['numpy','PIL','torch','jax','flax','pipeline','run'] for n in names)
        imports[path.name]=sorted(set(names))
    files=[identity(p,LAB) for p in sorted(LAB.rglob('*')) if p.is_file() and p.name!='README.md']
    assert len(files)==27,len(files)
    manifest_raw=json.dumps(files,sort_keys=True,separators=(',',':')).encode('utf-8')
    record=dict(version='visual-sequence-inputs-v1',phase='declared_before_NumPy_processor',files=files,
                manifest_sha256=sha(manifest_raw),authors=[identity(p) for p in [author,reference,spatial_author]],
                declaration_check=identity(ROOT/'research/visual-sequence-declaration-check-v1.json'),
                counts=dict(cases=63,expected_completed=43,expected_rejected=20,source_files=15,vision_cases=33,vision_images=38),
                excluded_mutable_files=['README.md'],processor_exists=False,processor_runs=0,upstream_models_run=0)
    write(freeze,record)
    acceptance=dict(status='input_and_oracle_freeze_checked_not_runtime_acceptance',freeze=identity(freeze),
                    manifest_sha256=record['manifest_sha256'],files=len(files),counts=record['counts'],
                    declaration_checks=22,spatial_images_checked=checked_images,encoder_attention_rows_checked=attention_rows,
                    independent_position_scalar_values_checked=position_values,oracle_imports=imports,
                    malformed_numeric_source_verified=True,processor_exists=False,processor_runs=0,
                    execution_evidence=dict(author='40700c',spatial_author='cb0f77'),
                    not_proven=['NumPy implementation correctness','independent review','1602 chapter or website acceptance'])
    write(ROOT/'research/visual-sequence-freeze-acceptance-v1.json',acceptance)
    print(json.dumps(dict(freeze=acceptance['freeze'],files=len(files),manifest_sha256=record['manifest_sha256'],
                          cases=63,spatial_images=checked_images,attention_rows=attention_rows,position_values=position_values),ensure_ascii=False))


if __name__=='__main__':main()
