from pathlib import Path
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
