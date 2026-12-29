"""Exercise 1401 in isolation with the book renderer and actual downloads."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十四编')
    with patch.object(site.http,'PORT',site.http.PORT+14),patch.object(site,'CONFIG',config):
        site.preview(Path(__file__).resolve(),[1401],{1401:'study paper-review'},[
            'docs/.vitepress/theme/utils/paper-review.mjs',
            'docs/.vitepress/theme/components/PaperReview.vue',
            'tests/paper-review.test.mjs',
            'docs/.vitepress/theme/components/TaskWeights.vue',
            'docs/.vitepress/theme/utils/task-weights.mjs',
            'research/first-edition-review/part14a-goals-20261230-labs.py',
            'research/first-edition-review/part14-reader-replay-20261230.py',
            'research/first-edition-review/part14-reader-replay-20261230.json',
            'research/first-edition-review/part14-bundle.json',
            'research/first-edition-review/part14-reader-check.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
        ],92,8)
