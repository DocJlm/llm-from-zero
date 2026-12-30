"""Exercise 1710 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part16_packages as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十七编')
    with patch.object(site.http,'PORT',site.http.PORT+17),patch.object(site,'CONFIG',config):
        site.preview(Path(__file__).resolve(),[1710],{1710:'claim-edits'},[
            'docs/.vitepress/theme/utils/research-reporting.mjs',
            'docs/.vitepress/theme/components/ResearchReportingLab.vue',
            'docs/.vitepress/theme/components/ClaimEdits.vue',
            'docs/.vitepress/theme/utils/claim-edits.mjs',
            'tests/support/sparse-inputs.mjs',
            'docs/.vitepress/theme/data/research-reporting-examples.json',
            'docs/.vitepress/theme/data/claim-edits.json',
            'tests/research-reporting.test.mjs',
            'tests/claim-edits.test.mjs',
            'research/first-edition-review/part17j-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],260,4)
