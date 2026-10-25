import contextlib
import hashlib
import math
import os
from pathlib import Path
from doorway_world.io import digest,json_bytes,read_json,write_json,confined

LAB=Path(__file__).resolve().parents[1]

def process_identity(pid):
    """Read a live OS process identity; a receipt alone never proves liveness."""
    if os.name=='nt':
        import ctypes
        from ctypes import wintypes
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];kernel.OpenProcess.restype=wintypes.HANDLE
        kernel.GetProcessTimes.argtypes=[wintypes.HANDLE,*([ctypes.POINTER(wintypes.FILETIME)]*4)]
        kernel.WaitForSingleObject.argtypes=[wintypes.HANDLE,wintypes.DWORD];kernel.WaitForSingleObject.restype=wintypes.DWORD
        kernel.CloseHandle.argtypes=[wintypes.HANDLE]
        handle=kernel.OpenProcess(0x100000|0x1000,False,pid)
        if not handle:
            if ctypes.get_last_error()==87:return None
            raise OSError(ctypes.get_last_error(),'Cannot inspect recorded process')
        try:
            wait=kernel.WaitForSingleObject(handle,0)
            if wait==0:return None
            if wait!=258:raise OSError('Process wait state unavailable')
            times=[wintypes.FILETIME() for _ in range(4)]
            if not kernel.GetProcessTimes(handle,*[ctypes.byref(t) for t in times]):raise OSError('Process creation identity unavailable')
            return {'pid':pid,'started':(times[0].dwHighDateTime<<32)|times[0].dwLowDateTime}
        finally:kernel.CloseHandle(handle)
    path=Path('/proc')/str(pid)/'stat'
    if not path.exists():return None
    fields=path.read_text().rsplit(')',1)[1].split()
    return None if fields[0]=='Z' else {'pid':pid,'started':int(fields[19])}

def key(value):return hashlib.sha256(json_bytes(value)).hexdigest()

def source_signature():
    files=[p for folder in ['doorway_world','doorway_assets','doorway_run'] for p in (LAB/folder).glob('*.py')]
    files += [LAB/n for n in ['cli.py','asset_cli.py','run_cli.py']]
    return key({p.relative_to(LAB).as_posix():digest(p) for p in sorted(files)})

def inventory(root):
    root=Path(root)
    return {p.relative_to(root).as_posix():digest(p) for p in sorted(root.rglob('*')) if p.is_file() and p.name!='COMPLETE.json'}

def read_receipt(root,identity):
    root=Path(root);receipt=read_json(root/'COMPLETE.json')
    if receipt['identity']!=identity:raise ValueError('Cached stage identity differs')
    if receipt['files']!=inventory(root):raise ValueError('Cached stage file inventory or bytes changed')
    for rel,sha in receipt['files'].items():
        if digest(confined(root,rel))!=sha:raise ValueError('Cached stage changed')
    return receipt

@contextlib.contextmanager
def writer_lock(root):
    """OS-owned lock: a terminated writer releases it even if the file remains."""
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    with (root/'writer.lock').open('a+b') as handle:
        if handle.seek(0,2)==0:handle.write(b'0');handle.flush()
        handle.seek(0)
        if os.name=='nt':
            import msvcrt
            try:msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
            except OSError as e:raise RuntimeError('Another workflow writer holds the OS lock') from e
        else:
            import fcntl
            try:fcntl.flock(handle.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            except OSError as e:raise RuntimeError('Another workflow writer holds the OS lock') from e
        try:yield
        finally:
            handle.seek(0)
            if os.name=='nt':msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)
            else:fcntl.flock(handle.fileno(),fcntl.LOCK_UN)

def dataset(data):
    data=Path(data);manifest=read_json(data/'manifest.json')
    if manifest['format']!='doorway-data-v1':raise ValueError('Data format')
    expected={r['path'] for r in manifest['files']}
    if len(expected)!=len(manifest['files']):raise ValueError('Duplicate manifest file')
    if expected|{'manifest.json'}!={p.relative_to(data).as_posix() for p in data.rglob('*') if p.is_file()}:raise ValueError('Data file inventory changed')
    for row in manifest['files']:
        p=confined(data,row['path'])
        if p.stat().st_size!=row['bytes'] or digest(p)!=row['sha256']:raise ValueError('Data corruption: '+row['path'])
    index=read_json(data/'truth/index.json');groups={};worlds=set()
    for row in index['worlds']:
        if row['world'] in worlds:raise ValueError('Duplicate world')
        worlds.add(row['world']);groups.setdefault(row['group'],[]).append(row)
        for field in ['single','dual','target']:
            if row[field] not in expected:raise ValueError('World file outside manifest')
    for pair in groups.values():
        if len(pair)!=2 or sorted(r['branch'] for r in pair)!=[0,1] or len({r['split'] for r in pair})!=1:raise ValueError('Incomplete or cross-split layout pair')
        if pair[0]['parameters']!=pair[1]['parameters'] or digest(data/pair[0]['single'])!=digest(data/pair[1]['single']):raise ValueError('Pair does not share parameters/C0')
    if manifest['groups']!=len(groups) or manifest['worlds']!=len(worlds) or index['profile']!=manifest['profile']:raise ValueError('Data counts/profile')
    return manifest,index

def plan(data,split,mode):
    if split not in ['validation','test','OOD'] or mode not in ['single','dual']:raise ValueError('Explicit split and observation mode required')
    manifest,index=dataset(data)
    rows=sorted((r for r in index['worlds'] if r['split']==split),key=lambda r:(r['group'],r['branch']))
    if not rows:raise ValueError('Split has no worlds in this dataset')
    expected=[{k:r[k] for k in ['world','group','branch','ood_factor']} for r in rows]
    targets={'format':'doorway-target-cameras-v1','size':[96,64],'units':'metres',
             'views':[{'id':n,'K':index['K'],'c2w':index['c2w'][i]} for i,n in enumerate(index['camera_ids']) if not n.startswith('T')]}
    return {'data_manifest_sha256':digest(Path(data)/'manifest.json'),'profile':manifest['profile'],'split':split,'mode':mode,
            'expected':expected,'layout_pairs':len(rows)//2,'worlds':len(rows),
            'unique_input_hashes':len({digest(Path(data)/r[mode]) for r in rows}),'targets':targets},rows

def selected_run(run,data_hash,profile):
    run=Path(run);cfg=read_json(run/'config.json');result=read_json(run/'result.json');weights=run/'best-model.pt'
    budget={'diagnostic':12,'cpu-v1':4000,'gpu-scaled-v1':20000}[profile]
    if cfg['profile']!=profile or result['profile']!=profile or result['manifest_sha256']!=data_hash:raise ValueError('Training/evaluation dataset or profile mismatch')
    if cfg['model'] not in ['M','S','V'] or cfg['model']!=result['model'] or type(cfg['seed']) is not int:raise ValueError('Model/seed')
    if cfg['steps']!=budget or result['step']!=budget:raise ValueError('Only a terminal selected checkpoint may enter this queue')
    status='diagnostic_complete' if profile=='diagnostic' else 'budget_complete'
    if result['status']!=status or result['full_learning_budget_completed']!=(profile!='diagnostic'):raise ValueError('Training completion label')
    own=key({p.name:digest(p) for p in sorted((LAB/'doorway_world').glob('*.py'))})
    if result['source']!=own:raise ValueError('Training source signature changed')
    sha=digest(weights)
    if sha!=result['best_weights_sha256'] or Path(str(weights)+'.sha256').read_text('ascii').strip()!=sha:raise ValueError('Selected weights hash mismatch')
    best=result['best']
    if type(best['step']) is not int or not 0<=best['step']<=budget or not math.isfinite(best['score']):raise ValueError('Selected checkpoint metadata')
    return {'model':cfg['model'],'seed':cfg['seed'],'profile':profile,'weights_sha256':sha,
            'selected_step':best['step'],'validation_score':best['score'],'parameter_sha256':result['selected_model_tensor_sha256'],
            'data_manifest_sha256':data_hash,'full_learning_budget_completed':profile!='diagnostic'},weights
