"""Acquire the fixed CogVideoX conditioning/training/transformer paths, not reading credit."""
from pathlib import Path
import importlib.util

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('cog_source_acquisition',HERE/'acquire-video-generation-cog-code-v1.py')
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
module.PATHS=['sat/dit_video_concat.py','sat/sgm/modules/__init__.py',
              'sat/sgm/modules/diffusionmodules/denoiser_scaling.py',
              'sat/sgm/modules/diffusionmodules/discretizer.py',
              'sat/sgm/modules/diffusionmodules/guiders.py',
              'sat/sgm/modules/diffusionmodules/loss.py',
              'sat/sgm/modules/diffusionmodules/sigma_sampling.py',
              'sat/sgm/modules/encoders/modules.py']
module.DEST=module.BASE/'conditioning'
module.OUT=HERE/'manifests/multimodal-video-generation-conditioning-source-v1.json'

if __name__=='__main__':module.main()
