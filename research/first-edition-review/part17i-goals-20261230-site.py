"""Exercise 1709 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part16_packages as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十七编')
    with patch.object(site.http,'PORT',site.http.PORT+17),patch.object(site,'CONFIG',config):
        site.preview(Path(__file__).resolve(),[1709],{1709:'para-coverage'},[
            'docs/.vitepress/theme/utils/assistant-research.mjs',
            'docs/.vitepress/theme/components/AssistantResearchLab.vue',
            'docs/.vitepress/theme/components/ParagraphCoverage.vue',
            'docs/.vitepress/theme/utils/paragraph-coverage.mjs',
            'tests/support/sparse-inputs.mjs',
            'docs/.vitepress/theme/data/assistant-research-examples.json',
            'research/first-edition-review/part17-lab123-audit.json',
            'tests/assistant-research.test.mjs',
            'tests/paragraph-coverage.test.mjs',
            'research/first-edition-review/part17i-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],1540,4)
