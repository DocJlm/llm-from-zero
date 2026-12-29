"""Build an isolated copy of 1101 using the existing book preview and ZIP verification."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

if __name__=='__main__':
    with patch.object(site.http,'PORT',site.http.PORT+11),patch.object(site,'CONFIG',site.CONFIG.replace('第十编','第十一编')):
        site.preview(Path(__file__).resolve(),[1101],{1101:'study score-batch'},[
            'docs/.vitepress/theme/components/ScoreBatch.vue',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/utils/score-batch.mjs',
            'tests/score-batch.test.mjs',
            'research/first-edition-review/part11-start-20261229.py',
            'research/first-edition-review/part11-start-20261229.json',
            'research/first-edition-review/part11a-goals-20261229-labs.py'
        ],(1+16)*4,4)
