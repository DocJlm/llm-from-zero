"""Exercise 1503 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十五编')
    entry=site.ENTRY
    with patch.object(site.http,'PORT',site.http.PORT+15),patch.object(site,'CONFIG',config),patch.object(site,'ENTRY',entry):
        site.preview(Path(__file__).resolve(),[1503],{1503:'study suffix-mask'},[
            'docs/.vitepress/theme/utils/suffix-mask.mjs',
            'docs/.vitepress/theme/components/SuffixMask.vue',
            'tests/suffix-mask.test.mjs',
            'docs/.vitepress/theme/components/StructuredResponseLab.vue',
            'docs/.vitepress/theme/components/FieldEvidence.vue',
            'docs/.vitepress/theme/data/field-evidence.json',
            'research/first-edition-review/part15-structured-check.py',
            'research/first-edition-review/part15-structured-record/schema.json',
            'research/first-edition-review/part15-structured-record/plain.json',
            'research/first-edition-review/part15-structured-record/json-object.json',
            'research/first-edition-review/part15-structured-record/schema-short.json',
            'research/first-edition-review/part15-structured-record/plan.json',
            'research/first-edition-review/part15-structured-record/checks.json',
            'research/first-edition-review/part15c-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],80,12)
