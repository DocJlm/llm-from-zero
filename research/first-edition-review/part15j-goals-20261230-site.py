"""Exercise 1510 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十五编')
    entry=site.ENTRY
    with patch.object(site.http,'PORT',site.http.PORT+15),patch.object(site,'CONFIG',config),patch.object(site,'ENTRY',entry):
        site.preview(Path(__file__).resolve(),[1510],{1510:'study retrieval-audit'},[
            'docs/.vitepress/theme/utils/retrieval-audit.mjs',
            'docs/.vitepress/theme/components/RetrievalAudit.vue',
            'tests/retrieval-audit.test.mjs',
            'docs/.vitepress/theme/data/retrieval-audit.json',
            'docs/.vitepress/theme/components/PairedPageHits.vue',
            'docs/.vitepress/theme/components/EvidenceSlots.vue',
            'docs/.vitepress/theme/components/RecallDenominator.vue',
            'docs/.vitepress/theme/components/PrecisionSteps.vue',
            'docs/.vitepress/theme/components/RankGain.vue',
            'docs/.vitepress/theme/utils/paired-page-hits.mjs',
            'docs/.vitepress/theme/utils/evidence-slots.mjs',
            'docs/.vitepress/theme/utils/recall-denominator.mjs',
            'docs/.vitepress/theme/utils/precision-steps.mjs',
            'docs/.vitepress/theme/utils/rank-gain.mjs',
            'docs/.vitepress/theme/data/recall-denominator.json',
            'tests/recall-denominator.test.mjs',
            'research/first-edition-review/part15-evidence-replay-20261230.py',
            'research/first-edition-review/part15-evidence-replay-20261230.json',
            'research/first-edition-review/part15j-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],384,8)
