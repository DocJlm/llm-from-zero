"""Check one-member Gloo on CPU, without a training update or inherited overrides."""
from datetime import timedelta
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory

for key in ("GLOO_DEVICE_TRANSPORT", "GLOO_SOCKET_IFNAME", "GLOO_SOCKET_FAMILY"):
    os.environ.pop(key, None)
for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[key] = "1"
os.environ["CUDA_VISIBLE_DEVICES"] = ""

import torch
import numpy as np
import torch.distributed as dist

result = dict(system=platform.system(), architecture=platform.machine(), python=platform.python_version(),
              torch=str(torch.__version__), numpy=np.__version__, available=dist.is_gloo_available(),
              probe_sha256=sha256(Path(__file__).read_bytes()).hexdigest(), world_size=1,
              backend="gloo", rendezvous="fresh file", initialized=False, reduced=False)
with TemporaryDirectory() as td:
    try:
        dist.init_process_group("gloo", init_method=(Path(td)/"store").as_uri(),
                                world_size=1, rank=0, timeout=timedelta(seconds=25))
        result["initialized"] = dist.is_initialized()
        value = torch.tensor([7])
        dist.all_reduce(value)
        result["reduced"] = value.item() == 7
    except Exception as exc:
        result["error"] = type(exc).__name__ + ": " + str(exc).splitlines()[-1]
    finally:
        if dist.is_initialized():
            dist.destroy_process_group()
print(result)
with Path(sys.argv[1]).open("x", encoding="utf8", newline="\n") as f:
    print(json.dumps(result, ensure_ascii=False, indent=2), file=f)
sys.exit(0 if result["reduced"] else 1)
