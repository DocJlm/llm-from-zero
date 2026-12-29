"""Exercise 1509 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十五编')
    entry=site.ENTRY
    with patch.object(site.http,'PORT',site.http.PORT+15),patch.object(site,'CONFIG',config),patch.object(site,'ENTRY',entry):
        site.preview(Path(__file__).resolve(),[1509],{1509:'study grounded-trace'},[
            'docs/.vitepress/theme/utils/grounded-trace.mjs',
            'docs/.vitepress/theme/components/GroundedTrace.vue',
            'tests/grounded-trace.test.mjs',
            'docs/.vitepress/theme/data/grounded-trace.json',
            'research/first-edition-review/part15-evidence-replay-20261230.py',
            'research/first-edition-review/part15-evidence-replay-20261230.json',
            'research/first-edition-review/part15i-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],124,8)
