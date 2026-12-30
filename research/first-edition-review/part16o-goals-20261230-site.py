"""Exercise 1615 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part16_packages as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十六编')
    entry=site.ENTRY
    with patch.object(site.http,'PORT',site.http.PORT+16),patch.object(site,'CONFIG',config),patch.object(site,'ENTRY',entry):
        site.preview(Path(__file__).resolve(),[1615],{1615:'flow-points'},[
            'docs/.vitepress/theme/utils/flow.mjs',
            'docs/.vitepress/theme/components/FlowMatchingLab.vue',
            'tests/flow-interactions.test.mjs',
            'tests/flow-points.test.mjs',
            'docs/.vitepress/theme/components/FlowCancellation.vue',
            'docs/.vitepress/theme/components/FlowPoints.vue',
            'docs/.vitepress/theme/data/flow-examples.json',
            'docs/.vitepress/theme/data/flow-cancellation.json',
            'docs/.vitepress/theme/utils/flow-points.mjs',
            'tests/support/sparse-inputs.mjs',
            'research/first-edition-review/part16-flow-replay-20261230.py',
            'research/first-edition-review/part16-flow-replay-20261230.json',
            'research/first-edition-review/part16_public.py',
            'research/first-edition-review/part16o-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],1732,4)
