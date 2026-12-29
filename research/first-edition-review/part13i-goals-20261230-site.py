"""Exercise 1309 in isolation with the book renderer and actual downloads."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十三编')
    with patch.object(site.http,'PORT',site.http.PORT+13),patch.object(site,'CONFIG',config):
        site.preview(Path(__file__).resolve(),[1309],{1309:'study deployment-budget'},[
            'docs/.vitepress/theme/utils/deployment-budget.mjs',
            'docs/.vitepress/theme/components/DeploymentBudget.vue',
            'tests/deployment-budget.test.mjs',
            'research/first-edition-review/part13-model-run.json',
            'research/first-edition-review/part13-conversion.json',
            'research/first-edition-review/part13i-goals-20261230-labs.py',
            'research/first-edition-review/part13-reader-replay-20261230.py',
            'research/first-edition-review/part13-reader-replay-20261230.json',
            'research/first-edition-review/part13-bundle.json',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
        ],36,4)
