"""Exercise 1612 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part16_packages as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十六编')
    entry=site.ENTRY
    with patch.object(site.http,'PORT',site.http.PORT+16),patch.object(site,'CONFIG',config),patch.object(site,'ENTRY',entry):
        site.preview(Path(__file__).resolve(),[1612],{1612:'adam-comparison'},[
            'docs/.vitepress/theme/utils/adam-comparison.mjs',
            'docs/.vitepress/theme/components/AdamComparison.vue',
            'tests/adam-comparison.test.mjs',
            'docs/.vitepress/theme/data/adam-control.json',
            'tests/support/sparse-inputs.mjs',
            'docs/.vitepress/theme/data/media-index.data.js',
            'tests/image-diffusion.test.mjs',
            'tests/diffusion-previews.test.mjs',
            'research/first-edition-review/part16_packages.py',
            'research/first-edition-review/part16_public.py',
            'docs/.vitepress/theme/components/ImageDiffusionLab.vue',
            'docs/.vitepress/theme/components/CifarChainsLab.vue',
            'docs/.vitepress/theme/components/LearnedDenoisingLab.vue',
            'docs/.vitepress/theme/utils/image-diffusion.mjs',
            'docs/.vitepress/theme/utils/cifar-snapshots.mjs',
            'docs/.vitepress/theme/utils/diffusion-previews.mjs',
            'docs/.vitepress/theme/data/image-diffusion-examples.json',
            'docs/.vitepress/theme/data/cifar-observations.json',
            'research/first-edition-review/part16-c-native/lesson.json',
            'research/first-edition-review/part16-denoising-record/lesson.json',
            'research/first-edition-review/part16-sampler-replay-20261230.py',
            'research/first-edition-review/part16-sampler-replay-20261230-B1.json',
            'research/first-edition-review/part16-sampler-replay-20261230-B2.json',
            'research/first-edition-review/part16-sampler-replay-20261230-oracle.json',
            'research/first-edition-review/part16l-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],1972,8)
