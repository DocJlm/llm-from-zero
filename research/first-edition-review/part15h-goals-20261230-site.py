"""Exercise 1508 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十五编')
    entry=site.ENTRY
    with patch.object(site.http,'PORT',site.http.PORT+15),patch.object(site,'CONFIG',config),patch.object(site,'ENTRY',entry):
        site.preview(Path(__file__).resolve(),[1508],{1508:'study fusion-path'},[
            'docs/.vitepress/theme/utils/fusion-path.mjs',
            'docs/.vitepress/theme/components/FusionPath.vue',
            'tests/fusion-path.test.mjs',
            'docs/.vitepress/theme/data/fusion-path.json',
            'research/first-edition-review/part15-ranking-replay-20261230.py',
            'research/first-edition-review/part15-ranking-replay-20261230-90.json',
            'research/first-edition-review/part15-reader-check.json',
            'research/first-edition-review/part15h-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],408,8)
