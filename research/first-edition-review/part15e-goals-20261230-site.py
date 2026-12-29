"""Exercise 1505 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十五编')
    entry=site.ENTRY
    with patch.object(site.http,'PORT',site.http.PORT+15),patch.object(site,'CONFIG',config),patch.object(site,'ENTRY',entry):
        site.preview(Path(__file__).resolve(),[1505],{1505:'study span-trail'},[
            'docs/.vitepress/theme/utils/span-trail.mjs',
            'docs/.vitepress/theme/components/SpanTrail.vue',
            'tests/span-trail.test.mjs',
            'docs/.vitepress/theme/data/span-trail.json',
            'research/first-edition-review/part15e-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],752,8)
