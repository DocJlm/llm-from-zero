"""Exercise 1705 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part16_packages as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十七编')
    with patch.object(site.http,'PORT',site.http.PORT+17),patch.object(site,'CONFIG',config):
        site.preview(Path(__file__).resolve(),[1705],{1705:'fe-decisions'},[
            'docs/.vitepress/theme/utils/failure-evidence.mjs',
            'docs/.vitepress/theme/components/FailureEvidenceLab.vue',
            'labs/119-failure-evidence/interpret_v1.py',
            'labs/119-failure-evidence/interpret_v2.py',
            'labs/119-failure-evidence/test_interpret_v1.py',
            'labs/119-failure-evidence/normal-scenarios-v1.json',
            'labs/119-failure-evidence/boundary-scenarios-v2.json',
            'labs/119-failure-evidence/archived-cases-v1.json',
            'docs/.vitepress/theme/data/failure-evidence-examples.json',
            'docs/.vitepress/theme/data/failure-intervals-v2.json',
            'research/first-edition-review/part17-lab119-precision.json',
            'labs/119-failure-evidence/results/reference-v1/execution/report.json',
            'tests/failure-evidence.test.mjs',
            'research/first-edition-review/part17e-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],284,4)
