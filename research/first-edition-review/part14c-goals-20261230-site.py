"""Exercise 1403 in isolation with the book renderer and actual downloads."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十四编')
    with patch.object(site.http,'PORT',site.http.PORT+14),patch.object(site,'CONFIG',config):
        site.preview(Path(__file__).resolve(),[1403],{1403:'study filter-coverage'},[
            'docs/.vitepress/theme/utils/filter-coverage.mjs',
            'docs/.vitepress/theme/components/FilterCoverage.vue',
            'tests/filter-coverage.test.mjs',
            'research/first-edition-review/part14-filter-20261230.py',
            'research/first-edition-review/part14-filter-20261230.json',
            'research/reading/base-ner-spans-20261212.py',
            'research/reading/base-ner-spans-20261212.json',
            'docs/.vitepress/theme/components/SpanOverwrite.vue',
            'research/first-edition-review/part14c-goals-20261230-labs.py',
            'research/first-edition-review/part14-reader-replay-20261230.py',
            'research/first-edition-review/part14-reader-replay-20261230.json',
            'research/first-edition-review/part14-bundle.json',
            'research/first-edition-review/part14-reader-check.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
        ],76,8)
