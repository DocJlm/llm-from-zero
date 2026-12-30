"""Exercise 1704 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part16_packages as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十七编')
    with patch.object(site.http,'PORT',site.http.PORT+17),patch.object(site,'CONFIG',config):
        site.preview(Path(__file__).resolve(),[1704],{1704:'missing-condition'},[
            'docs/.vitepress/theme/utils/controlled-comparisons.mjs',
            'docs/.vitepress/theme/components/ControlledComparisonLab.vue',
            'docs/.vitepress/theme/components/MissingCondition.vue',
            'docs/.vitepress/theme/utils/missing-condition.mjs',
            'labs/118-controlled-comparisons/compare_v1.py',
            'labs/118-controlled-comparisons/missing_cell.py',
            'labs/118-controlled-comparisons/test_compare_v1.py',
            'labs/118-controlled-comparisons/author-table-v1.json',
            'docs/.vitepress/theme/data/controlled-comparisons-examples.json',
            'research/first-edition-review/part17-lab118-audit.json',
            'labs/118-controlled-comparisons/study-design-v1.json',
            'labs/118-controlled-comparisons/results/reference-v1/execution/report.json',
            'tests/controlled-comparisons.test.mjs',
            'tests/missing-condition.test.mjs',
            'research/first-edition-review/part17d-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],4140,4)
