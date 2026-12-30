"""Exercise 1614 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part16_packages as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十六编')
    entry=site.ENTRY
    with patch.object(site.http,'PORT',site.http.PORT+16),patch.object(site,'CONFIG',config),patch.object(site,'ENTRY',entry):
        site.preview(Path(__file__).resolve(),[1614],{1614:'dit-probe'},[
            'docs/.vitepress/theme/utils/dit.mjs',
            'docs/.vitepress/theme/components/DiffusionTransformerLab.vue',
            'tests/dit-interactions.test.mjs',
            'docs/.vitepress/theme/components/DiTGradientProbe.vue',
            'docs/.vitepress/theme/components/DiTResume.vue',
            'docs/.vitepress/theme/data/dit-examples.json',
            'research/first-edition-review/part16-dit-replay-20261230.py',
            'research/first-edition-review/part16-dit-replay-20261230.json',
            'research/first-edition-review/part16_public.py',
            'tests/support/sparse-inputs.mjs',
            'research/check-dit-answers-v1.py',
            'research/first-edition-review/part16n-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],1336,6)
