import argparse,sys,platform,importlib.metadata
from common import new_output,write,source_identity
p=argparse.ArgumentParser();p.add_argument('--device',choices=['cpu'],default='cpu');p.add_argument('--out',required=True);a=p.parse_args();packages={}
for name in ['numpy','torch']:
 try:packages[name]=importlib.metadata.version(name)
 except importlib.metadata.PackageNotFoundError:packages[name]=None
result={'python':sys.version,'platform':platform.platform(),'device':'cpu','stdlib_core':True,'optional_neural_packages':packages,'torch_imported':False,'cuda_probed':False,'source_sha256':source_identity(),'note':'Core runs without numpy/torch. Neural and CUDA stages are not implemented in this core edition.'};out=new_output(a.out);write(out/'environment.json',result);print(result)
