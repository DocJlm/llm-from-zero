"""Exercise 1702 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part16_packages as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十七编')
    entry=site.ENTRY
    with patch.object(site.http,'PORT',site.http.PORT+16),patch.object(site,'CONFIG',config),patch.object(site,'ENTRY',entry):
        site.preview(Path(__file__).resolve(),[1702],{1702:'re-result'},[
            'docs/.vitepress/theme/utils/research-evidence.mjs',
            'docs/.vitepress/theme/components/ResearchEvidenceLab.vue',
            'tests/research-evidence.test.mjs',
            'docs/.vitepress/theme/data/research-evidence-examples.json',
            'labs/116-evidence-reading/numeric-inputs-v1.json',
            'labs/116-evidence-reading/reading-task-v1.json',
            'labs/116-evidence-reading/reference-judgments-v1.json',
            'labs/116-evidence-reading/check_arithmetic_v1.py',
            'labs/116-evidence-reading/test_arithmetic_v1.py',
            'research/research-evidence-ui-oracles-v1/oracles.json',
            'labs/116-evidence-reading/results/reference-v1/arithmetic/report.json',
            'research/first-edition-review/part17b-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],44,4)
