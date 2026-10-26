from pathlib import Path,PurePosixPath
import hashlib,json,subprocess,sys,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/113-unified-multimodal/seed-vision-v1'
sys.path.insert(0,str(L));from cases import SOURCE_FILES
subprocess.run([sys.executable,'-B',str(L/'verify_saved.py'),str(L/'reference-run')],check=True)
files=SOURCE_FILES+['reference-run/results.json','reference-run/manifest.json'];records={}
for name in files:
    raw=(L/name).read_bytes();records[name]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
manifest=(json.dumps({'schema':'seed-vision-package-v1','scope':'original standard-library companion, no upstream snapshots',
                     'files':records},ensure_ascii=False,indent=2)+'\n').encode('utf-8')
p=D/'package-v2/seed-vision-v1.zip';p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists()
with zipfile.ZipFile(p,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for name in files+['package-manifest.json']:
        info=zipfile.ZipInfo(name,(2026,10,27,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(info,manifest if name=='package-manifest.json' else (L/name).read_bytes())
dest=R/'docs/public/labs/seed-vision/seed-vision-v1.zip';dest.parent.mkdir(parents=True,exist_ok=True)
assert dest.read_bytes()==(D/'package/seed-vision-v1.zip').read_bytes()
with dest.open('wb') as f:f.write(p.read_bytes())
restore=D/'restored-package-v2';restore.mkdir()
with zipfile.ZipFile(p) as z:
    assert len(z.namelist())==12 and set(z.namelist())==set(files+['package-manifest.json'])
    for name in z.namelist():
        assert not PurePosixPath(name).is_absolute() and '..' not in PurePosixPath(name).parts and '\\' not in name
        out=restore/name;out.parent.mkdir(parents=True,exist_ok=True)
        with out.open('xb') as f:f.write(z.read(name))
        if name in records:assert hashlib.sha256(out.read_bytes()).hexdigest()==records[name]['sha256']
subprocess.run([sys.executable,'-B','verify_saved.py','reference-run'],cwd=restore,check=True)
subprocess.run([sys.executable,'-B','run.py','--out','outputs/restore-check'],cwd=restore,check=True)
subprocess.run([sys.executable,'-B','verify_saved.py','outputs/restore-check'],cwd=restore,check=True)
row={'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
     'members':12,'manifest_members':11,'source_and_public_identical':p.read_bytes()==dest.read_bytes(),
     'isolated_restore_and_fresh_run_passed':True,'upstream_materials_bundled':False}
with (D/'package-check-v2.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(row,f,indent=2);f.write('\n')
print(json.dumps(row))
