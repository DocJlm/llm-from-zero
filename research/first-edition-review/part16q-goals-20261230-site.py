"""Exercise 1617 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part16_packages as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十六编')
    entry=site.ENTRY
    with patch.object(site.http,'PORT',site.http.PORT+16),patch.object(site,'CONFIG',config),patch.object(site,'ENTRY',entry):
        site.preview(Path(__file__).resolve(),[1617],{1617:'uni-results'},[
            'docs/.vitepress/theme/utils/unified-multimodal.mjs',
            'docs/.vitepress/theme/components/UnifiedMultimodalLab.vue',
            'tests/unified-multimodal.test.mjs',
            'docs/.vitepress/theme/components/UnifiedResults.vue',
            'docs/.vitepress/theme/data/unified-multimodal-examples.json',
            'labs/113-unified-multimodal/check_outputs.py',
            'labs/113-unified-multimodal/data_eval_v1.py',
            'research/first-edition-review/part16-unified-replay-20261230.py',
            'research/first-edition-review/part16-unified-replay-20261230.json',
            'research/first-edition-review/part16-unified-selection-20261230.py',
            'research/first-edition-review/part16-unified-selection-20261230.json',
            'research/first-edition-review/part16_public.py',
            'research/first-edition-review/part16q-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],660,4)
