"""Explicit reader-side image/shape/CFG contracts for selected historical releases.

No downloads or model construction. The optional sampler subclass keeps the supplied
upstream solver; its denoise/CFG policy is an explicitly labelled teaching change.
"""
from pathlib import Path
import hashlib
import math

COG_SAT_COMMIT = '4aebdb4b661d351f35c329d8433dfce3b3929907'


def positive_int(value, name):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f'{name} must be a positive integer')
    return value


def cover_geometry(width, height, target_width, target_height):
    for name, value in locals().copy().items(): positive_int(value, name)
    if target_width * height >= target_height * width:
        new_width = target_width
        new_height = (height * target_width + width - 1) // width
    else:
        new_height = target_height
        new_width = (width * target_height + height - 1) // height
    left, top = (new_width-target_width)//2, (new_height-target_height)//2
    return dict(resized_wh=[new_width, new_height], crop_ltrb=[left, top, left+target_width, top+target_height],
                output_wh=[target_width, target_height], interpolation='Pillow BICUBIC',
                rounding='ceil resized dimension; floor left/top; excess right/bottom')


def prepare_image(source, destination, model):
    from PIL import Image, ImageOps
    targets = {'svd14': (1024, 576), 'cog5b-i2v': (720, 480)}
    if model not in targets: raise ValueError('Choose svd14 or cog5b-i2v')
    source, destination = Path(source), Path(destination)
    if destination.exists(): raise FileExistsError(destination)
    if destination.suffix.lower() != '.png': raise ValueError('Prepared image must be PNG')
    original = source.read_bytes()
    with Image.open(source) as opened:
        if getattr(opened, 'n_frames', 1) != 1: raise ValueError('Use one still image, not an animation')
        oriented = ImageOps.exif_transpose(opened)
        rgba = oriented.convert('RGBA')
        background = Image.new('RGBA', rgba.size, (255,255,255,255))
        rgb = Image.alpha_composite(background, rgba).convert('RGB')
        geometry = cover_geometry(*rgb.size, *targets[model])
        prepared = rgb.resize(geometry['resized_wh'], Image.Resampling.BICUBIC).crop(geometry['crop_ltrb'])
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open('xb') as f: prepared.save(f, format='PNG')
    return dict(model=model, source_sha256=hashlib.sha256(original).hexdigest(),
                oriented_input_wh=list(rgb.size), exif_orientation_applied=True, alpha_background_rgb=[255,255,255],
                geometry=geometry, rgb_pixel_sha256=hashlib.sha256(prepared.tobytes()).hexdigest(),
                output_sha256=hashlib.sha256(destination.read_bytes()).hexdigest(), normalisation='uint8 / 127.5 - 1')


def cog_plan(model, latent_frames=13, steps=50):
    if model not in ['cog5b-t2v', 'cog5b-i2v']: raise ValueError('Unknown original Cog5B model')
    if latent_frames not in [9,11,13] or isinstance(latent_frames, bool):
        raise ValueError('This release contract supports latent frame counts 9, 11 or 13')
    positive_int(steps, 'steps')
    if steps < 2 or steps >= 1000: raise ValueError('Use 2 <= steps < 1000 for this adopted schedule path')
    chunks = [[0,3]] + [[i*2+1, i*2+3] for i in range(1,(latent_frames-1)//2)]
    return dict(source_commit=COG_SAT_COMMIT, model=model, scale_factor=0.7,
                sample_btchw=[1,latent_frames,16,60,90], vae_bcthw=[1,16,latent_frames,60,90],
                input_channels=32 if model.endswith('i2v') else 16, patch_size=2,
                patch_weight_shape=[3072,32 if model.endswith('i2v') else 16,2,2],
                visual_tokens=latent_frames*30*45, text_tokens=226,
                joint_tokens=latent_frames*30*45+226, decode_chunks=chunks,
                chunk_output_frames=[9]+[8]*(len(chunks)-1), output_frames=4*(latent_frames-1)+1,
                playback_fps=8, steps=steps, checkpoint_bytes_verified=False, model_run=False)


def progress_cfg(step, steps, scale=6.0, exponent=5.0):
    positive_int(steps, 'steps')
    if steps < 2 or isinstance(step, bool) or not isinstance(step, int) or not 0 <= step < steps:
        raise ValueError('Require steps >= 2 and an integer step in [0, steps)')
    if not math.isfinite(scale) or scale < 0 or not math.isfinite(exponent) or exponent <= 0:
        raise ValueError('Require finite nonnegative scale and positive exponent')
    return 1 + scale * (1-math.cos(math.pi*(step/(steps-1))**exponent))/2


def make_progress_sampler(upstream_sampler):
    """Use original solver updates and an explicit 0..1, two-branch CFG policy.

    Intended for the pinned original SAT VPSDEDPMPP2MSampler with fixed_frames=0.
    This is a declared alternative, never described as an official fix or a quality improvement.
    """
    class ReaderProgressSampler(upstream_sampler):
        def __init__(self, *args, reader_scale=6.0, reader_exponent=5.0, **kwargs):
            super().__init__(*args, **kwargs)
            progress_cfg(0, self.num_steps, reader_scale, reader_exponent)
            if self.fixed_frames != 0: raise ValueError('This reader contract uses fixed_frames=0')
            self.reader_scale, self.reader_exponent = reader_scale, reader_exponent

        def denoise(self, x, denoiser, alpha_cumprod_sqrt, cond, uc, timestep=None, idx=None, scale=None, scale_emb=None):
            import torch
            if scale is not None or scale_emb is not None:
                raise ValueError('Do not combine reader progress CFG with another scale policy')
            step = self.num_steps-idx
            coefficient = progress_cfg(step, self.num_steps, self.reader_scale, self.reader_exponent)
            model_index = torch.cat([x.new_ones([x.shape[0]])*timestep]*2)
            prediction = denoiser(*self.guider.prepare_inputs(x, alpha_cumprod_sqrt, cond, uc), idx=model_index).to(torch.float32)
            uncond, conditional = prediction.chunk(2)
            return uncond + coefficient*(conditional-uncond)

        def __call__(self, denoiser, x, cond, uc=None, num_steps=None, **kwargs):
            if num_steps is not None and num_steps != self.num_steps:
                raise ValueError('Construct a new sampler when changing its number of steps')
            return super().__call__(denoiser, x, cond, uc=uc, num_steps=num_steps, **kwargs)
    return ReaderProgressSampler
