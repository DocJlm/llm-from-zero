"""Acquire supporting fixed call paths for actual parameter and sampler semantics."""
from pathlib import Path
import importlib.util

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('cog_source_acquisition',HERE/'acquire-video-generation-cog-code-v1.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
module.PATHS=['sat/arguments.py','sat/sgm/modules/diffusionmodules/denoiser.py',
              'sat/sgm/modules/diffusionmodules/wrappers.py','sat/sgm/modules/diffusionmodules/sampling.py',
              'sat/sgm/modules/diffusionmodules/sampling_utils.py','sat/sgm/modules/diffusionmodules/util.py',
              'sat/configs/cogvideox_5b_i2v.yaml','sat/configs/inference.yaml']
module.DEST=module.BASE/'conditioning-support'
module.OUT=HERE/'manifests/multimodal-video-generation-conditioning-support-v1.json'

if __name__=='__main__':module.main()
