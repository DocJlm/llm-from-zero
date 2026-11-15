"""Load the pinned Lab108 C assets in native libraries and record their identities."""
import argparse
import hashlib
import importlib.metadata as metadata
import json
import os
from pathlib import Path
import platform
import shutil
import sys
import tarfile
from tempfile import TemporaryDirectory
import time

os.environ["HF_HUB_OFFLINE"]="1"
os.environ["HF_HUB_DISABLE_TELEMETRY"]="1"

import numpy as np
from packaging.utils import canonicalize_name, parse_wheel_filename
import psutil
import torch
from diffusers import UNet2DModel

from c_assets import LAB, WEIGHTS_SHA, dataset, digest, weights, write

INCEPTION="inception-2015-12-05.pt"
INCEPTION_SHA="f58cb9b6ec323ed63459aa4fb441fe750cfe39fafad6da5cb504a16f19e958f4"
SOURCE={
    "resize.py":"c603618c2e5b4aad377f0214505a82ad051c1bd24d955bb4c3f02a4f5c286b5e",
    "inception_torchscript.py":"bf7194c7b2c70a5417f683e046969c6126d746ea3b97d1feae2353649749a227",
    "downloads_helper.py":"96f73a4fe4eb692509d7e63d53667bba506a4d42c031bb4ad01beffcda800b6d",
}
CONFIG={
    "config.json":"49579448cd5728fb83f14186de12464eee143d2f5dccb11b8e13744d712eae9d",
    "scheduler_config.json":"da5d9d26605d2aab854e8f2f2b26d3a407618de17b948bdb7d3846fb0561c7d3",
}
CIFAR_SHA="c4a38c50a1bc5f3a1c5537f2155ab9d68f9f25eb1ed8d9ddda3db29a59bca1dd"
REQUIRED={"torch":"2.9.1+cpu","diffusers":"0.35.2","numpy":"1.26.4","pillow":"12.0.0","scipy":"1.16.3",
          "huggingface-hub":"0.36.0","safetensors":"0.7.0","accelerate":"1.12.0"}


def setup():
    if sys.version_info[:2]!=(3,12) or any(metadata.version(k)!=v for k,v in REQUIRED.items()):
        raise ValueError("Use the registered C CPU environment (CPython 3.12 and the pinned base packages)")
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)


def read(p):
    return json.loads(p.read_bytes())


def runtime():
    exe=Path(sys._base_executable)
    build=exe.parent/"BUILD"
    return dict(python=platform.python_version(),build=platform.python_build(),implementation=platform.python_implementation(),
                base_executable_sha256=digest(exe),standalone_build=build.read_text().strip() if build.is_file() else None,
                platform=platform.platform(),machine=platform.machine(),threads=torch.get_num_threads(),
                interop_threads=torch.get_num_interop_threads(),deterministic=torch.are_deterministic_algorithms_enabled(),
                packages={canonicalize_name(d.metadata["Name"]):d.version for d in metadata.distributions()})


def load_unet(model):
    for file,expected in CONFIG.items():
        if digest(model/file)!=expected:raise ValueError("Unexpected config: "+file)
    if digest(model/"diffusion_pytorch_model.safetensors")!=WEIGHTS_SHA:raise ValueError("Unexpected weights")
    unet,info=UNet2DModel.from_pretrained(str(model),local_files_only=True,use_safetensors=True,torch_dtype=torch.float32,
                                         output_loading_info=True,low_cpu_mem_usage=False)
    if any(info.values()):raise ValueError(f"Incomplete model load: {info}")
    return unet.eval(),info


def wheel_inventory(folder,env):
    found={}
    for path in sorted(folder.glob("*.whl")):
        name,version,_,_=parse_wheel_filename(path.name)
        if name in found or env["packages"].get(name)!=str(version):
            raise ValueError("Wheel and installed distributions differ: "+path.name)
        found[name]=dict(file=path.name,version=str(version),bytes=path.stat().st_size,sha256=digest(path))
    if set(found)!=(set(env["packages"])-{"pip"}):raise ValueError("Provide all runtime wheels")
    return found


def feature_probe(assets,source,archive,out):
    if digest(assets/INCEPTION)!=INCEPTION_SHA:raise ValueError("Unexpected Inception TorchScript bytes")
    with TemporaryDirectory() as tmp:
        package=Path(tmp)/"cleanfid"
        package.mkdir()
        (package/"__init__.py").write_bytes(b"")
        for name,sha in SOURCE.items():
            if digest(source/name)!=sha:raise ValueError("Unexpected clean-fid source "+name)
            shutil.copyfile(source/name,package/name)
        sys.path.insert(0,tmp)
        try:
            from cleanfid.inception_torchscript import InceptionV3W
            from cleanfid.resize import build_resizer
            resize=build_resizer("clean")
            with tarfile.open(archive,"r|gz") as a:
                for member in a:
                    if member.name=="cifar-10-batches-bin/test_batch.bin":
                        data=a.extractfile(member).read(3073)
                        break
                else:raise ValueError("Missing test batch")
            pixels=np.frombuffer(data[1:],dtype=np.uint8).reshape(3,32,32).transpose(1,2,0)
            resized=resize(pixels)
            assert resized.dtype==np.float32 and resized.shape==(299,299,3)
            tensor=torch.from_numpy(resized.transpose(2,0,1).copy()).unsqueeze(0)
            class StreamInception(InceptionV3W):
                def __init__(self,stream):
                    torch.nn.Module.__init__(self)
                    self.base=torch.jit.load(stream,map_location="cpu").eval()
                    self.layers=self.base.layers
                    self.resize_inside=False

            # On Windows the native filename overload can fail on an existing non-ASCII path.
            with (assets/INCEPTION).open("rb") as stream:
                net=StreamInception(stream).eval()
            with torch.inference_mode():
                features=net(tensor)
                repeat=net(tensor)
            assert features.shape==(1,2048) and torch.isfinite(features).all() and torch.equal(features,repeat)
            np.save(out/"test-00000-features.npy",features.numpy(),allow_pickle=False)
            return dict(file=INCEPTION,sha256=INCEPTION_SHA,bytes=(assets/INCEPTION).stat().st_size,
                        source="https://nvlabs-fi-cdn.nvidia.com/stylegan2-ada-pytorch/pretrained/metrics/"+INCEPTION,
                        clean_commit="e88c4d6269a4bbf04c04deeb578475b57719acee",sources=SOURCE,
                        loader="torch.jit.load(binary_stream, map_location=cpu)",forward="InceptionV3W.forward",
                        row="test_batch.bin:00000",label=data[0],features=2048,repeat_bitwise_equal=True,
                        feature_file_sha256=digest(out/"test-00000-features.npy"))
        finally:
            sys.path.remove(tmp)


def preflight(args):
    setup()
    start=time.monotonic()
    assets=args.assets.resolve()
    model=assets/"model"
    archive=assets/"cifar-10-binary.tar.gz"
    env=runtime()
    wheels=wheel_inventory(args.wheels,env)
    assert wheels["diffusers"]["sha256"]=="d50d5e74fdd6dcf55e5c1d304bc52cc7c2659abd1752740d736d7b54078b4db5"
    with TemporaryDirectory(dir=args.out.parent) as tmp:
        out=Path(tmp)/"verified"
        out.mkdir()
        source=weights(model/"diffusion_pytorch_model.safetensors")
        index=dataset(archive,Path(tmp))
        assert index["sha256"]==CIFAR_SHA and index["counts"]=={"train":45128,"dev":4872,"test":10000}
        unet,loading=load_unet(model)
        named=dict(unet.named_parameters())
        for row in source["headers_and_payloads"]:
            p=named.pop(row["target"]).detach().numpy()
            assert list(p.shape)==row["shape"] and hashlib.sha256(p.tobytes()).hexdigest()==row["sha256"]
        assert not named
        x=torch.linspace(-1,1,3072).reshape(1,3,32,32)
        with torch.inference_mode():
            eps=unet(x,torch.tensor(999)).sample
        assert eps.shape==x.shape and torch.isfinite(eps).all()
        np.save(out/"unet-epsilon.npy",eps.numpy(),allow_pickle=False)
        feature=feature_probe(assets,args.clean_source,archive,out)
        write(out/"wheels.json",wheels)
        report=dict(job="C01-assets",environment=env,wheels_sha256=digest(out/"wheels.json"),weight_sha256=WEIGHTS_SHA,
                    loading_info=loading,unet_tensors=source["tensors"],parameters=source["parameters"],renamed=source["renamed"],
                    model_configs=CONFIG,resolved_config=dict(unet.config),probe_sha256=digest(out/"unet-epsilon.npy"),
                    dataset=index,feature=feature,seconds=time.monotonic()-start,
                    peak_process_bytes=getattr(psutil.Process().memory_info(),"peak_wset",None))
        write(out/"report.json",report)
        out.rename(args.out)
    print("C01",source["tensors"],feature["features"],len(wheels))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for flag in ("assets","clean-source","wheels","out"):
        parser.add_argument("--"+flag,required=True,type=Path)
    args=parser.parse_args()
    if args.out.exists():parser.error("Choose a new output directory")
    preflight(args)
