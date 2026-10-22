from pathlib import Path
import os,sys,types,importlib.util
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax01-primary-v1/hf-vl'
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',HF_HOME=str(R/'.references/minimax01-vision-v1/empty-hf-home'),LEGACY_PROCESSING='1',PROCESSOR_FOR_VLLM='0')
# Use the existing 4.57.3 environment for these historical processor APIs.
pkg=types.ModuleType('minimax_vl_fixture');pkg.__path__=[str(C)];sys.modules[pkg.__name__]=pkg
def load(name):
 fullname=pkg.__name__+'.'+name
 if fullname in sys.modules:return sys.modules[fullname]
 spec=importlib.util.spec_from_file_location(fullname,C/(name+'.py'));mod=importlib.util.module_from_spec(spec);sys.modules[fullname]=mod;spec.loader.exec_module(mod);return mod
