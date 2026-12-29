"""Exercise 1405 in isolation with the book renderer and actual downloads."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十四编')
    with patch.object(site.http,'PORT',site.http.PORT+14),patch.object(site,'CONFIG',config):
        site.preview(Path(__file__).resolve(),[1405],{1405:'study source-resample'},[
            'docs/.vitepress/theme/utils/source-resample.mjs',
            'docs/.vitepress/theme/components/SourceResample.vue',
            'tests/source-resample.test.mjs',
            'research/first-edition-review/part14e-goals-20261230-labs.py',
            'research/first-edition-review/part14-reader-replay-20261230.py',
            'research/first-edition-review/part14-reader-replay-20261230.json',
            'research/first-edition-review/part14-bundle.json',
            'research/first-edition-review/part14-reader-check.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
        ],116,4)
