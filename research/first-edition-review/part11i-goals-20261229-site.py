"""Use the local VitePress renderer with the verified reinforcement-learning ZIP."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

ENTRY=site.ENTRY.split('export default')[0]+"""
import { defineAsyncComponent } from 'vue'
export default {extends:DefaultTheme,enhanceApp({app}) {
  app.component('MermaidDiagram', defineAsyncComponent(() => import('../../../docs/.vitepress/theme/components/MermaidDiagram.vue')))
}}
"""

if __name__=='__main__':
    with patch.object(site,'ENTRY',ENTRY),patch.object(site.http,'PORT',site.http.PORT+11),patch.object(site,'CONFIG',site.CONFIG.replace('第十编','第十一编')):
        site.preview(Path(__file__).resolve(),[1109],{1109:'study reasoning-stages'},[
            'docs/.vitepress/theme/utils/reasoning-stages.mjs',
            'docs/.vitepress/theme/components/ReasoningStages.vue',
            'tests/reasoning-stages.test.mjs',
            'docs/.vitepress/mermaid-fence.mjs',
            'docs/.vitepress/theme/components/MermaidDiagram.vue',
            'docs/.vitepress/theme/utils/mermaidRenderer.js',
            'research/first-edition-review/part11i-goals-20261229-labs.py',
            'research/first-edition-review/part11-replay-65-20261229.py',
            'research/first-edition-review/part11-replay-65-20261229.json',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
        ],112,4)
