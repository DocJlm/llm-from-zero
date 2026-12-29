"""Exercise 1410 in isolation with the book renderer and inline data."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site
import part14_inline

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十四编')
    with patch.object(site.http,'PORT',site.http.PORT+14),patch.object(site,'CONFIG',config):
        part14_inline.preview(Path(__file__).resolve(),[1410],{1410:'study refusal-review'},[
            'docs/.vitepress/theme/utils/refusal-review.mjs',
            'docs/.vitepress/theme/components/RefusalReview.vue',
            'tests/refusal-review.test.mjs',
            'docs/.vitepress/theme/utils/refusal-cases.json',
            'research/first-edition-review/part14j-goals-20261230-labs.py',
            'research/first-edition-review/part14_inline.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
        ],64,4)
