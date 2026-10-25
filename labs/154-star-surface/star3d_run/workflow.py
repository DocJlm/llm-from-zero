"""Object queue; prediction and grading execute in separate Python processes."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import numpy as np
from star3d.io import load_json,write_json,digest,confined
from .report import summarize

LAB=Path(__file__).resolve().parents[1]

def grading_signature():
    files=list((LAB/'star3d_assets').glob('*.py'))+[LAB/'star3d_run'/x for x in ['workflow.py','metrics.py','report.py','artifacts.py']]
    files += [LAB/'star3d'/x for x in ['geometry.py','render.py','io.py']]
    return hashlib.sha256(json.dumps({p.relative_to(LAB).as_posix():digest(p) for p in sorted(files)},sort_keys=True).encode()).hexdigest()

def export_raw(folder,output):
    from star3d_assets.fieldio import read
    from star3d_assets.mesh import extract,sample_grid,grid_normals
    from star3d_assets.gltf import export
    arrays,identity=read(folder);values=arrays['sdf']
    if not values.min()<0<values.max():return False
    vertices,faces=extract(values)
    def material(p):
        m=sample_grid(arrays['material'],p);z=sample_grid(arrays['star'],p);prob=1/(1+np.exp(-np.clip(z,-80,80)))
        return np.concatenate([m,prob[:,None]],-1)
    export(output,vertices,faces,material,lambda p:grid_normals(values,p),{'kind':'learned_field','field_identity':identity})
    return True

def grade_one(first,second,truth_file,object_id,kind,output):
    from .metrics import views_to_frames,asset_to_frames,compare_frames
    from .artifacts import validate_progress
    from star3d_assets.assess import score
    output=Path(output)
    if output.exists():raise FileExistsError(output)
    objects=load_json(truth_file)['objects'];obj=next(x['parameters'] for x in objects if x['object_id']==object_id)
    for folder in [first,second]:
        state=validate_progress(folder,complete=True)
        if state['kind']!=kind:raise ValueError('Wrong prediction kind')
    output.mkdir(parents=True)
    if kind=='field':
        ok0=export_raw(first,output/'L0');ok1=export_raw(second,output/'L1')
        if not ok0 or not ok1:
            result={'object_id':object_id,'status':'no_surface','joint_success':False,'common_pixel_success':False,'material_error':None,
                    'surface_available':[ok0,ok1],'reason':'At least one predicted field has no zero crossing; retained as failure'}
        else:
            full,_=score(output/'L0/asset.gltf',obj,output/'L1/asset.gltf');write_json(output/'asset-score.json',full)
            common=compare_frames(asset_to_frames(output/'L0/asset.gltf'),obj,asset_to_frames(output/'L1/asset.gltf'))
            write_json(output/'common-score.json',common)
            material=full['materials']['all'];secondary=np.mean([material[k] for k in ['albedo_mae','metal_mae','rough_mae']]) if all(material[k] is not None for k in ['albedo_mae','metal_mae','rough_mae']) else None
            result={'object_id':object_id,'status':'scored','joint_success':full['joint_success'],'common_pixel_success':common['common_pixel_success'],
                    'material_error':float(secondary) if secondary is not None else None}
    else:
        common=compare_frames(views_to_frames(first),obj,views_to_frames(second));write_json(output/'common-score.json',common)
        m=common['linear_material_MAE_5channels']
        result={'object_id':object_id,'status':'scored','joint_success':None,'common_pixel_success':common['common_pixel_success'],
                'material_error':float(np.mean([np.mean(m[:3]),m[3],m[4]])) if m is not None else None,
                'volume_and_topology_available':False}
    write_json(output/'result.json',result)
    if 'torch' in sys.modules:raise RuntimeError('Grading must not import the neural runtime')
    write_json(output/'COMPLETE.json',{'object_id':object_id,'kind':kind,'grading_signature':grading_signature(),
        'raw_progress_sha256':[digest(Path(first)/'progress.json'),digest(Path(second)/'progress.json')],
        'files':{p.relative_to(output).as_posix():digest(p) for p in sorted(output.rglob('*')) if p.is_file()}})
    return result

def run_child(args,log):
    cmd=[sys.executable,'-B','-X','utf8',str(LAB/'run_cli.py'),*map(str,args)]
    proc=subprocess.run(cmd,cwd=LAB,capture_output=True,text=True,encoding='utf8')
    Path(log).write_text(proc.stdout+proc.stderr,'utf8')
    if proc.returncode:raise RuntimeError('Child process failed; see '+str(log))
    return json.loads(proc.stdout.splitlines()[-1])

def evaluate(data,weights,output,split='test',resolution=64,chunk_size=4096,max_objects=None,device='cpu'):
    data=Path(data).resolve();weights=Path(weights).resolve();out=Path(output).resolve()
    if split not in ['val','test','ood']:raise ValueError('Explicit evaluation split required')
    if max_objects is not None and (type(max_objects) is not int or max_objects<0):raise ValueError('Object budget')
    manifest=load_json(data/'manifest.json');descriptor=load_json(str(weights)+'.metadata.json')
    if descriptor['weights_sha256']!=digest(weights) or digest(weights)!=Path(str(weights)+'.sha256').read_text().strip():raise ValueError('Weights mismatch')
    if descriptor['origin']['dataset_manifest_sha256']!=digest(data/'manifest.json'):raise ValueError('Training/evaluation dataset mismatch')
    expected=[x['object_id'] for x in manifest['objects'] if x['split']==split]
    if not expected or len(expected)!=len(set(expected)):raise ValueError('Invalid object manifest')
    # Data integrity is checked before counting anything as a model outcome.
    for rel,sha in manifest['files'].items():
        if digest(confined(data,rel))!=sha:raise ValueError('Dataset corruption: '+rel)
    kind='views' if descriptor['variant']=='independent_views' else 'field'
    identity={'dataset_manifest_sha256':digest(data/'manifest.json'),'weights_sha256':digest(weights),'prediction_signature':descriptor['prediction_signature'],
       'grading_signature':grading_signature(),'split':split,'expected':expected,'kind':kind,'seed':descriptor['origin']['seed'],
       'resolution':resolution,'chunk_size':chunk_size,'device':device}
    if out.exists():
        state=load_json(out/'queue.json')
        if state['identity']!=identity:raise ValueError('Queue identity changed')
    else:
        out.mkdir(parents=True);state={'identity':identity,'completed':[],'next_index':0};write_json(out/'queue.json',state)
    if type(state['next_index']) is not int or state['next_index']!=len(state['completed']) or state['next_index']>len(expected):raise ValueError('Queue cursor inconsistent')
    records=[]
    for i,entry in enumerate(state['completed']):
        if entry['object_id']!=expected[i]:raise ValueError('Queue order/duplicate')
        for rel,sha in entry['files'].items():
            if digest(confined(out,rel))!=sha:raise ValueError('Completed object output changed')
        records.append(load_json(out/entry['result']))
    processed=0;counts={'encoder_calls':0,'query_calls':0,'predict_processes':0,'grading_processes':0}
    while state['next_index']<len(expected) and (max_objects is None or processed<max_objects):
        i=state['next_index'];oid=expected[i];job=out/f'object-{i:04}';job.mkdir(exist_ok=True)
        try:
            for li in range(2):
                result=run_child(['predict','--input',data/'public'/oid/f'L{li}','--weights',weights,'--output',job/f'raw-L{li}',
                        '--resolution',resolution,'--chunk-size',chunk_size,'--device',device],job/f'predict-L{li}.log')
                for k in ['encoder_calls','query_calls']:counts[k]+=result[k]
                counts['predict_processes']+=1
            grade=None;attempt=0
            while (job/f'grade-{attempt:03}').exists():
                candidate=job/f'grade-{attempt:03}';marker=candidate/'COMPLETE.json'
                if marker.exists():
                    meta=load_json(marker)
                    if meta['object_id']!=oid or meta['kind']!=kind or meta['grading_signature']!=identity['grading_signature'] or meta['raw_progress_sha256']!=[digest(job/'raw-L0/progress.json'),digest(job/'raw-L1/progress.json')]:raise ValueError('Grading identity mismatch')
                    for rel,sha in meta['files'].items():
                        if digest(confined(candidate,rel))!=sha:raise ValueError('Grading output corrupt')
                    grade=candidate;break
                attempt+=1
            if grade is None:
                grade=job/f'grade-{attempt:03}'
                record=run_child(['grade','--first',job/'raw-L0','--second',job/'raw-L1','--truth',data/'truth/objects.json',
                        '--object-id',oid,'--kind',kind,'--output',grade],job/f'grade-{attempt:03}.log');counts['grading_processes']+=1
            else:record=load_json(grade/'result.json')
            record['grade_directory']=grade.relative_to(out).as_posix()
        except Exception as error:
            record={'object_id':oid,'status':'runtime_error','joint_success':False,'common_pixel_success':False,'material_error':None,'error':str(error)}
            write_json(job/'runtime-error.json',record)
        record_path=job/'record.json';write_json(record_path,record)
        files={p.relative_to(out).as_posix():digest(p) for p in sorted(job.rglob('*')) if p.is_file()}
        state['completed'].append({'object_id':oid,'result':record_path.relative_to(out).as_posix(),'files':files});state['next_index']+=1
        write_json(out/'queue.json',state);records.append(record);processed+=1
    summary=summarize(expected,records,kind,descriptor['origin']['seed'],split,digest(data/'manifest.json'))
    summary.update(complete=state['next_index']==len(expected),variant=descriptor['variant'],weights_sha256=digest(weights),parameter_sha256=descriptor['parameter_sha256'],
                   counts_this_process=counts,runtime_errors=sum(r['status']=='runtime_error' for r in records))
    write_json(out/'summary.json',summary);return summary
