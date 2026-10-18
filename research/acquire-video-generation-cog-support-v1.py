"""Reuse blob-verifying acquisition for the actual SAT sampling call chain."""
from pathlib import Path
import importlib.util

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('cog_source_acquisition', HERE/'acquire-video-generation-cog-code-v1.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
module.PATHS = ['sat/sample_video.py', 'sat/diffusion_video.py', 'sat/sgm/util.py']
module.DEST = module.BASE/'support'
module.OUT = HERE/'manifests/multimodal-video-generation-cog-support-v1.json'

if __name__=='__main__': module.main()
