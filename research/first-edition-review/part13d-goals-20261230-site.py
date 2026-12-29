"""Exercise 1304 in isolation with the book renderer and actual downloads."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十三编')
    with patch.object(site.http,'PORT',site.http.PORT+13),patch.object(site,'CONFIG',config):
        site.preview(Path(__file__).resolve(),[1304],{1304:'study block-ownership'},[
            'docs/.vitepress/theme/utils/block-ownership.mjs',
            'docs/.vitepress/theme/components/BlockOwnership.vue',
            'tests/block-ownership.test.mjs',
            'research/first-edition-review/part13_attention.py',
            'research/first-edition-review/part13d-goals-20261230-labs.py',
            'research/first-edition-review/part13-reader-replay-20261230.py',
            'research/first-edition-review/part13-reader-replay-20261230.json',
            'research/first-edition-review/part13-bundle.json',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
        ],164,4)
