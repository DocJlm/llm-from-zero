"""Exercise 1601 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十六编')
    entry=site.ENTRY
    with patch.object(site.http,'PORT',site.http.PORT+16),patch.object(site,'CONFIG',config),patch.object(site,'ENTRY',entry):
        site.preview(Path(__file__).resolve(),[1601],{1601:'study sampling-columns'},[
            'docs/.vitepress/theme/utils/sampling-columns.mjs',
            'docs/.vitepress/theme/components/SamplingColumns.vue',
            'tests/sampling-columns.test.mjs',
            'docs/.vitepress/theme/components/ImageInputWalkthrough.vue',
            'docs/.vitepress/theme/components/ImageAxisFlip.vue',
            'docs/.vitepress/theme/utils/image-axis.mjs',
            'docs/.vitepress/theme/data/image-input-examples.json',
            'research/first-edition-review/part16-vision-replay-20261230.json',
            'research/first-edition-review/part16-vision-replay-20261230.py',
            'research/first-edition-review/part16a-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],656,8)
