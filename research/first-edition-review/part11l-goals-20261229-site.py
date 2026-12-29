"""Use the local VitePress renderer with the verified reinforcement-learning ZIP."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

if __name__=='__main__':
    with patch.object(site.http,'PORT',site.http.PORT+11),patch.object(site,'CONFIG',site.CONFIG.replace('第十编','第十一编')):
        site.preview(Path(__file__).resolve(),[1112],{1112:'study equation-pairs'},[
            'docs/.vitepress/theme/utils/equation-pairs.mjs',
            'docs/.vitepress/theme/components/EquationPairs.vue',
            'tests/equation-pairs.test.mjs',
            'docs/.vitepress/theme/data/lab65-equations.json',
            'research/first-edition-review/part11l-goals-20261229-labs.py',
            'research/first-edition-review/part11-replay-65-20261229.py',
            'research/first-edition-review/part11-replay-65-20261229.json',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
        ],68,4)
