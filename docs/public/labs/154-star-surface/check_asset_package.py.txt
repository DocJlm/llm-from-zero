import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile
import numpy as np
from star3d.io import write_json,digest
from view_asset import render

LAUNCHER='''from pathlib import Path
import sys,socket,runpy
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
def deny(*a,**k):raise PermissionError("Network disabled")
socket.socket.connect=deny;socket.socket.connect_ex=deny;socket.create_connection=deny;socket.getaddrinfo=deny
try:socket.create_connection(("127.0.0.1",9))
except PermissionError:pass
else:raise AssertionError("Network guard inactive")
assert not (root/"truth").exists() and not (root/"star3d/geometry.py").exists()
sys.argv=[str(root/"view_asset.py"),"--asset",str(root/"asset/asset.gltf"),"--output",str(root/"output")]
runpy.run_path(str(root/"view_asset.py"),run_name="__main__")
for name in ["star3d_assets.gltf","star3d_assets.spatial","star3d.render"]:
    assert Path(sys.modules[name].__file__).resolve().is_relative_to(root)
assert "star3d.geometry" not in sys.modules and "torch" not in sys.modules
print("Package imports confined; no generator or neural runtime imported")
'''

def main(output):
    lab=Path(__file__).resolve().parent;out=Path(output).resolve()
    if out.exists():raise FileExistsError(out)
    out.mkdir(parents=True);source=lab/'results/asset-controls-v1/oracle/L0';render(source/'asset.gltf',out/'in-place')
    bundle=out/'bundle';bundle.mkdir();(bundle/'star3d').mkdir();(bundle/'star3d_assets').mkdir()
    for name in ['__init__.py','io.py','render.py']:shutil.copy2(lab/'star3d'/name,bundle/'star3d'/name)
    for name in ['__init__.py','gltf.py','mesh.py','spatial.py']:shutil.copy2(lab/'star3d_assets'/name,bundle/'star3d_assets'/name)
    shutil.copy2(lab/'view_asset.py',bundle/'view_asset.py');shutil.copytree(source,bundle/'asset');(bundle/'run.py').write_text(LAUNCHER,'utf8')
    (bundle/'README.txt').write_text('Requires existing Python + NumPy + Pillow. Run: python -B -I run.py\nRenders only the analytic positive-control asset, not a neural generation. No truth data or pretrained weights included.\n','utf8')
    files={p.relative_to(bundle).as_posix():digest(p) for p in sorted(bundle.rglob('*')) if p.is_file()}
    write_json(bundle/'CONTENTS.json',{'files':files,'kind':'analytic_control_asset_and_minimal_viewer','project_source_required':False,'generator_or_model_included':False})
    external=Path(tempfile.mkdtemp(prefix='llm-zero-star154-assets-')).resolve();assert not external.is_relative_to(lab.parents[1])
    shutil.copytree(bundle,external,dirs_exist_ok=True)
    before={p.name:digest(p) for p in (external/'asset').iterdir()}
    for p in (external/'asset').iterdir():p.chmod(0o444)
    proc=subprocess.run([sys.executable,'-B','-I',str(external/'run.py')],cwd=external,capture_output=True,text=True,encoding='utf8')
    (out/'external.log').write_text(proc.stdout+proc.stderr,'utf8');assert proc.returncode==0,proc.stderr
    assert before=={p.name:digest(p) for p in (external/'asset').iterdir()}
    with np.load(out/'in-place/render.npz',allow_pickle=False) as a,np.load(external/'output/render.npz',allow_pickle=False) as b:
        assert set(a.files)==set(b.files)
        for key in a.files:assert np.array_equal(a[key],b[key],equal_nan=True),key
    shutil.copytree(external/'output',out/'outside')
    with zipfile.ZipFile(out/'asset-package.zip','x',compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted(bundle.rglob('*')):
            if p.is_file():z.write(p,p.relative_to(bundle))
    with zipfile.ZipFile(out/'asset-package.zip') as z:assert z.testzip() is None
    result={'passed':True,'external_directory':str(external),'asset_files_unchanged':True,'render_arrays_bitwise_equal':True,
      'camera_light_combinations':40,'generator_imported':False,'torch_imported':False,'python_socket_block_checked':True,
      'OS_sandbox_claim':False,'existing_runtime_dependencies_reused':True,'zip_sha256':digest(out/'asset-package.zip'),
      'scope':'analytic positive-control asset package, not trained quality or general third-party render equivalence'}
    write_json(out/'checks.json',result);print(json.dumps(result))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);main(p.parse_args().output)
