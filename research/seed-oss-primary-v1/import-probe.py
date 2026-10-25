import faulthandler,time
faulthandler.enable();faulthandler.dump_traceback_later(30,repeat=True)
start=time.monotonic();print('before torch import',flush=True)
import torch
print('torch imported',torch.__version__,time.monotonic()-start,flush=True)
from transformers import AutoTokenizer,GenerationConfig,SeedOssConfig,SeedOssForCausalLM
print('transformers imports complete',time.monotonic()-start,flush=True)
faulthandler.cancel_dump_traceback_later()
