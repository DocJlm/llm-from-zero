"""Build the three final Part IX lessons and check four fixed trajectories."""
from pathlib import Path
from part09_preview import preview

if __name__=='__main__':
    preview(Path(__file__).resolve(),[909,910,911],{911:'denoising-steps'},[
        'docs/.vitepress/theme/components/DenoisingSteps.vue',
        'docs/.vitepress/theme/data/denoising-steps.json',
        'docs/.vitepress/theme/utils/denoising-steps.mjs',
        'tests/denoising-steps.test.mjs',
    ],140,4)
