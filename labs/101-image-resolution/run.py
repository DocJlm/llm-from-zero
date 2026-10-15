"""Run saved Lab101 cases and optional pinned-source comparisons, without model weights."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import shutil
import sys
import traceback

import numpy as np
from PIL import Image,ImageDraw
import PIL

import pipeline

LAB=Path(__file__).resolve().parent
REPO=LAB.parents[1]


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def file_id(path,root):return dict(path=path.relative_to(root).as_posix(),bytes=path.stat().st_size,sha256=sha(path))


def compare(expected,actual,location=''):
    differences=[]
    if isinstance(expected,dict):
        if not isinstance(actual,dict):return [dict(path=location,expected=expected,actual=actual)]
        for key,value in expected.items():
            if key=='reference':continue
            if key not in actual:differences.append(dict(path=location+'/'+key,error='missing'))
            else:differences+=compare(value,actual[key],location+'/'+key)
    elif expected!=actual:differences.append(dict(path=location,expected=expected,actual=actual))
    return differences


def verify_upstream(case,result,array,backend,assets):
    checks=[];kind=case['kind'];p=case['input']
    def check(name,condition,detail):
        checks.append(dict(name=name,passed=bool(condition),detail=detail))
    if kind=='qwen_geometry' and result['status']=='ok':
        actual=backend.geometry(p)
        check('pinned_smart_resize',actual==[result['height'],result['width']],actual)
    elif kind=='qwen_geometry' and result.get('code')=='resize_budget_exceeded':
        actual=backend.geometry(p)
        check('pinned_budget_overshoot_then_outer_rejection',actual==[result['detail']['height'],result['detail']['width']],actual)
    elif kind=='internvl_geometry':
        h,w=p['height'],p['width'];y,x,c=np.indices((h,w,3))
        image=Image.fromarray(((17*y+11*x+53*c)%251).astype(np.uint8))
        original=backend.dynamic(image,max_num=p['max_tiles'],use_thumbnail=p['thumbnail'])
        authored=pipeline.internvl_views(image,result)
        check('pinned_dynamic_preprocess_pixels',len(original)==len(authored) and all(
            a.tobytes()==b.tobytes() and a.size==b.size for a,b in zip(original,authored)),
            dict(views=len(original),pixel_hashes=[hashlib.sha256(a.tobytes()).hexdigest() for a in original]))
    elif kind=='patches':
        actual=backend.patches([assets.open(k) for k in p['images']])
        check('pinned_image_processor_coordinate_values',np.array_equal(actual,array),dict(values=int(array.size)))
    elif kind=='merge':
        actual,warnings=backend.merge(p)
        check('pinned_pixel_shuffle',np.array_equal(actual,array),dict(shape=list(actual.shape),warnings=warnings))
    elif kind=='positions':
        actual,delta=backend.positions(p)
        check('pinned_get_rope_index',actual==result['positions'] and delta==result['delta'],dict(delta=delta))
    elif kind=='input_contract' and result['status']=='ok':
        check('real_processor_was_used',len(result['input_ids'])==result['input_tokens'],dict(model_revision=backend.metadata['model_revision']))
        if case['id']=='B01':
            reference=read(LAB/'token-reference.json')
            check('prior_exact_tokenizer_reference',result['input_ids']==reference['input_ids'] and result['prompt']==reference['prompt'],52)
    return checks


def render_routes(output,assets):
    folder=output/'views';folder.mkdir()
    records=[]
    for key in ['card-a','card-b']:
        image=assets.open(key)
        for label,budget in [('fixed-budget',50176),('dynamic-budget',200704)]:
            plan=pipeline.qwen_geometry(image.height,image.width,784,budget)
            view=image.resize((plan['width'],plan['height']),Image.Resampling.BICUBIC)
            path=folder/f'{key}-{label}.png';view.save(path)
            records.append(dict(image_id=key,route=label,file=file_id(path,output),geometry=plan,
                requested_max_pixels=budget,group=assets.records[key]['group'],split=assets.records[key]['split']))
        plan=pipeline.internvl_geometry(image.width,image.height)
        for i,view in enumerate(pipeline.internvl_views(image,plan)):
            path=folder/f'{key}-tile-{i}.png';view.save(path)
            records.append(dict(image_id=key,route='internvl-tiles',view_index=i,is_thumbnail=i==plan['thumbnail_index'],
                file=file_id(path,output),geometry=plan,group=assets.records[key]['group'],split=assets.records[key]['split']))
    # Display-only comparison sheet; font is not an experimental OCR input.
    sheet=Image.new('RGB',(1000,900),'white');draw=ImageDraw.Draw(sheet)
    specs=[('card-a',0),('card-b',450)]
    for key,top in specs:
        for col,label in enumerate(['original','fixed-budget','dynamic-budget','tile-detail']):
            if label=='original':im=assets.open(key)
            elif label=='tile-detail':
                im=Image.open(folder/f'{key}-tile-1.png').convert('RGB')
            else:im=Image.open(folder/f'{key}-{label}.png').convert('RGB')
            im.thumbnail((230,400),Image.Resampling.NEAREST)
            draw.text((col*250+10,top+10),f'{key} / {label}',fill='black')
            sheet.paste(im,(col*250+10,top+38))
    sheet.save(folder/'comparison.png')
    write(output/'view-manifest.json',dict(records=records,comparison=file_id(folder/'comparison.png',output),
        caveat='Display sheet rescales for viewing only. Full native route PNGs are saved individually; no OCR score.'))
    return len(records)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',required=True)
    parser.add_argument('--suite',choices=['all','geometry'],default='all')
    parser.add_argument('--case',action='append',default=[])
    parser.add_argument('--model-files',type=Path)
    parser.add_argument('--verify-upstream',action='store_true')
    args=parser.parse_args()
    output=Path(args.output)
    if not output.is_absolute():output=LAB/output
    output=output.resolve()
    if not output.is_relative_to(LAB/'results') or output==LAB/'results':
        parser.error('--output must be a new child directory of this lab results/')
    if output.exists():parser.error('Output already exists; choose a new directory.')
    frozen=read(LAB/'input-freeze.json')
    for item in frozen['files']:
        path=REPO/item['path']
        if path.stat().st_size!=item['bytes'] or sha(path)!=item['sha256']:
            raise RuntimeError('Frozen input changed: '+item['path'])
    all_cases=read(LAB/'cases.json')
    allowed=[c for c in all_cases if args.suite=='all' or c['kind']!='input_contract']
    if args.case:
        if not set(args.case)<={c['id'] for c in allowed}:parser.error('Unknown or excluded --case')
        allowed=[c for c in allowed if c['id'] in args.case]
    output.mkdir(parents=True)
    for item in frozen['files']:
        source=REPO/item['path'];dest=output/'input-copy'/source.relative_to(LAB)
        dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest)
    shutil.copyfile(LAB/'input-freeze.json',output/'input-copy/input-freeze.json')
    (output/'source-copy').mkdir()
    for filename in ['pipeline.py','upstream.py','run.py','requirements.txt']:
        shutil.copyfile(LAB/filename,output/'source-copy'/filename)
    report=dict(created_utc=datetime.now(timezone.utc).isoformat(),status='running',suite=args.suite,
        full_matrix=len(allowed)==len(all_cases),selected_cases=[c['id'] for c in allowed],results=[],
        python=sys.version,packages=dict(numpy=np.__version__,pillow=PIL.__version__),
        model_weights=False,model_generation=False,gpu_used=False,video_processed=False)
    try:
        backend=None
        if any(c['kind']=='input_contract' for c in allowed) or args.verify_upstream:
            from upstream import Backend
            backend=Backend(REPO,args.model_files,with_internvl=args.verify_upstream)
            report['backend']=backend.metadata
        assets=pipeline.Assets(LAB)
        # Compute actual traces first; the processing layer has no access to expected results.
        computed=[]
        for case in allowed:
            trace,array=pipeline.execute(case,assets,backend)
            case_dir=output/'cases'/case['id'];case_dir.mkdir(parents=True)
            write(case_dir/'trace.json',trace)
            if array is not None:np.save(case_dir/'actual.npy',array,allow_pickle=False)
            comparisons=verify_upstream(case,trace,array,backend,assets) if args.verify_upstream else []
            computed.append((case,trace,array,comparisons))
        expected=read(LAB/'expectations.json')
        with np.load(LAB/'reference-arrays.npz',allow_pickle=False) as references:
            for case,trace,array,comparisons in computed:
                target=expected[case['id']];diff=compare(target,trace)
                if 'reference' in target and not np.array_equal(array,references[target['reference']]):
                    diff.append(dict(path='/array',error='reference_mismatch'))
                item=dict(id=case['id'],passed=not diff and all(c['passed'] for c in comparisons),
                    expected_status=target['status'],actual_status=trace['status'],differences=diff,upstream=comparisons)
                report['results'].append(item)
        if not args.case:report['native_route_views']=render_routes(output,assets)
        report['status']='passed' if all(r['passed'] for r in report['results']) else 'failed'
        report['passed_cases']=sum(r['passed'] for r in report['results'])
        report['observed_rejections']=sum(r['actual_status']=='rejected' for r in report['results'])
        report['upstream_checks']=sum(len(r['upstream']) for r in report['results'])
    except Exception as error:
        report['status']='failed'
        report['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc())
    write(output/'report.json',report)
    files=sorted(p for p in output.rglob('*') if p.is_file())
    write(output/'manifest.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),files=[file_id(p,output) for p in files]))
    print(json.dumps(dict(status=report['status'],cases=len(report['results']),passed=report.get('passed_cases'),
        full_matrix=report['full_matrix'],upstream_checks=report.get('upstream_checks'),report=str(output/'report.json'),
        failure=report.get('failure')),ensure_ascii=False))
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
