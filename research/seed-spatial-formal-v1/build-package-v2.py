from pathlib import Path,PurePosixPath
import hashlib,json,subprocess,sys,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/155-doorway-world/seed-spatial-v1'
sys.path.insert(0,str(L));from common import SOURCE_FILES,OUTPUT_FILES,identity
subprocess.run([sys.executable,'-B',str(L/'verify_saved.py'),str(L/'reference-run')],check=True)
names=SOURCE_FILES+['reference-run/'+x for x in OUTPUT_FILES+['manifest.json']]
records={name:identity(L/name) for name in names}
payload=(json.dumps({'schema':'seed-spatial-package-v1','files':records,'upstream_materials_bundled':False},indent=2)+'\n').encode()
zip_path=D/'package-v2/seed-spatial-v1.zip';zip_path.parent.mkdir()
with zipfile.ZipFile(zip_path,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
    for name in names+['package-manifest.json']:
        info=zipfile.ZipInfo(name,(2026,10,27,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
        archive.writestr(info,payload if name=='package-manifest.json' else (L/name).read_bytes())
dest=R/'docs/public/labs/seed-spatial/seed-spatial-v1.zip';dest.parent.mkdir(parents=True,exist_ok=True)
with dest.open('wb') as f:f.write(zip_path.read_bytes())
restored=D/'restored-package-v2';restored.mkdir()
with zipfile.ZipFile(zip_path) as archive:
    assert len(archive.namelist())==17 and set(archive.namelist())==set(names+['package-manifest.json'])
    for name in archive.namelist():
        assert not PurePosixPath(name).is_absolute() and '..' not in PurePosixPath(name).parts and '\\' not in name
        path=restored/name;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(archive.read(name))
        if name in records:assert identity(path)==records[name]
for command in [['verify_saved.py','reference-run'],['run.py','--out','outputs/fresh'],['verify_saved.py','outputs/fresh']]:
    subprocess.run([sys.executable,'-B','-X','utf8',*command],cwd=restored,check=True)
row={'passed':True,'path':zip_path.relative_to(R).as_posix(),**identity(zip_path),'members':17,'manifest_files':16,
     'source_public_equal':zip_path.read_bytes()==dest.read_bytes(),'isolated_restore_and_fresh_run_passed':True,
     'upstream_materials_bundled':False,'model_calls':0}
with (D/'package-check-v2.json').open('x',encoding='utf-8') as f:json.dump(row,f,indent=2);f.write('\n')
print(json.dumps(row))
