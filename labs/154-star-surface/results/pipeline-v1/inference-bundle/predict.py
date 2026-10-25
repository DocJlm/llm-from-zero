from pathlib import Path
import sys,socket,json
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
def blocked(*args,**kwargs):raise PermissionError("Network disabled for diagnostic inference")
socket.socket.connect=blocked
socket.socket.connect_ex=blocked
socket.create_connection=blocked
socket.getaddrinfo=blocked
denied=False
try:
    socket.create_connection(("127.0.0.1",9))
except PermissionError:denied=True
assert denied
from star3d.infer import run
import star3d
result=run(root/sys.argv[1],root/"model.pt",root/sys.argv[2],resolution=16,chunk_size=1024,max_chunks=int(sys.argv[3]) if len(sys.argv)>3 else None)
assert Path(star3d.__file__).resolve().is_relative_to(root)
assert not (root/"truth").exists()
result.update(package_source=str(Path(star3d.__file__).resolve()),network_socket_denial_test=True,truth_directory_absent=True)
print(json.dumps(result))
