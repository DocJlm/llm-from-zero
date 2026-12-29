"""Use the local VitePress renderer with the verified reinforcement-learning ZIP."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

if __name__=='__main__':
    with patch.object(site.http,'PORT',site.http.PORT+11),patch.object(site,'CONFIG',site.CONFIG.replace('第十编','第十一编')):
        site.preview(Path(__file__).resolve(),[1107],{1107:'study verifier-slots'},[
            'docs/.vitepress/theme/utils/verifier-slots.mjs',
            'docs/.vitepress/theme/components/VerifierSlots.vue',
            'tests/verifier-slots.test.mjs',
            'docs/.vitepress/theme/components/FractionRewards.vue',
            'docs/.vitepress/theme/utils/fraction-rewards.mjs',
            'docs/.vitepress/theme/data/fraction-rewards.json',
            'research/manifests/self-qwen3-checks-20261214.json',
            'tests/fraction-rewards.test.mjs',
            'research/first-edition-review/part11g-goals-20261229-labs.py',
            'research/first-edition-review/part11_evidence.py',
            'research/first-edition-review/part11-replay-61-63-20261229.py',
            'research/first-edition-review/part11-replay-61-63-20261229.json',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
        ],108,8)
