"""Exercise 1504 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十五编')
    entry=site.ENTRY
    with patch.object(site.http,'PORT',site.http.PORT+15),patch.object(site,'CONFIG',config),patch.object(site,'ENTRY',entry):
        site.preview(Path(__file__).resolve(),[1504],{1504:'study tool-history'},[
            'docs/.vitepress/theme/utils/tool-history.mjs',
            'docs/.vitepress/theme/components/ToolHistory.vue',
            'tests/tool-history.test.mjs',
            'docs/.vitepress/theme/data/tool-history.json',
            'docs/.vitepress/theme/components/CardInputs.vue',
            'docs/.vitepress/theme/data/card-inputs.json',
            'docs/.vitepress/theme/utils/card-inputs.mjs',
            'tests/card-inputs.test.mjs',
            'research/first-edition-review/part15d-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],328,8)
